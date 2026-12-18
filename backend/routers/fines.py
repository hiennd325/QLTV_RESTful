from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from backend.core import get_config, get_current_user, get_db, handle_500, ok
from backend.database import Database
from backend.models import BorrowModel, FineModel
from backend.schemas import FineActionRequest

fines_router = APIRouter(prefix="/api/fines", tags=["Fines"], dependencies=[Depends(get_current_user)])


def _require_unpaid(model: FineModel, fine_id: int) -> dict:
    fine = model.get(fine_id)
    if not fine:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy phiếu phạt với ID: {fine_id}")
    if fine["status"] != "unpaid":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Phiếu phạt không ở trạng thái chưa thu.")
    return fine


def _sync(model: FineModel, cfg: dict) -> int:
    return handle_500("đồng bộ phiếu phạt", model.backfill, date.today(), cfg.get("fine_per_day", 5000))


# --- Static paths first (route ordering matters) ---
@fines_router.get("")
def get_fines(keyword: Optional[str] = Query(None), status: Optional[str] = Query(None), db: Database = Depends(get_db), cfg: dict = Depends(get_config)):
    model = FineModel(db)
    _sync(model, cfg)
    return model.list(keyword, status)


@fines_router.get("/summary")
def get_fines_summary(sync: bool = Query(True), db: Database = Depends(get_db), cfg: dict = Depends(get_config)):
    model = FineModel(db)
    if sync:
        _sync(model, cfg)
    return handle_500("tổng hợp phiếu phạt", model.summary)


@fines_router.get("/history")
def get_fines_history(member_id: Optional[int] = Query(None), limit: int = Query(100, ge=1, le=500), db: Database = Depends(get_db)):
    return handle_500("lấy lịch sử phiếu phạt", FineModel(db).history, member_id, limit)


@fines_router.post("/backfill")
def backfill_fines(db: Database = Depends(get_db), cfg: dict = Depends(get_config)):
    return ok("Đã đồng bộ phiếu phạt.", {"created": _sync(FineModel(db), cfg)})


@fines_router.get("/{fine_id}")
def get_fine_by_id(fine_id: int, db: Database = Depends(get_db)):
    fine = FineModel(db).get(fine_id)
    if not fine:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy phiếu phạt với ID: {fine_id}")
    return fine


def _require_returned_if_linked(db: Database, fine: dict, msg: str):
    if fine.get("borrow_id"):
        borrow = BorrowModel(db).get(fine["borrow_id"])
        if borrow and borrow.get("status") == "borrowed":
            raise HTTPException(status.HTTP_400_BAD_REQUEST, msg)


@fines_router.post("/{fine_id}/pay")
def pay_fine(fine_id: int, req: FineActionRequest, db: Database = Depends(get_db), current_user: dict = Depends(get_current_user)):
    model = FineModel(db)
    fine = _require_unpaid(model, fine_id)
    _require_returned_if_linked(db, fine, "Vui lòng trả sách trước khi xác nhận thu tiền phạt.")
    paid_by = current_user.get("full_name") or current_user.get("username")
    return ok("Xác nhận nộp phạt thành công.", handle_500("xác nhận nộp phạt", model.confirm_payment, fine_id, paid_by, req.note))


@fines_router.post("/{fine_id}/cancel")
def cancel_fine(fine_id: int, req: FineActionRequest, db: Database = Depends(get_db)):
    model = FineModel(db)
    fine = _require_unpaid(model, fine_id)
    _require_returned_if_linked(db, fine, "Vui lòng trả sách trước khi hủy phiếu phạt.")
    return ok("Đã hủy phiếu phạt.", handle_500("hủy phiếu phạt", model.cancel, fine_id, req.note))
