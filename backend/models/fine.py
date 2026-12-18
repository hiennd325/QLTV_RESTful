_INSERT_COLS = "(borrow_id, member_id, member_name, member_email, book_title, due_date, fine_amount, overdue_days, note)"
_BORROW_JOIN = "FROM borrows b JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id"


def _format_fine(r: dict) -> dict:
    return {
        **r,
        "id": int(r["id"]),
        "borrow_id": int(r["borrow_id"]) if r.get("borrow_id") is not None else None,
        "member_id": int(r["member_id"]) if r.get("member_id") is not None else None,
        "due_date": str(r["due_date"]),
        "fine_amount": int(r.get("fine_amount") or 0),
        "overdue_days": int(r.get("overdue_days") or 0),
        "paid_at": str(r["paid_at"]) if r.get("paid_at") is not None else None,
        "created_at": str(r["created_at"]) if r.get("created_at") is not None else None,
    }


class FineModel:
    def __init__(self, db):
        self.db = db

    def list(self, keyword: str | None = None, status: str | None = None) -> list[dict]:
        clauses, params = [], []
        if keyword:
            raw = keyword.strip()
            kw = f"%{raw}%"
            clauses.append("(CAST(id AS CHAR)=%s OR CAST(borrow_id AS CHAR)=%s OR member_name LIKE %s OR book_title LIKE %s)")
            params.extend((raw, raw, kw, kw))
        if status:
            clauses.append("status=%s")
            params.append(status)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self.db.query(f"SELECT * FROM fine_receipts{where} ORDER BY (status='unpaid') DESC, id DESC", tuple(params))
        return [_format_fine(r) for r in rows]

    def get(self, fine_id: int) -> dict | None:
        row = self.db.one("SELECT * FROM fine_receipts WHERE id=%s", (fine_id,))
        return _format_fine(row) if row else None

    def summary(self) -> dict:
        row = self.db.one(
            "SELECT SUM(status='unpaid') AS unpaid_count, COALESCE(SUM(IF(status='unpaid', fine_amount, 0)), 0) AS unpaid_amount, "
            "SUM(status='paid') AS paid_count, COALESCE(SUM(IF(status='paid', fine_amount, 0)), 0) AS paid_amount, "
            "SUM(status='cancelled') AS cancelled_count FROM fine_receipts"
        ) or {}
        return {k: int(row.get(k) or 0) for k in ("unpaid_count", "unpaid_amount", "paid_count", "paid_amount", "cancelled_count")}

    def history(self, member_id: int | None = None, limit: int = 100) -> list[dict]:
        sql = "SELECT * FROM fine_receipts WHERE status='paid'" + (" AND member_id=%s" if member_id is not None else "") + " ORDER BY paid_at DESC LIMIT %s"
        params = (member_id, limit) if member_id is not None else (limit,)
        return [_format_fine(r) for r in self.db.query(sql, params)]

    def create_from_borrow(self, borrow_id: int, fine_amount: int, overdue_days: int = 0, note: str | None = None) -> int | None:
        existing = self.db.one("SELECT id, status FROM fine_receipts WHERE borrow_id=%s", (borrow_id,))
        if existing and existing.get("status") != "unpaid":
            return int(existing["id"])
        row = self.db.one(f"SELECT b.member_id, m.name AS member_name, m.email AS member_email, bk.title AS book_title, b.due_date {_BORROW_JOIN} WHERE b.id=%s", (borrow_id,))
        if not row:
            return int(existing["id"]) if existing else None
        if existing:
            self.db.execute(
                "UPDATE fine_receipts SET fine_amount=%s, overdue_days=%s, due_date=%s, member_name=%s, member_email=%s, book_title=%s, note=COALESCE(%s, note) WHERE id=%s AND status='unpaid'",
                (fine_amount, overdue_days, row["due_date"], row["member_name"], row["member_email"], row["book_title"], note, existing["id"]),
            )
            return int(existing["id"])
        return self.db.execute(
            f"INSERT INTO fine_receipts {_INSERT_COLS} VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (borrow_id, row["member_id"], row["member_name"], row["member_email"], row["book_title"], row["due_date"], fine_amount, overdue_days, note),
        )

    def backfill(self, today, fine_per_day: int) -> int:
        today_str = today.strftime("%Y-%m-%d")
        max_before = int(self.db.scalar("SELECT COALESCE(MAX(id), 0) FROM fine_receipts"))

        self.db.execute(
            "DELETE f FROM fine_receipts f JOIN borrows b ON f.borrow_id=b.id "
            "WHERE f.status='unpaid' AND ((b.status='borrowed' AND b.due_date >= %s) OR (b.status='returned' AND b.fine_amount <= 0))",
            (today_str,),
        )
        self.db.execute("DELETE FROM fine_receipts WHERE status='unpaid' AND borrow_id IS NULL")
        self.db.execute(
            "UPDATE fine_receipts f JOIN borrows b ON f.borrow_id=b.id "
            "SET f.fine_amount=b.fine_amount, f.overdue_days=GREATEST(0, DATEDIFF(b.return_date,b.due_date)), f.due_date=b.due_date "
            "WHERE f.status='unpaid' AND b.status='returned' AND b.fine_amount>0"
        )
        self.db.execute(
            f"INSERT INTO fine_receipts {_INSERT_COLS} "
            f"SELECT b.id, b.member_id, m.name, m.email, bk.title, b.due_date, b.fine_amount, GREATEST(0, DATEDIFF(b.return_date,b.due_date)), NULL {_BORROW_JOIN} "
            "WHERE b.status='returned' AND b.fine_amount>0 AND NOT EXISTS (SELECT 1 FROM fine_receipts f WHERE f.borrow_id=b.id)"
        )
        self.db.execute(
            f"INSERT INTO fine_receipts {_INSERT_COLS} "
            f"SELECT b.id, b.member_id, m.name, m.email, bk.title, b.due_date, DATEDIFF(%s,b.due_date)*%s, DATEDIFF(%s,b.due_date), 'Tự động tạo do quá hạn' {_BORROW_JOIN} "
            "WHERE b.status='borrowed' AND b.due_date < %s AND NOT EXISTS (SELECT 1 FROM fine_receipts f WHERE f.borrow_id=b.id)",
            (today_str, fine_per_day, today_str, today_str),
        )
        self.db.execute(
            "UPDATE fine_receipts f JOIN borrows b ON f.borrow_id=b.id JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id "
            "SET f.fine_amount=DATEDIFF(%s,b.due_date)*%s, f.overdue_days=DATEDIFF(%s,b.due_date), f.due_date=b.due_date, "
            "f.member_name=m.name, f.member_email=m.email, f.book_title=bk.title "
            "WHERE f.status='unpaid' AND b.status='borrowed' AND b.due_date < %s",
            (today_str, fine_per_day, today_str, today_str),
        )
        return int(self.db.scalar("SELECT COUNT(*) FROM fine_receipts WHERE id > %s", (max_before,)))

    def confirm_payment(self, fine_id: int, paid_by: str, note: str | None = None) -> dict | None:
        self.db.execute("UPDATE fine_receipts SET status='paid', paid_at=NOW(), paid_by=%s, note=COALESCE(%s, note) WHERE id=%s AND status='unpaid'", (paid_by, note, fine_id))
        return self.get(fine_id)

    def cancel(self, fine_id: int, note: str | None = None) -> dict | None:
        self.db.execute("UPDATE fine_receipts SET status='cancelled', note=COALESCE(%s, note) WHERE id=%s AND status='unpaid'", (note, fine_id))
        return self.get(fine_id)
