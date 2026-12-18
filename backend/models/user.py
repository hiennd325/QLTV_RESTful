_COLS = "id, username, full_name, role, is_locked"


def _fmt(u: dict) -> dict:
    return {**u, "is_locked": bool(u.get("is_locked", 0))}


class UserModel:
    def __init__(self, db):
        self.db = db

    def authenticate(self, username: str, password_hash: str) -> dict | None:
        row = self.db.one("SELECT * FROM users WHERE username=%s", (username,))
        if not row or row["password_hash"] != password_hash:
            return None
        return {k: row[k] for k in ("id", "username", "full_name", "role")} | {"is_locked": bool(row.get("is_locked", 0))}

    def list(self, keyword: str | None = None) -> list[dict]:
        if keyword:
            raw = keyword.strip()
            kw = f"%{raw}%"
            rows = self.db.query(f"SELECT {_COLS} FROM users WHERE CAST(id AS CHAR)=%s OR username LIKE %s OR full_name LIKE %s OR role LIKE %s ORDER BY id ASC", (raw, kw, kw, kw))
        else:
            rows = self.db.query(f"SELECT {_COLS} FROM users ORDER BY id ASC")
        return [_fmt(r) for r in rows]

    def get(self, user_id: int) -> dict | None:
        row = self.db.one(f"SELECT {_COLS} FROM users WHERE id=%s", (user_id,))
        return _fmt(row) if row else None

    def username_exists(self, username: str) -> bool:
        return bool(self.db.one("SELECT id FROM users WHERE username=%s", (username,)))

    def count_admins(self, active_only: bool = False) -> int:
        sql = "SELECT COUNT(*) FROM users WHERE role='admin' AND is_locked=0" if active_only else "SELECT COUNT(*) FROM users WHERE role='admin'"
        return int(self.db.scalar(sql))

    def create(self, username: str, password_hash: str, full_name: str, role: str, is_locked: bool = False) -> int:
        return self.db.execute("INSERT INTO users (username, password_hash, full_name, role, is_locked) VALUES (%s, %s, %s, %s, %s)", (username, password_hash, full_name, role, int(is_locked)))

    def update(self, user_id: int, full_name: str, role: str, password_hash: str | None = None, is_locked: bool | None = None):
        fields, params = ["full_name=%s", "role=%s"], [full_name, role]
        if password_hash:
            fields.append("password_hash=%s"); params.append(password_hash)
        if is_locked is not None:
            fields.append("is_locked=%s"); params.append(int(is_locked))
        self.db.execute(f"UPDATE users SET {', '.join(fields)} WHERE id=%s", (*params, user_id))

    def set_locked(self, user_id: int, is_locked: bool):
        self.db.execute("UPDATE users SET is_locked=%s WHERE id=%s", (int(is_locked), user_id))

    def verify_password(self, user_id: int, password_hash: str) -> bool:
        row = self.db.one("SELECT password_hash FROM users WHERE id=%s", (user_id,))
        return bool(row and row["password_hash"] == password_hash)

    def set_password(self, user_id: int, password_hash: str):
        self.db.execute("UPDATE users SET password_hash=%s WHERE id=%s", (password_hash, user_id))

    def delete(self, user_id: int):
        self.db.execute("DELETE FROM users WHERE id=%s", (user_id,))
