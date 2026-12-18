from contextlib import closing
from datetime import date
from backend.core import BORROW_SELECT, display_status, parse_date


def _format_borrows(rows: list[dict]) -> list[dict]:
    today = date.today().strftime("%Y-%m-%d")
    return [{
        **r,
        "display_status": display_status(r["status"], r["due_date"], today),
        "borrow_date": str(r["borrow_date"]),
        "due_date": str(r["due_date"]),
        "return_date": str(r["return_date"]) if r["return_date"] else None,
        "fine_amount": int(r.get("fine_amount") or 0),
        "renew_count": int(r.get("renew_count") or 0),
    } for r in rows]


class BorrowModel:
    def __init__(self, db):
        self.db = db

    def list(self, keyword: str | None = None, limit: int | None = None) -> list[dict]:
        if keyword:
            raw = keyword.strip()
            kw = f"%{raw}%"
            rows = self.db.query(f"{BORROW_SELECT} WHERE CAST(b.id AS CHAR)=%s OR m.name LIKE %s OR bk.title LIKE %s OR CAST(m.id AS CHAR)=%s OR CAST(bk.id AS CHAR)=%s ORDER BY b.id DESC", (raw, kw, kw, raw, raw))
        elif limit:
            rows = self.db.query(f"{BORROW_SELECT} ORDER BY b.id DESC LIMIT %s", (limit,))
        else:
            rows = self.db.query(f"{BORROW_SELECT} ORDER BY b.id DESC")
        return _format_borrows(rows)

    def by_book(self, book_id: int) -> list[dict]:
        return _format_borrows(self.db.query(f"{BORROW_SELECT} WHERE b.book_id=%s ORDER BY b.id DESC", (book_id,)))

    def by_member(self, member_id: int) -> list[dict]:
        return _format_borrows(self.db.query(f"{BORROW_SELECT} WHERE b.member_id=%s ORDER BY b.id DESC", (member_id,)))

    def get(self, borrow_id: int) -> dict | None:
        return self.db.one("SELECT * FROM borrows WHERE id=%s", (borrow_id,))

    def create(self, book_id: int, member_id: int, borrow_date: str, due_date: str) -> int | None:
        if self.db.connection_error:
            raise RuntimeError(f"Chưa kết nối được MySQL: {self.db.connection_error}")
        with closing(self.db.get_connection()) as conn:
            conn.autocommit = False
            try:
                with conn.cursor() as cur:
                    cur.execute("UPDATE books SET available = available - 1 WHERE id=%s AND available > 0", (book_id,))
                    if cur.rowcount == 0:
                        conn.rollback()
                        return None
                    cur.execute(
                        "INSERT INTO borrows (book_id, member_id, borrow_date, due_date, status, renew_count) VALUES (%s, %s, %s, %s, 'borrowed', 0)",
                        (book_id, member_id, borrow_date, due_date),
                    )
                    bid = cur.lastrowid
                conn.commit()
                return bid
            except Exception:
                conn.rollback()
                raise

    def renew(self, borrow_id: int, new_due_date: str):
        self.db.execute("UPDATE borrows SET due_date=%s, renew_count=COALESCE(renew_count, 0) + 1 WHERE id=%s", (new_due_date, borrow_id))

    def mark_returned(self, borrow_id: int, book_id: int, return_date: str, fine_amount: int) -> bool:
        if self.db.connection_error:
            raise RuntimeError(f"Chưa kết nối được MySQL: {self.db.connection_error}")
        with closing(self.db.get_connection()) as conn:
            conn.autocommit = False
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE borrows SET return_date=%s, fine_amount=%s, status='returned' WHERE id=%s AND status='borrowed'",
                        (return_date, fine_amount, borrow_id),
                    )
                    if cur.rowcount == 0:
                        conn.rollback()
                        return False
                    cur.execute("UPDATE books SET available = available + 1 WHERE id=%s", (book_id,))
                conn.commit()
                return True
            except Exception:
                conn.rollback()
                raise

    def overdue(self, today: date, fine_per_day: int) -> dict:
        rows = self.db.query(
            "SELECT b.id, m.name, m.email, bk.title, b.due_date FROM borrows b "
            "JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id "
            "WHERE b.status='borrowed' AND b.due_date < %s ORDER BY b.due_date ASC",
            (today.strftime("%Y-%m-%d"),),
        )
        items, total_fine = [], 0
        for r in rows:
            over = (today - parse_date(r["due_date"])).days
            fine = over * fine_per_day
            total_fine += fine
            items.append({"id": r["id"], "name": r["name"], "email": r["email"], "title": r["title"], "due_date": str(r["due_date"]), "overdue_days": over, "fine_amount": fine})
        return {"items": items, "total_fine": total_fine}

    def due_for_reminder(self, today_str: str) -> list[dict]:
        return self.db.query(
            "SELECT m.name, m.email, bk.title, b.due_date FROM borrows b "
            "JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id "
            "WHERE b.status='borrowed' AND b.due_date <= %s",
            (today_str,),
        )
