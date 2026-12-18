from datetime import date
from backend.core import display_status


class ReportModel:
    def __init__(self, db):
        self.db = db

    def dashboard(self) -> dict:
        st = self.db.one(
            "SELECT (SELECT COUNT(*) FROM books) AS books_count, "
            "(SELECT COALESCE(SUM(total), 0) FROM books) AS books_total, "
            "(SELECT COALESCE(SUM(available), 0) FROM books) AS books_available, "
            "(SELECT COUNT(*) FROM members) AS members_count, "
            "(SELECT COUNT(DISTINCT member_id) FROM borrows WHERE status='borrowed') AS active_members_count, "
            "(SELECT COUNT(*) FROM borrows) AS borrows_count"
        )
        tot, av = int(st["books_total"]), int(st["books_available"])
        today = date.today().strftime("%Y-%m-%d")
        recent = self.db.query(
            "SELECT b.id, m.name AS member_name, bk.title AS book_title, b.borrow_date, b.due_date, b.status "
            "FROM borrows b JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id ORDER BY b.id DESC LIMIT 8"
        )
        return {
            "books_count": int(st["books_count"]), "books_total": tot, "books_available": av,
            "books_borrowed": max(0, tot - av), "members_count": int(st["members_count"]),
            "active_members_count": int(st["active_members_count"]),
            "borrows_count": int(st["borrows_count"]),
            "recent_borrows": [{
                **r, "borrow_date": str(r["borrow_date"]), "due_date": str(r["due_date"]),
                "display_status": display_status(r["status"], r["due_date"], today),
            } for r in recent],
        }

    def summary(self, limit: int = 10) -> dict:
        kpi = self.db.one(
            "SELECT (SELECT COUNT(*) FROM books) AS books_count, "
            "(SELECT COUNT(*) FROM members) AS members_count, "
            "(SELECT COUNT(*) FROM borrows) AS borrows_count, "
            "(SELECT COALESCE(SUM(fine_amount), 0) FROM fine_receipts WHERE status='paid') AS fines_total"
        )
        top_books = self.db.query("SELECT bk.title, COUNT(b.id) AS cnt FROM borrows b JOIN books bk ON b.book_id=bk.id GROUP BY bk.id, bk.title ORDER BY cnt DESC LIMIT %s", (limit,))
        top_cats = self.db.query("SELECT bk.category, COUNT(b.id) AS cnt FROM borrows b JOIN books bk ON b.book_id=bk.id GROUP BY bk.category ORDER BY cnt DESC LIMIT %s", (limit,))
        return {
            "kpis": {k: int(v) for k, v in kpi.items()},
            "top_books": [{"title": r["title"], "cnt": int(r["cnt"])} for r in top_books],
            "top_categories": [{"category": r["category"], "cnt": int(r["cnt"])} for r in top_cats],
        }
