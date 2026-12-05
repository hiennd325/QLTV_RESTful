from datetime import date
from fastapi import APIRouter, Depends
from backend.models.book import BookModel
from backend.models.member import MemberModel
from backend.models.borrow import BorrowModel
from backend.schemas import DashboardResponse, RecentBorrowItem
from backend.dependencies import get_book_model, get_member_model, get_borrow_model, get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardResponse)
def get_dashboard(
    book_model: BookModel = Depends(get_book_model),
    member_model: MemberModel = Depends(get_member_model),
    borrow_model: BorrowModel = Depends(get_borrow_model),
    _: dict = Depends(get_current_user),
):
    inv = book_model.get_inventory_stats()
    today = date.today().strftime("%Y-%m-%d")
    recent_borrows = []
    for r in borrow_model.get_recent(8):
        due = str(r["due_date"])
        st = r["status"]
        display_status = "Quá hạn" if st == "borrowed" and due < today else ("Đang mượn" if st == "borrowed" else "Đã trả")
        recent_borrows.append(RecentBorrowItem(
            id=r["id"], member_name=r["member_name"], book_title=r["book_title"],
            borrow_date=str(r["borrow_date"]), due_date=due, status=st, display_status=display_status,
        ))
    return DashboardResponse(
        books_count=inv["c"],
        books_total=inv["tot"],
        books_available=inv["av"],
        books_borrowed=max(0, inv["tot"] - inv["av"]),
        members_count=member_model.count(),
        borrows_count=borrow_model.count(),
        recent_borrows=recent_borrows,
    )
