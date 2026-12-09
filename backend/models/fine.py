def _format_fine(row: dict) -> dict:
    return {
        "id": int(row["id"]),
        "borrow_id": int(row["borrow_id"]) if row.get("borrow_id") is not None else None,
        "member_id": int(row["member_id"]) if row.get("member_id") is not None else None,
        "member_name": row.get("member_name"),
        "member_email": row.get("member_email"),
        "book_title": row.get("book_title"),
        "due_date": str(row["due_date"]),
        "fine_amount": int(row.get("fine_amount") or 0),
        "overdue_days": int(row.get("overdue_days") or 0),
        "status": row.get("status"),
        "paid_at": str(row["paid_at"]) if row.get("paid_at") is not None else None,
        "paid_by": row.get("paid_by"),
        "note": row.get("note"),
        "created_at": str(row["created_at"]) if row.get("created_at") is not None else None,
    }


class FineModel:
    def __init__(self, db):
        self.db = db

    def list(self, keyword: str | None = None, status: str | None = None) -> list[dict]:
        if keyword:
            raw = keyword.strip()
            kw = f"%{raw}%"
            sql = (
                "SELECT * FROM fine_receipts "
                "WHERE (CAST(id AS CHAR)=%s OR CAST(borrow_id AS CHAR)=%s OR member_name LIKE %s OR book_title LIKE %s)"
            )
            params = (raw, raw, kw, kw)
            if status:
                sql += " AND status=%s"
                params = params + (status,)
            sql += " ORDER BY (status='unpaid') DESC, id DESC"
            rows = self.db.query(sql, params)
        elif status:
            rows = self.db.query("SELECT * FROM fine_receipts WHERE status=%s ORDER BY (status='unpaid') DESC, id DESC", (status,))
        else:
            rows = self.db.query("SELECT * FROM fine_receipts ORDER BY (status='unpaid') DESC, id DESC")
        return [_format_fine(r) for r in rows]

    def get(self, fine_id: int) -> dict | None:
        row = self.db.one("SELECT * FROM fine_receipts WHERE id=%s", (fine_id,))
        return _format_fine(row) if row else None

    def summary(self) -> dict:
        row = self.db.one(
            "SELECT "
            "SUM(CASE WHEN status='unpaid' THEN 1 ELSE 0 END) AS unpaid_count, "
            "COALESCE(SUM(CASE WHEN status='unpaid' THEN fine_amount ELSE 0 END), 0) AS unpaid_amount, "
            "SUM(CASE WHEN status='paid' THEN 1 ELSE 0 END) AS paid_count, "
            "COALESCE(SUM(CASE WHEN status='paid' THEN fine_amount ELSE 0 END), 0) AS paid_amount, "
            "SUM(CASE WHEN status='cancelled' THEN 1 ELSE 0 END) AS cancelled_count "
            "FROM fine_receipts"
        ) or {}
        return {
            "unpaid_count": int(row.get("unpaid_count") or 0),
            "unpaid_amount": int(row.get("unpaid_amount") or 0),
            "paid_count": int(row.get("paid_count") or 0),
            "paid_amount": int(row.get("paid_amount") or 0),
            "cancelled_count": int(row.get("cancelled_count") or 0),
        }

    def history(self, member_id: int | None = None, limit: int = 100) -> list[dict]:
        if member_id is not None:
            rows = self.db.query(
                "SELECT * FROM fine_receipts WHERE status='paid' AND member_id=%s ORDER BY paid_at DESC LIMIT %s",
                (member_id, limit),
            )
        else:
            rows = self.db.query(
                "SELECT * FROM fine_receipts WHERE status='paid' ORDER BY paid_at DESC LIMIT %s",
                (limit,),
            )
        return [_format_fine(r) for r in rows]

    def create_from_borrow(self, borrow_id: int, fine_amount: int, overdue_days: int = 0, note: str | None = None) -> int | None:
        existing = self.db.one("SELECT id, status FROM fine_receipts WHERE borrow_id=%s", (borrow_id,))
        if existing:
            if existing.get("status") == "unpaid":
                row = self.db.one(
                    "SELECT b.member_id, m.name AS member_name, m.email AS member_email, bk.title AS book_title, b.due_date "
                    "FROM borrows b JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id WHERE b.id=%s",
                    (borrow_id,),
                )
                if row:
                    self.db.execute(
                        "UPDATE fine_receipts SET fine_amount=%s, overdue_days=%s, due_date=%s, member_name=%s, member_email=%s, book_title=%s, note=COALESCE(%s, note) "
                        "WHERE id=%s AND status='unpaid'",
                        (fine_amount, overdue_days, row["due_date"], row["member_name"], row["member_email"], row["book_title"], note, existing["id"]),
                    )
            return int(existing["id"])
        row = self.db.one(
            "SELECT b.member_id, m.name AS member_name, m.email AS member_email, bk.title AS book_title, b.due_date "
            "FROM borrows b JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id WHERE b.id=%s",
            (borrow_id,),
        )
        if not row:
            return None
        return self.db.execute(
            "INSERT INTO fine_receipts (borrow_id, member_id, member_name, member_email, book_title, due_date, fine_amount, overdue_days, status, paid_at, paid_by, note) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'unpaid', NULL, NULL, %s)",
            (borrow_id, row["member_id"], row["member_name"], row["member_email"], row["book_title"], row["due_date"], fine_amount, overdue_days, note),
        )

    def backfill(self, today, fine_per_day: int) -> int:
        today_str = today.strftime("%Y-%m-%d")
        max_before = int(self.db.scalar("SELECT COALESCE(MAX(id), 0) FROM fine_receipts"))

        # 1) Bỏ các phiếu chưa thu không còn áp dụng (đã trả không phạt / đang mượn chưa quá hạn) và phiếu mồ côi.
        self.db.execute(
            "DELETE f FROM fine_receipts f JOIN borrows b ON f.borrow_id=b.id "
            "WHERE f.status='unpaid' AND ((b.status='borrowed' AND b.due_date >= %s) OR (b.status='returned' AND b.fine_amount <= 0))",
            (today_str,),
        )
        self.db.execute("DELETE FROM fine_receipts WHERE status='unpaid' AND borrow_id IS NULL")

        # 2) Chốt phiếu của phiếu mượn đã trả về đúng mức phạt thực tế.
        self.db.execute(
            "UPDATE fine_receipts f JOIN borrows b ON f.borrow_id=b.id "
            "SET f.fine_amount=b.fine_amount, f.overdue_days=GREATEST(0, DATEDIFF(b.return_date,b.due_date)), f.due_date=b.due_date "
            "WHERE f.status='unpaid' AND b.status='returned' AND b.fine_amount>0"
        )

        # 3) Tạo phiếu còn thiếu cho phiếu mượn đã trả có phạt.
        self.db.execute(
            "INSERT INTO fine_receipts (borrow_id, member_id, member_name, member_email, book_title, due_date, fine_amount, overdue_days, status, paid_at, paid_by, note) "
            "SELECT b.id, b.member_id, m.name, m.email, bk.title, b.due_date, b.fine_amount, GREATEST(0, DATEDIFF(b.return_date,b.due_date)), 'unpaid', NULL, NULL, NULL "
            "FROM borrows b JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id "
            "WHERE b.status='returned' AND b.fine_amount>0 "
            "AND NOT EXISTS (SELECT 1 FROM fine_receipts f WHERE f.borrow_id=b.id)"
        )

        # 4) Tạo phiếu còn thiếu cho phiếu mượn đang quá hạn (chưa trả).
        self.db.execute(
            "INSERT INTO fine_receipts (borrow_id, member_id, member_name, member_email, book_title, due_date, fine_amount, overdue_days, status, paid_at, paid_by, note) "
            "SELECT b.id, b.member_id, m.name, m.email, bk.title, b.due_date, DATEDIFF(%s,b.due_date)*%s, DATEDIFF(%s,b.due_date), 'unpaid', NULL, NULL, 'Tự động tạo do quá hạn' "
            "FROM borrows b JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id "
            "WHERE b.status='borrowed' AND b.due_date < %s "
            "AND NOT EXISTS (SELECT 1 FROM fine_receipts f WHERE f.borrow_id=b.id)",
            (today_str, fine_per_day, today_str, today_str),
        )

        # 5) Làm mới số ngày / số tiền / thông tin snapshot của phiếu đang quá hạn chưa thu.
        self.db.execute(
            "UPDATE fine_receipts f JOIN borrows b ON f.borrow_id=b.id JOIN members m ON b.member_id=m.id JOIN books bk ON b.book_id=bk.id "
            "SET f.fine_amount=DATEDIFF(%s,b.due_date)*%s, f.overdue_days=DATEDIFF(%s,b.due_date), f.due_date=b.due_date, "
            "f.member_name=m.name, f.member_email=m.email, f.book_title=bk.title "
            "WHERE f.status='unpaid' AND b.status='borrowed' AND b.due_date < %s",
            (today_str, fine_per_day, today_str, today_str),
        )

        created = int(self.db.scalar("SELECT COUNT(*) FROM fine_receipts WHERE id > %s", (max_before,)))
        return created

    def confirm_payment(self, fine_id: int, paid_by: str, note: str | None = None) -> dict | None:
        self.db.execute(
            "UPDATE fine_receipts SET status='paid', paid_at=NOW(), paid_by=%s, note=COALESCE(%s, note) WHERE id=%s AND status='unpaid'",
            (paid_by, note, fine_id),
        )
        return self.get(fine_id)

    def cancel(self, fine_id: int, note: str | None = None) -> dict | None:
        self.db.execute(
            "UPDATE fine_receipts SET status='cancelled', note=COALESCE(%s, note) WHERE id=%s AND status='unpaid'",
            (note, fine_id),
        )
        return self.get(fine_id)
