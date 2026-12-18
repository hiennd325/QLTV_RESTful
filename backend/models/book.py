class BookModel:
    def __init__(self, db):
        self.db = db

    def list(self, keyword: str | None = None, limit: int | None = None) -> list[dict]:
        if keyword:
            raw = keyword.strip()
            kw = f"%{raw}%"
            return self.db.query("SELECT * FROM books WHERE CAST(id AS CHAR)=%s OR title LIKE %s OR author LIKE %s OR category LIKE %s ORDER BY id DESC", (raw, kw, kw, kw))
        if limit:
            return self.db.query("SELECT * FROM books ORDER BY id DESC LIMIT %s", (limit,))
        return self.db.query("SELECT * FROM books ORDER BY id DESC")

    def get(self, book_id: int) -> dict | None:
        return self.db.one("SELECT * FROM books WHERE id=%s", (book_id,))

    def exists(self, book_id: int) -> bool:
        return bool(self.db.one("SELECT id FROM books WHERE id=%s", (book_id,)))

    def active_borrow_count(self, book_id: int) -> int:
        return int(self.db.scalar("SELECT COUNT(*) FROM borrows WHERE book_id=%s AND status='borrowed'", (book_id,)))

    def inventory_stats(self) -> dict:
        inv = self.db.one("SELECT COUNT(*) AS c, COALESCE(SUM(total), 0) AS tot, COALESCE(SUM(available), 0) AS av FROM books") or {"c": 0, "tot": 0, "av": 0}
        c, tot, av = int(inv["c"]), int(inv["tot"]), int(inv["av"])
        return {"books_count": c, "books_total": tot, "books_available": av, "books_borrowed": max(0, tot - av)}

    def create(self, title: str, author: str, category: str, total: int, cover_image: str | None = None) -> int:
        return self.db.execute("INSERT INTO books (title, author, category, total, available, cover_image) VALUES (%s, %s, %s, %s, %s, %s)", (title, author, category, total, total, cover_image))

    def update(self, book_id: int, old: dict, title: str, author: str, category: str, total: int, cover_image: str | None = None):
        new_avail = max(0, old["available"] + (total - old["total"]))
        new_cover = cover_image if cover_image is not None else old.get("cover_image")
        self.db.execute("UPDATE books SET title=%s, author=%s, category=%s, total=%s, available=%s, cover_image=%s WHERE id=%s", (title, author, category, total, new_avail, new_cover, book_id))

    def set_cover(self, book_id: int, url: str):
        self.db.execute("UPDATE books SET cover_image=%s WHERE id=%s", (url, book_id))

    def delete(self, book_id: int):
        self.db.execute("DELETE FROM books WHERE id=%s", (book_id,))
