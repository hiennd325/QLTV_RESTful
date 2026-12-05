class MemberModel:
    def __init__(self, db):
        self.db = db

    def list(self, keyword: str | None = None) -> list[dict]:
        base = "SELECT m.*, COUNT(br.id) AS active_borrows FROM members m LEFT JOIN borrows br ON br.member_id = m.id AND br.status='borrowed'"
        if keyword:
            raw = keyword.strip()
            kw = f"%{raw}%"
            rows = self.db.query(f"{base} WHERE CAST(m.id AS CHAR)=%s OR m.name LIKE %s OR m.phone LIKE %s OR m.email LIKE %s GROUP BY m.id ORDER BY m.id DESC", (raw, kw, kw, kw))
        else:
            rows = self.db.query(f"{base} GROUP BY m.id ORDER BY m.id DESC")
        return [{**r, "active_borrows": int(r["active_borrows"])} for r in rows]

    def list_raw(self, limit: int | None = None) -> list[dict]:
        if limit:
            return self.db.query("SELECT * FROM members ORDER BY id DESC LIMIT %s", (limit,))
        return self.db.query("SELECT * FROM members ORDER BY id DESC")

    def get(self, member_id: int) -> dict | None:
        return self.db.one("SELECT * FROM members WHERE id=%s", (member_id,))

    def exists(self, member_id: int) -> bool:
        return bool(self.db.one("SELECT id FROM members WHERE id=%s", (member_id,)))

    def create(self, name: str, email: str, phone: str) -> int:
        return self.db.execute("INSERT INTO members (name, email, phone) VALUES (%s, %s, %s)", (name, email, phone))

    def delete(self, member_id: int):
        self.db.execute("DELETE FROM members WHERE id=%s", (member_id,))
