class CategoryModel:
    def __init__(self, db):
        self.db = db

    def list(self, keyword: str | None = None) -> list[dict]:
        base = "SELECT c.id, c.name, COUNT(b.id) AS book_count FROM categories c LEFT JOIN books b ON b.category = c.name"
        if keyword:
            raw = keyword.strip()
            rows = self.db.query(f"{base} WHERE CAST(c.id AS CHAR)=%s OR c.name LIKE %s GROUP BY c.id, c.name ORDER BY c.name ASC", (raw, f"%{raw}%"))
        else:
            rows = self.db.query(f"{base} GROUP BY c.id, c.name ORDER BY c.name ASC")
        return [{**r, "book_count": int(r["book_count"])} for r in rows]

    def names(self) -> list[str]:
        return [r["name"] for r in self.db.query("SELECT name FROM categories ORDER BY name ASC")]

    def get(self, cat_id: int) -> dict | None:
        return self.db.one("SELECT * FROM categories WHERE id=%s", (cat_id,))

    def find_by_name(self, name: str) -> dict | None:
        return self.db.one("SELECT id FROM categories WHERE LOWER(name)=LOWER(%s)", (name,))

    def book_count(self, name: str) -> int:
        return int(self.db.scalar("SELECT COUNT(*) FROM books WHERE category=%s", (name,)))

    def create(self, name: str) -> int:
        return self.db.execute("INSERT INTO categories (name) VALUES (%s)", (name,))

    def rename(self, cat_id: int, old_name: str, new_name: str):
        self.db.execute("UPDATE categories SET name=%s WHERE id=%s", (new_name, cat_id))
        self.db.execute("UPDATE books SET category=%s WHERE category=%s", (new_name, old_name))

    def delete(self, cat_id: int):
        self.db.execute("DELETE FROM categories WHERE id=%s", (cat_id,))
