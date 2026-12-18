from datetime import date, timedelta
from typing import Optional
import logging
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from backend.core import get_config, get_current_user, get_db, handle_500, ok, parse_date, send_reminder_email
from backend.database import Database
from backend.models import BookModel, BorrowModel, FineModel, MemberModel
from backend.schemas import BorrowCreate, BorrowRenew, EmailReminderRequest

logger = logging.getLogger(__name__)

_AUTH = [Depends(get_current_user)]
borrows_router = APIRouter(prefix="/api/borrows", tags=["Borrows"], dependencies=_AUTH)
overdue_router = APIRouter(prefix="/api/overdue", tags=["Overdue"], dependencies=_AUTH)

def _get_active_borrow(model: BorrowModel, borrow_id: int, returned_msg: str):
    b = model.get(borrow_id)
    if not b:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Không tìm thấy phiếu mượn ID: {borrow_id}")
    if b["status"] == "returned":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, returned_msg)
    return b

# --- Borrows ---
@borrows_router.get("")
def get_borrows(keyword: Optional[str] = Query(None), db: Database = Depends(get_db)):
    return BorrowModel(db).list(keyword)

@borrows_router.get("/book/{book_id}")
def get_borrows_by_book(book_id: int, db: Database = Depends(get_db)):
    return BorrowModel(db).by_book(book_id)

@borrows_router.get("/member/{member_id}")
def get_borrows_by_member(member_id: int, db: Database = Depends(get_db)):
    return BorrowModel(db).by_member(member_id)

@borrows_router.post("", status_code=status.HTTP_201_CREATED)
def borrow_book(req: BorrowCreate, db: Database = Depends(get_db)):
    book = BookModel(db).get(req.book_id)
    if not book:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy sách có mã {req.book_id}.")
    if not MemberModel(db).exists(req.member_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy độc giả có mã {req.member_id}.")
    if book["available"] <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Sách này hiện đã được mượn hết.")
    b_date = date.today()
    b_str, d_str = b_date.strftime("%Y-%m-%d"), (b_date + timedelta(days=req.days)).strftime("%Y-%m-%d")
    new_id = handle_500("ghi nhận mượn", BorrowModel(db).create, req.book_id, req.member_id, b_str, d_str)
    if new_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Sách này hiện đã được mượn hết.")
    return ok(f"Đã ghi nhận mượn sách. Hạn trả: {d_str}", {"borrow_id": new_id, "borrow_date": b_str, "due_date": d_str})

@borrows_router.post("/{borrow_id}/renew")
def renew_book(borrow_id: int, req: Optional[BorrowRenew] = None, db: Database = Depends(get_db)):
    days = req.days if req else 7
    model = BorrowModel(db)
    b = _get_active_borrow(model, borrow_id, "Phiếu mượn này đã được trả sách, không thể gia hạn.")
    renews = b.get("renew_count") or 0
    if renews >= 2:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Phiếu mượn này đã đạt giới hạn gia hạn tối đa (2 lần).")
    due = parse_date(b["due_date"])
    if due < date.today():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Phiếu mượn đã quá hạn, không thể gia hạn. Vui lòng thanh toán phạt và hoàn trả sách.")
    new_due = (due + timedelta(days=days)).strftime("%Y-%m-%d")
    handle_500("gia hạn", model.renew, borrow_id, new_due)
    res = {"borrow_id": borrow_id, "old_due_date": str(due), "new_due_date": new_due, "renew_count": renews + 1, "extended_days": days}
    return ok(f"Gia hạn thành công thêm {days} ngày! Hạn trả mới: {new_due} (Lần gia hạn: {renews + 1}/2).", res)

@borrows_router.post("/{borrow_id}/return")
def return_book(borrow_id: int, db: Database = Depends(get_db), cfg: dict = Depends(get_config)):
    model = BorrowModel(db)
    b = _get_active_borrow(model, borrow_id, "Sách này đã được trả trước đó.")
    ret_date = date.today()
    over_days = max(0, (ret_date - parse_date(b["due_date"])).days)
    fine = over_days * cfg.get("fine_per_day", 5000)
    ret_str = ret_date.strftime("%Y-%m-%d")
    updated = handle_500("trả sách", model.mark_returned, borrow_id, b["book_id"], ret_str, fine)
    if not updated:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Sách này đã được trả trước đó.")
    if fine > 0:
        try:
            FineModel(db).create_from_borrow(borrow_id, fine, over_days)
        except Exception as e:
            logger.error("Không tạo được phiếu phạt cho phiếu mượn %s: %s", borrow_id, e)
    msg = f"Đã trả sách ngày {ret_str}." + (f" Quá hạn {over_days} ngày. Phí phạt: {fine:,} VND." if fine > 0 else "")
    return {"borrow_id": borrow_id, "return_date": ret_str, "overdue_days": over_days, "fine_amount": fine, "message": msg}

# --- Overdue ---
@overdue_router.get("")
def get_overdue(db: Database = Depends(get_db), cfg: dict = Depends(get_config)):
    try:
        FineModel(db).backfill(date.today(), cfg.get("fine_per_day", 5000))
    except Exception as e:
        logger.error("Không đồng bộ được phiếu phạt quá hạn: %s", e)
    return BorrowModel(db).overdue(date.today(), cfg.get("fine_per_day", 5000))

@overdue_router.post("/send-reminder")
def send_reminder(req: EmailReminderRequest, bg: BackgroundTasks, cfg: dict = Depends(get_config)):
    fine_str = f"{req.fine:,} VND" if req.fine else None
    bg.add_task(send_reminder_email, cfg, req.recipient, req.name, req.book_title, req.due_date, fine_str)
    return ok(f"Đã lên lịch gửi email nhắc nhở tới {req.recipient}.")

@overdue_router.post("/send-bulk")
def send_bulk_reminders(bg: BackgroundTasks, db: Database = Depends(get_db), cfg: dict = Depends(get_config)):
    today = date.today()
    rows = BorrowModel(db).due_for_reminder(today.strftime("%Y-%m-%d"))
    if not rows:
        return ok("Không có độc giả nào đến hạn hoặc quá hạn hôm nay.")
    rate = cfg.get("fine_per_day", 5000)
    def _send_all():
        for r in rows:
            over = max(0, (today - parse_date(r["due_date"])).days)
            fine_str = f"{over * rate:,} VND" if over > 0 else None
            send_reminder_email(cfg, r["email"], r["name"], r["title"], str(r["due_date"]), fine_str)
    bg.add_task(_send_all)
    return ok(f"Đã lên lịch gửi email hàng loạt tới {len(rows)} độc giả.", {"count": len(rows)})
