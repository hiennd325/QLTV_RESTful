import os
import uuid
import shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, status
from backend.models.book import BookModel
from backend.schemas import BookResponse, BookCreate, BookUpdate, InventoryStats, MessageResponse
from backend.dependencies import get_book_model, get_current_user

router = APIRouter(prefix="/api/books", tags=["Books"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "uploads", "covers")


def _save_cover_file(file: UploadFile, prefix: str = "", err_label: str = "lưu ảnh bìa") -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Định dạng ảnh không hợp lệ (hỗ trợ .jpg, .jpeg, .png, .gif, .webp).")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = f"{prefix}{uuid.uuid4().hex[:8] if prefix else uuid.uuid4().hex}{ext}"
    try:
        with open(os.path.join(UPLOAD_DIR, filename), "wb") as buf:
            shutil.copyfileobj(file.file, buf)
        return f"/uploads/covers/{filename}"
    except Exception as ex:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Lỗi khi {err_label}: {ex}")


@router.get("", response_model=List[BookResponse])
def get_books(
    keyword: Optional[str] = Query(None, description="Tìm theo ID, tên sách, tác giả hoặc thể loại"),
    book_model: BookModel = Depends(get_book_model),
    _: dict = Depends(get_current_user),
):
    return book_model.get_all(keyword)


@router.get("/stats/inventory", response_model=InventoryStats)
def get_inventory_stats(book_model: BookModel = Depends(get_book_model), _: dict = Depends(get_current_user)):
    inv = book_model.get_inventory_stats()
    return {
        "books_count": inv["c"],
        "books_total": inv["tot"],
        "books_available": inv["av"],
        "books_borrowed": max(0, inv["tot"] - inv["av"]),
    }


@router.get("/{book_id}", response_model=BookResponse)
def get_book_by_id(book_id: int, book_model: BookModel = Depends(get_book_model), _: dict = Depends(get_current_user)):
    book = book_model.get_by_id(book_id)
    if not book:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy sách với ID: {book_id}")
    return book


@router.post("", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def create_book(req: BookCreate, book_model: BookModel = Depends(get_book_model), _: dict = Depends(get_current_user)):
    t, a, c = req.title.strip(), req.author.strip(), req.category.strip()
    if not c or c == "(Chưa có thể loại)":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng chọn thể loại sách.")
    if not t or req.total <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng nhập tên sách và số lượng hợp lệ (lớn hơn 0).")
    try:
        new_id = book_model.add(t, a, c, req.total, cover_image=req.cover_image)
        return MessageResponse(success=True, message="Thêm sách thành công.", data={"book_id": new_id})
    except Exception as ex:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Lỗi khi thêm sách: {ex}")


@router.put("/{book_id}", response_model=MessageResponse)
def update_book(book_id: int, req: BookUpdate, book_model: BookModel = Depends(get_book_model), _: dict = Depends(get_current_user)):
    t, a, c = req.title.strip(), req.author.strip(), req.category.strip()
    if not c or c == "(Chưa có thể loại)":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng chọn thể loại sách.")
    if not t or req.total <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng nhập tên sách và số lượng hợp lệ.")
    try:
        book_model.update(book_id, t, a, c, req.total, cover_image=req.cover_image)
        return MessageResponse(success=True, message="Cập nhật sách thành công.")
    except ValueError as ve:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(ve))
    except Exception as ex:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Lỗi khi cập nhật sách: {ex}")


@router.post("/upload-cover", response_model=MessageResponse)
def upload_cover_image(file: UploadFile = File(...), _: dict = Depends(get_current_user)):
    url_path = _save_cover_file(file)
    return MessageResponse(success=True, message="Tải lên ảnh bìa thành công.", data={"cover_image": url_path})


@router.post("/{book_id}/cover", response_model=MessageResponse)
def upload_book_cover(
    book_id: int,
    file: UploadFile = File(...),
    book_model: BookModel = Depends(get_book_model),
    _: dict = Depends(get_current_user),
):
    if not book_model.get_by_id(book_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy sách với ID: {book_id}")
    url_path = _save_cover_file(file, prefix=f"book_{book_id}_", err_label="lưu ảnh")
    try:
        book_model.update_cover(book_id, url_path)
        return MessageResponse(success=True, message="Cập nhật ảnh bìa sách thành công.", data={"cover_image": url_path})
    except Exception as ex:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Lỗi khi lưu ảnh: {ex}")


@router.delete("/{book_id}", response_model=MessageResponse)
def delete_book(book_id: int, book_model: BookModel = Depends(get_book_model), _: dict = Depends(get_current_user)):
    if not book_model.get_by_id(book_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy sách với ID: {book_id}")
    try:
        book_model.delete(book_id)
        return MessageResponse(success=True, message="Xóa sách thành công.")
    except Exception as ex:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Lỗi khi xóa sách: {ex}")
