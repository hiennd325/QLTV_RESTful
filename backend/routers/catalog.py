import os, shutil, uuid
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from backend.core import UPLOAD_DIR, get_current_user, get_db, handle_500, ok
from backend.database import Database
from backend.models import BookModel, CategoryModel, MemberModel
from backend.schemas import BookCreate, CategoryCreate, MemberCreate

_AUTH = [Depends(get_current_user)]
categories_router = APIRouter(prefix="/api/categories", tags=["Categories"], dependencies=_AUTH)
books_router = APIRouter(prefix="/api/books", tags=["Books"], dependencies=_AUTH)
members_router = APIRouter(prefix="/api/members", tags=["Members"], dependencies=_AUTH)

ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
COVER_DIR = os.path.join(UPLOAD_DIR, "covers")

# --- Categories ---
@categories_router.get("")
def get_categories(keyword: Optional[str] = Query(None), db: Database = Depends(get_db)):
    return CategoryModel(db).list(keyword)

@categories_router.get("/names")
def get_category_names(db: Database = Depends(get_db)):
    return CategoryModel(db).names()

@categories_router.get("/{cat_id}")
def get_category_by_id(cat_id: int, db: Database = Depends(get_db)):
    model = CategoryModel(db)
    cat = model.get(cat_id)
    if not cat:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy thể loại.")
    return {**cat, "book_count": model.book_count(cat["name"])}

@categories_router.post("", status_code=status.HTTP_201_CREATED)
def create_category(req: CategoryCreate, db: Database = Depends(get_db)):
    name = req.name.strip()
    if not name:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng nhập tên thể loại.")
    model = CategoryModel(db)
    if model.find_by_name(name):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Thể loại '{name}' đã tồn tại.")
    new_id = handle_500("thêm thể loại", model.create, name)
    return ok(f"Thêm thể loại '{name}' thành công.", {"category_id": new_id})

@categories_router.put("/{cat_id}")
def update_category(cat_id: int, req: CategoryCreate, db: Database = Depends(get_db)):
    name = req.name.strip()
    if not name:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Tên thể loại không được để trống.")
    model = CategoryModel(db)
    existing = model.find_by_name(name)
    if existing and existing["id"] != cat_id:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Tên thể loại '{name}' đã được sử dụng.")
    old = model.get(cat_id)
    if not old:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy thể loại với ID: {cat_id}")
    handle_500("cập nhật thể loại", model.rename, cat_id, old["name"], name)
    return ok("Cập nhật thể loại thành công.")

@categories_router.delete("/{cat_id}")
def delete_category(cat_id: int, db: Database = Depends(get_db)):
    model = CategoryModel(db)
    cat = model.get(cat_id)
    if not cat:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Không tìm thấy thể loại với ID: {cat_id}")
    cnt = model.book_count(cat["name"])
    if cnt > 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Không thể xóa thể loại '{cat['name']}' vì đang có {cnt} cuốn sách thuộc thể loại này.")
    handle_500("xóa thể loại", model.delete, cat_id)
    return ok("Xóa thể loại thành công.")

# --- Books ---
def _validate_book(req: BookCreate, total_err: str):
    t, c = req.title.strip(), req.category.strip()
    if not c or c == "(Chưa có thể loại)":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng chọn thể loại sách.")
    if not t or req.total <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, total_err)
    return t, c

def _save_cover(file: UploadFile, prefix: str = "", label: str = "lưu ảnh bìa") -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Định dạng ảnh không hợp lệ (hỗ trợ .jpg, .jpeg, .png, .gif, .webp).")
    os.makedirs(COVER_DIR, exist_ok=True)
    fname = f"{prefix}{uuid.uuid4().hex[:8] if prefix else uuid.uuid4().hex}{ext}"
    def _write():
        with open(os.path.join(COVER_DIR, fname), "wb") as buf:
            shutil.copyfileobj(file.file, buf)
        return f"/uploads/covers/{fname}"
    return handle_500(label, _write)

@books_router.get("")
def get_books(keyword: Optional[str] = Query(None), db: Database = Depends(get_db)):
    return BookModel(db).list(keyword)

@books_router.get("/stats/inventory")
def get_inventory_stats(db: Database = Depends(get_db)):
    return BookModel(db).inventory_stats()

@books_router.post("/upload-cover")
def upload_cover_image(file: UploadFile = File(...)):
    return ok("Tải lên ảnh bìa thành công.", {"cover_image": _save_cover(file)})

@books_router.get("/{book_id}")
def get_book_by_id(book_id: int, db: Database = Depends(get_db)):
    book = BookModel(db).get(book_id)
    if not book:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy sách với ID: {book_id}")
    return book

@books_router.post("", status_code=status.HTTP_201_CREATED)
def create_book(req: BookCreate, db: Database = Depends(get_db)):
    t, c = _validate_book(req, "Vui lòng nhập tên sách và số lượng hợp lệ (lớn hơn 0).")
    new_id = handle_500("thêm sách", BookModel(db).create, t, req.author.strip(), c, req.total, req.cover_image)
    return ok("Thêm sách thành công.", {"book_id": new_id})

@books_router.put("/{book_id}")
def update_book(book_id: int, req: BookCreate, db: Database = Depends(get_db)):
    t, c = _validate_book(req, "Vui lòng nhập tên sách và số lượng hợp lệ.")
    model = BookModel(db)
    old = model.get(book_id)
    if not old:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy sách với ID: {book_id}")
    borrowed = max(0, old["total"] - old["available"])
    if req.total < borrowed:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Tổng số sách ({req.total}) không thể nhỏ hơn số cuốn đang được mượn ({borrowed}).")
    handle_500("cập nhật sách", model.update, book_id, old, t, req.author.strip(), c, req.total, req.cover_image)
    return ok("Cập nhật sách thành công.")

@books_router.post("/{book_id}/cover")
def upload_book_cover(book_id: int, file: UploadFile = File(...), db: Database = Depends(get_db)):
    model = BookModel(db)
    if not model.exists(book_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy sách với ID: {book_id}")
    url = _save_cover(file, prefix=f"book_{book_id}_", label="lưu ảnh")
    handle_500("lưu ảnh", model.set_cover, book_id, url)
    return ok("Cập nhật ảnh bìa sách thành công.", {"cover_image": url})

@books_router.delete("/{book_id}")
def delete_book(book_id: int, db: Database = Depends(get_db)):
    model = BookModel(db)
    if not model.exists(book_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy sách với ID: {book_id}")
    if cnt := model.active_borrow_count(book_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Không thể xóa sách vì đang có {cnt} lượt mượn chưa trả.")
    handle_500("xóa sách", model.delete, book_id)
    return ok("Xóa sách thành công.")

# --- Members ---
@members_router.get("")
def get_members(keyword: Optional[str] = Query(None), db: Database = Depends(get_db)):
    return MemberModel(db).list(keyword)

@members_router.get("/{member_id}")
def get_member_by_id(member_id: int, db: Database = Depends(get_db)):
    model = MemberModel(db)
    m = model.get(member_id)
    if not m:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy độc giả với ID: {member_id}")
    return {**m, "active_borrows": model.active_borrow_count(member_id)}

@members_router.post("", status_code=status.HTTP_201_CREATED)
def create_member(req: MemberCreate, db: Database = Depends(get_db)):
    n, e, p = req.name.strip(), req.email.strip(), req.phone.strip()
    if not n or "@" not in e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng nhập họ tên và email hợp lệ.")
    new_id = handle_500("thêm độc giả", MemberModel(db).create, n, e, p)
    return ok("Thêm độc giả thành công.", {"member_id": new_id})

@members_router.put("/{member_id}")
def update_member(member_id: int, req: MemberCreate, db: Database = Depends(get_db)):
    n, e, p = req.name.strip(), req.email.strip(), req.phone.strip()
    if not n or "@" not in e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng nhập họ tên và email hợp lệ.")
    model = MemberModel(db)
    if not model.exists(member_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy độc giả với ID: {member_id}")
    handle_500("cập nhật độc giả", model.update, member_id, n, e, p)
    return ok("Cập nhật độc giả thành công.")

@members_router.delete("/{member_id}")
def delete_member(member_id: int, db: Database = Depends(get_db)):
    model = MemberModel(db)
    if not model.exists(member_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy độc giả với ID: {member_id}")
    if active := model.active_borrow_count(member_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Không thể xóa độc giả vì đang mượn {active} cuốn sách chưa trả.")
    if unpaid := model.unpaid_fine_count(member_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Không thể xóa độc giả vì còn {unpaid} phiếu phạt chưa thanh toán.")
    handle_500("xóa độc giả", model.delete, member_id)
    return ok("Xóa độc giả thành công.")
