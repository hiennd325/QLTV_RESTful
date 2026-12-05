class MemberModel:
    def __init__(self, db):
        self.db = db

    def get_all(self, keyword=None):
        if keyword:
            raw = keyword.strip()
            kw = f"%{raw}%"
            return self.db.query(
                "SELECT * FROM members WHERE CAST(id AS CHAR) = %s OR name LIKE %s OR phone LIKE %s OR email LIKE %s ORDER BY id DESC",
                (raw, kw, kw, kw),
            )
        return self.db.query("SELECT * FROM members ORDER BY id DESC")

    def get_all_with_active_borrows(self, keyword=None):
        base = "SELECT m.*, COUNT(br.id) AS active_borrows FROM members m LEFT JOIN borrows br ON br.member_id = m.id AND br.status='borrowed'"
        if keyword:
            raw = keyword.strip()
            kw = f"%{raw}%"
            return self.db.query(
                f"{base} WHERE CAST(m.id AS CHAR) = %s OR m.name LIKE %s OR m.phone LIKE %s OR m.email LIKE %s GROUP BY m.id ORDER BY m.id DESC",
                (raw, kw, kw, kw),
            )
        return self.db.query(f"{base} GROUP BY m.id ORDER BY m.id DESC")

    def get_by_id(self, member_id):
        rows = self.db.query("SELECT * FROM members WHERE id=%s", (member_id,))
        return rows[0] if rows else None

    def add(self, name, email, phone):
        return self.db.execute("INSERT INTO members (name, email, phone) VALUES (%s, %s, %s)", (name, email, phone))

    def delete(self, member_id):
        return self.db.execute("DELETE FROM members WHERE id=%s", (member_id,))

    def count(self):
        res = self.db.query("SELECT COUNT(*) as c FROM members")
        return res[0]["c"] if res else 0
