class CategoryModel:
    def __init__(self, db):
        self.db = db

    def get_all(self, keyword=None):
        base = "SELECT c.id, c.name, COUNT(b.id) AS book_count FROM categories c LEFT JOIN books b ON b.category = c.name"
        if keyword:
            raw = keyword.strip()
            return self.db.query(
                f"{base} WHERE CAST(c.id AS CHAR) = %s OR c.name LIKE %s GROUP BY c.id, c.name ORDER BY c.name ASC",
                (raw, f"%{raw}%"),
            )
        return self.db.query(f"{base} GROUP BY c.id, c.name ORDER BY c.name ASC")

    def get_names(self):
        return [r["name"] for r in self.db.query("SELECT name FROM categories ORDER BY name ASC")]

    def get_by_id(self, cat_id):
        rows = self.db.query("SELECT * FROM categories WHERE id=%s", (cat_id,))
        return rows[0] if rows else None

    def get_by_name(self, name):
        rows = self.db.query("SELECT * FROM categories WHERE LOWER(name)=LOWER(%s)", (name.strip(),))
        return rows[0] if rows else None

    def add(self, name):
        return self.db.execute("INSERT INTO categories (name) VALUES (%s)", (name.strip(),))

    def update(self, cat_id, new_name):
        old = self.get_by_id(cat_id)
        if not old:
            raise ValueError(f"Không tìm thấy thể loại với ID: {cat_id}")
        clean_new = new_name.strip()
        self.db.execute("UPDATE categories SET name=%s WHERE id=%s", (clean_new, cat_id))
        self.db.execute("UPDATE books SET category=%s WHERE category=%s", (clean_new, old["name"]))
        return True

    def delete(self, cat_id):
        cat = self.get_by_id(cat_id)
        if not cat:
            raise ValueError(f"Không tìm thấy thể loại với ID: {cat_id}")
        check = self.db.query("SELECT COUNT(*) AS cnt FROM books WHERE category=%s", (cat["name"],))
        if check and check[0]["cnt"] > 0:
            raise ValueError(f"Không thể xóa thể loại '{cat['name']}' vì đang có {check[0]['cnt']} cuốn sách thuộc thể loại này.")
        return self.db.execute("DELETE FROM categories WHERE id=%s", (cat_id,))
