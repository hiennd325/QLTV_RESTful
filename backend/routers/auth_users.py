from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from backend.core import create_token, get_current_user, get_db, handle_500, hash_password, ok, require_admin
from backend.database import Database
from backend.models import UserModel
from backend.schemas import ChangePasswordRequest, LoginRequest, UserCreate, UserLockRequest, UserUpdate

auth_router = APIRouter(prefix="/api/auth", tags=["Auth"])
users_router = APIRouter(prefix="/api/users", tags=["Users"], dependencies=[Depends(require_admin)])

def _check_lock(user_id: int, current_id: int, target: dict, model: UserModel):
    if user_id == current_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không thể tự khóa tài khoản của chính mình.")
    if target["role"] == "admin" and model.count_admins(active_only=True) <= 1:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không thể khóa tài khoản quản trị viên duy nhất đang hoạt động.")

@auth_router.post("/login")
def login(req: LoginRequest, db: Database = Depends(get_db)):
    u, p = req.username.strip(), req.password.strip()
    if not u or not p:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
    user = UserModel(db).authenticate(u, hash_password(p))
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tên đăng nhập hoặc mật khẩu không chính xác.")
    if user["is_locked"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Tài khoản này đã bị khóa. Vui lòng liên hệ Quản trị viên.")
    token = create_token({"id": user["id"], "username": user["username"], "role": user["role"]})
    return {"access_token": token, "token_type": "bearer", "user": user}

@auth_router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

@auth_router.post("/change-password")
def change_password(req: ChangePasswordRequest, db: Database = Depends(get_db), current_user: dict = Depends(get_current_user)):
    old_pw, new_pw = req.old_password.strip(), req.new_password.strip()
    model = UserModel(db)
    if not model.verify_password(current_user["id"], hash_password(old_pw)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu hiện tại không chính xác.")
    if len(new_pw) < 4:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu mới phải có ít nhất 4 ký tự.")
    handle_500("đổi mật khẩu", model.set_password, current_user["id"], hash_password(new_pw))
    return ok("Đổi mật khẩu thành công.")

@users_router.get("")
def get_users(keyword: Optional[str] = Query(None), db: Database = Depends(get_db)):
    return UserModel(db).list(keyword)

@users_router.get("/{user_id}")
def get_user_by_id(user_id: int, db: Database = Depends(get_db)):
    user = UserModel(db).get(user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy người dùng.")
    return user

@users_router.post("", status_code=status.HTTP_201_CREATED)
def create_user(req: UserCreate, db: Database = Depends(get_db)):
    u, p, fn, r = req.username.strip(), req.password.strip(), req.full_name.strip(), req.role.strip().lower()
    if not u or not p or not fn:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng nhập đầy đủ thông tin: tên đăng nhập, mật khẩu và họ tên.")
    if len(u) < 3:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Tên đăng nhập phải có ít nhất 3 ký tự.")
    if len(p) < 4:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu phải có ít nhất 4 ký tự.")
    if r not in ("admin", "staff"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vai trò không hợp lệ (chỉ chấp nhận admin hoặc staff).")
    model = UserModel(db)
    if model.username_exists(u):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Tên đăng nhập '{u}' đã tồn tại.")
    new_id = handle_500("thêm người dùng", model.create, u, hash_password(p), fn, r, req.is_locked)
    return ok("Thêm người dùng thành công.", {"user_id": new_id})

@users_router.put("/{user_id}")
def update_user(user_id: int, req: UserUpdate, db: Database = Depends(get_db), current_user: dict = Depends(require_admin)):
    fn, r = req.full_name.strip(), req.role.strip().lower()
    p = req.password.strip() if req.password else None
    if not fn:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Họ và tên không được để trống.")
    if r not in ("admin", "staff"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vai trò không hợp lệ.")
    if p and len(p) < 4:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu mới phải có ít nhất 4 ký tự.")
    model = UserModel(db)
    user = model.get(user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy người dùng.")
    if user["role"] == "admin" and r != "admin" and model.count_admins() <= 1:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không thể chuyển quyền admin cuối cùng trong hệ thống.")
    if req.is_locked:
        _check_lock(user_id, current_user["id"], user, model)
    handle_500("cập nhật người dùng", model.update, user_id, fn, r, hash_password(p) if p else None, req.is_locked)
    return ok("Cập nhật người dùng thành công.")

@users_router.put("/{user_id}/lock")
def toggle_user_lock(user_id: int, req: UserLockRequest, db: Database = Depends(get_db), current_user: dict = Depends(require_admin)):
    model = UserModel(db)
    target = model.get(user_id)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy người dùng.")
    if req.is_locked:
        _check_lock(user_id, current_user["id"], target, model)
    model.set_locked(user_id, req.is_locked)
    return ok(f"{'Khóa' if req.is_locked else 'Mở khóa'} tài khoản thành công.")

@users_router.delete("/{user_id}")
def delete_user(user_id: int, db: Database = Depends(get_db), current_user: dict = Depends(require_admin)):
    if user_id == current_user["id"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không thể xóa chính tài khoản đang đăng nhập.")
    model = UserModel(db)
    user = model.get(user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy người dùng.")
    if user["role"] == "admin" and model.count_admins() <= 1:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không thể xóa tài khoản admin duy nhất trong hệ thống.")
    handle_500("xóa người dùng", model.delete, user_id)
    return ok("Xóa người dùng thành công.")
