import mysql.connector


class Database:
    def __init__(self, cfg):
        self.cfg = cfg
        self.connection_error = None
        self.init_db()

    def _connect(self, with_db=True):
        kw = dict(
            host=self.cfg["db_host"],
            port=int(self.cfg["db_port"]),
            user=self.cfg["db_user"],
            password=self.cfg["db_password"],
            autocommit=True,
        )
        if with_db:
            kw.update(database=self.cfg["db_name"], charset="utf8mb4")
        return mysql.connector.connect(**kw)

    def get_connection(self):
        return self._connect(with_db=True)

    def init_db(self):
        try:
            temp_conn = self._connect(with_db=False)
            try:
                with temp_conn.cursor() as cur:
                    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{self.cfg['db_name']}` DEFAULT CHARACTER SET utf8mb4;")
            finally:
                temp_conn.close()

            conn = self.get_connection()
            try:
                with conn.cursor() as cur:
                    tables = [
                        "CREATE TABLE IF NOT EXISTS categories (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL UNIQUE)",
                        "CREATE TABLE IF NOT EXISTS books (id INT AUTO_INCREMENT PRIMARY KEY, title VARCHAR(255) NOT NULL, author VARCHAR(255) NOT NULL, category VARCHAR(100) NOT NULL, total INT DEFAULT 1, available INT DEFAULT 1, cover_image VARCHAR(255) DEFAULT NULL)",
                        "CREATE TABLE IF NOT EXISTS members (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(255) NOT NULL, email VARCHAR(255) NOT NULL, phone VARCHAR(50) NOT NULL)",
                        "CREATE TABLE IF NOT EXISTS borrows (id INT AUTO_INCREMENT PRIMARY KEY, book_id INT NOT NULL, member_id INT NOT NULL, borrow_date DATE NOT NULL, due_date DATE NOT NULL, return_date DATE NULL, fine_amount INT DEFAULT 0, renew_count INT DEFAULT 0, status VARCHAR(20) DEFAULT 'borrowed', FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE, FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE)",
                        "CREATE TABLE IF NOT EXISTS users (id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(50) NOT NULL UNIQUE, password_hash VARCHAR(255) NOT NULL, full_name VARCHAR(100) NOT NULL, role VARCHAR(20) NOT NULL DEFAULT 'staff', is_locked TINYINT(1) DEFAULT 0)",
                    ]
                    for ddl in tables:
                        cur.execute(ddl)

                    for tbl, col, col_def in [
                        ("books", "cover_image", "VARCHAR(255) DEFAULT NULL"),
                        ("borrows", "renew_count", "INT DEFAULT 0"),
                        ("users", "is_locked", "TINYINT(1) DEFAULT 0"),
                    ]:
                        cur.execute(f"SHOW COLUMNS FROM {tbl} LIKE '{col}'")
                        if not cur.fetchone():
                            cur.execute(f"ALTER TABLE {tbl} ADD COLUMN {col} {col_def}")

                    cur.execute("INSERT IGNORE INTO categories (name) SELECT DISTINCT category FROM books WHERE category IS NOT NULL AND TRIM(category) != ''")
                    cur.execute("SELECT COUNT(*) as c FROM users")
                    if cur.fetchone()[0] == 0:
                        admin_pw = "240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9"  # admin123
                        staff_pw = "10176e7b7b24d317acfcf8d2064cfd2f24e154f7b5a96603077d5ef813d6a6b6"  # staff123
                        cur.execute(
                            "INSERT INTO users (username, password_hash, full_name, role) VALUES (%s, %s, %s, %s), (%s, %s, %s, %s)",
                            ("admin", admin_pw, "Quản Trị Viên", "admin", "staff", staff_pw, "Nhân Viên Thư Viện", "staff"),
                        )
            finally:
                conn.close()
            self.connection_error = None
        except Exception as e:
            self.connection_error = str(e)

    def _run(self, sql, params=(), fetch=False):
        if self.connection_error:
            raise RuntimeError(f"Chưa kết nối được MySQL: {self.connection_error}")
        conn = self.get_connection()
        try:
            with conn.cursor(dictionary=fetch) as cur:
                cur.execute(sql, params)
                return cur.fetchall() if fetch else cur.lastrowid
        finally:
            conn.close()

    def query(self, sql, params=()):
        return self._run(sql, params, fetch=True)

    def execute(self, sql, params=()):
        return self._run(sql, params, fetch=False)
