import base64, hashlib, hmac, json, logging, os, smtplib, time
from datetime import date, datetime
from email.message import EmailMessage
from functools import lru_cache
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from config import load_config
from backend.database import Database

logger = logging.getLogger(__name__)
SECRET_KEY, TOKEN_EXPIRY_SECONDS = "libmaster_secret_key_change_in_production", 86400 * 7
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
security = HTTPBearer(auto_error=False)
_db_instance = None

BORROW_SELECT = (
    "SELECT b.id, b.book_id, b.member_id, m.name AS member_name, bk.title AS book_title, "
    "b.borrow_date, b.due_date, b.return_date, b.status, b.fine_amount, "
    "COALESCE(b.renew_count, 0) AS renew_count "
    "FROM borrows b JOIN members m ON b.member_id = m.id JOIN books bk ON b.book_id = bk.id"
)

def hash_password(pw: str) -> str:
    # ponytail: simple sha256 hashing; upgrade to bcrypt/argon2 if handling public auth
    return hashlib.sha256((pw or "").encode("utf-8")).hexdigest()

def _sign(data: str) -> str:
    return hmac.new(SECRET_KEY.encode(), data.encode(), hashlib.sha256).hexdigest()

def create_token(payload: dict) -> str:
    enc = base64.urlsafe_b64encode(json.dumps({**payload, "exp": int(time.time()) + TOKEN_EXPIRY_SECONDS}).encode()).decode().rstrip("=")
    return f"{enc}.{_sign(enc)}"

def verify_token(token: str) -> dict | None:
    # ponytail: upgrade to PyJWT/cryptography if asymmetric signing or public JWKS is needed
    try:
        enc, sig = token.split(".")
        if not hmac.compare_digest(sig, _sign(enc)):
            return None
        data = json.loads(base64.urlsafe_b64decode(enc + "=" * (-len(enc) % 4)).decode())
        return data if data.get("exp", 0) >= time.time() else None
    except Exception:
        return None

def parse_date(val):
    return datetime.strptime(val, "%Y-%m-%d").date() if isinstance(val, str) else val

def display_status(st: str, due_date, today=None) -> str:
    if st != "borrowed":
        return "Đã trả"
    return "Quá hạn" if str(due_date) < (today or date.today().strftime("%Y-%m-%d")) else "Đang mượn"

def ok(message: str, data: dict | None = None) -> dict:
    return {"success": True, "message": message, "data": data}

def handle_500(label: str, fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as ex:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Lỗi khi {label}: {ex}")

@lru_cache()
def get_config():
    return load_config()

def get_db() -> Database:
    global _db_instance
    if _db_instance is None:
        _db_instance = Database(get_config())
        if _db_instance.connection_error:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, f"Lỗi kết nối CSDL: {_db_instance.connection_error}")
    return _db_instance

def _auth_err(code: int, detail: str):
    return HTTPException(status_code=code, detail=detail, headers={"WWW-Authenticate": "Bearer"})

def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security), db: Database = Depends(get_db)) -> dict:
    if not credentials or not credentials.credentials:
        raise _auth_err(status.HTTP_401_UNAUTHORIZED, "Yêu cầu đăng nhập (thiếu Bearer token).")
    payload = verify_token(credentials.credentials)
    if not payload or "id" not in payload:
        raise _auth_err(status.HTTP_401_UNAUTHORIZED, "Token không hợp lệ hoặc đã hết hạn.")
    user = db.one("SELECT id, username, full_name, role, is_locked FROM users WHERE id=%s", (payload["id"],))
    if not user:
        raise _auth_err(status.HTTP_401_UNAUTHORIZED, "Người dùng không tồn tại.")
    user["is_locked"] = bool(user.get("is_locked", 0))
    if user["is_locked"]:
        raise _auth_err(status.HTTP_403_FORBIDDEN, "Tài khoản này đã bị khóa. Vui lòng liên hệ Quản trị viên.")
    return user

def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chức năng yêu cầu quyền Quản Trị Viên (admin).")
    return current_user

def send_reminder_email(cfg, recipient, name, book, due_date, fine=None):
    try:
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = f"[Thư Viện] Nhắc nhở trả sách: {book}", cfg["smtp_email"], recipient
        fine_str = f"Phí phạt quá hạn hiện tại: {fine}\n" if fine else ""
        msg.set_content(
            f"Xin chào {name},\n\nHệ thống thư viện xin nhắc nhở bạn về cuốn sách đang mượn:\n"
            f"- Tên sách: {book}\n- Hạn trả: {due_date}\n{fine_str}"
            f"Vui lòng mang sách đến trả tại thư viện đúng hạn.\n\nTrân trọng,\nBan Quản Lý Thư Viện"
        )
        with smtplib.SMTP(cfg["smtp_server"], int(cfg["smtp_port"]), timeout=6) as server:
            server.starttls()
            server.login(cfg["smtp_email"], cfg["smtp_password"])
            server.send_message(msg)
        return True
    except (smtplib.SMTPException, OSError, ValueError) as e:
        logger.error("Lỗi SMTP khi gửi email tới %s: %s", recipient, e)
        return False
