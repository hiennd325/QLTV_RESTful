import logging
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


def send_reminder_email(cfg, recipient, name, book, due_date, fine=None):
    try:
        msg = EmailMessage()
        msg["Subject"] = f"[Thư Viện] Nhắc nhở trả sách: {book}"
        msg["From"] = cfg["smtp_email"]
        msg["To"] = recipient

        fine_str = f"Phí phạt quá hạn hiện tại: {fine}\n" if fine else ""
        msg.set_content(
            f"Xin chào {name},\n\n"
            f"Hệ thống thư viện xin nhắc nhở bạn về cuốn sách đang mượn:\n"
            f"- Tên sách: {book}\n"
            f"- Hạn trả: {due_date}\n"
            f"{fine_str}"
            f"Vui lòng mang sách đến trả tại thư viện đúng hạn.\n\n"
            f"Trân trọng,\nBan Quản Lý Thư Viện"
        )

        with smtplib.SMTP(cfg["smtp_server"], int(cfg["smtp_port"]), timeout=6) as server:
            server.starttls()
            server.login(cfg["smtp_email"], cfg["smtp_password"])
            server.send_message(msg)
        return True
    except (smtplib.SMTPException, OSError, ValueError) as e:
        logger.error("Lỗi SMTP khi gửi email tới %s: %s", recipient, e)
        return False
