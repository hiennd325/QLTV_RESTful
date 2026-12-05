from datetime import date, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from backend.models.book import BookModel
from backend.models.borrow import BorrowModel
from backend.schemas import BorrowResponse, BorrowCreate, BorrowRenew, ReturnResponse, MessageResponse
from backend.dependencies import get_borrow_model, get_book_model, get_config, get_current_user

router = APIRouter(prefix="/api/borrows", tags=["Borrows"])


def _format_borrow_rows(rows):
    today = date.today().strftime("%Y-%m-%d")
    formatted = []
    for r in rows:
        item = dict(r)
        due = str(item["due_date"])
        st = item["status"]
        item["display_status"] = "Quá hạn" if st == "borrowed" and due < today else ("Đang mượn" if st == "borrowed" else "Đã trả")
        item["borrow_date"] = str(item["borrow_date"])
        item["due_date"] = due
        item["return_date"] = str(item["return_date"]) if item["return_date"] else None
        item["fine_amount"] = item.get("fine_amount") or 0
        item["renew_count"] = item.get("renew_count") or 0
        formatted.append(item)
    return formatted


@router.get("", response_model=List[BorrowResponse])
def get_borrows(
    keyword: Optional[str] = Query(None, description="Tìm theo ID phiếu, tên độc giả hoặc tên sách"),
    borrow_model: BorrowModel = Depends(get_borrow_model),
    _: dict = Depends(get_current_user),
):
    return _format_borrow_rows(borrow_model.get_all(keyword))


@router.get("/book/{book_id}", response_model=List[BorrowResponse])
def get_borrows_by_book(book_id: int, borrow_model: BorrowModel = Depends(get_borrow_model), _: dict = Depends(get_current_user)):
    return _format_borrow_rows(borrow_model.get_by_book_id(book_id))


@router.get("/member/{member_id}", response_model=List[BorrowResponse])
def get_borrows_by_member(member_id: int, borrow_model: BorrowModel = Depends(get_borrow_model), _: dict = Depends(get_current_user)):
    return _format_borrow_rows(borrow_model.get_by_member_id(member_id))


@router.post("", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def borrow_book(
    req: BorrowCreate,
    borrow_model: BorrowModel = Depends(get_borrow_model),
    book_model: BookModel = Depends(get_book_model),
    _: dict = Depends(get_current_user),
):
    book = book_model.get_by_id(req.book_id)
    if not book:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy sách có mã {req.book_id}.")
    if book["available"] <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Sách này hiện đã được mượn hết.")

    b_date = date.today()
    b_str = b_date.strftime("%Y-%m-%d")
    d_str = (b_date + timedelta(days=req.days)).strftime("%Y-%m-%d")
    try:
        new_id = borrow_model.create_borrow(req.book_id, req.member_id, b_str, d_str)
        return MessageResponse(
            success=True,
            message=f"Đã ghi nhận mượn sách. Hạn trả: {d_str}",
            data={"borrow_id": new_id, "borrow_date": b_str, "due_date": d_str},
        )
    except Exception as ex:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Lỗi khi ghi nhận mượn: {ex}")


@router.post("/{borrow_id}/renew", response_model=MessageResponse)
def renew_book(
    borrow_id: int,
    req: Optional[BorrowRenew] = None,
    borrow_model: BorrowModel = Depends(get_borrow_model),
    _: dict = Depends(get_current_user),
):
    days = req.days if req else 7
    try:
        res = borrow_model.renew_borrow(borrow_id, extend_days=days)
        return MessageResponse(
            success=True,
            message=f"Gia hạn thành công thêm {days} ngày! Hạn trả mới: {res['new_due_date']} (Lần gia hạn: {res['renew_count']}/2).",
            data=res,
        )
    except ValueError as ve:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(ve))
    except Exception as ex:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Lỗi khi gia hạn: {ex}")


@router.post("/{borrow_id}/return", response_model=ReturnResponse)
def return_book(
    borrow_id: int,
    borrow_model: BorrowModel = Depends(get_borrow_model),
    cfg: dict = Depends(get_config),
    _: dict = Depends(get_current_user),
):
    try:
        res = borrow_model.return_borrow(borrow_id, cfg.get("fine_per_day", 5000))
        fine, over_days = res["fine_amount"], res["overdue_days"]
        msg = f"Đã trả sách ngày {res['return_date']}."
        if fine > 0:
            msg += f" Quá hạn {over_days} ngày. Phí phạt: {fine:,} VND."
        return ReturnResponse(borrow_id=borrow_id, return_date=res["return_date"], overdue_days=over_days, fine_amount=fine, message=msg)
    except ValueError as ve:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(ve))
    except Exception as ex:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Lỗi khi trả sách: {ex}")
