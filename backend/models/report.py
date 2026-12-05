class ReportModel:
    def __init__(self, db):
        self.db = db

    def get_kpis(self):
        return {
            "books_count": self.db.query("SELECT COUNT(*) as c FROM books")[0]["c"],
            "members_count": self.db.query("SELECT COUNT(*) as c FROM members")[0]["c"],
            "borrows_count": self.db.query("SELECT COUNT(*) as c FROM borrows")[0]["c"],
            "fines_total": int(self.db.query("SELECT SUM(fine_amount) as s FROM borrows")[0]["s"] or 0),
        }

    def get_top_books(self, limit=10):
        return self.db.query(
            "SELECT bk.title, COUNT(b.id) as cnt FROM borrows b JOIN books bk ON b.book_id = bk.id GROUP BY bk.id, bk.title ORDER BY cnt DESC LIMIT %s",
            (limit,),
        )

    def get_top_categories(self, limit=10):
        return self.db.query(
            "SELECT bk.category, COUNT(b.id) as cnt FROM borrows b JOIN books bk ON b.book_id = bk.id GROUP BY bk.category ORDER BY cnt DESC LIMIT %s",
            (limit,),
        )
