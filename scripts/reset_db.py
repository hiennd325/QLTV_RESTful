import sys
from contextlib import closing
from config import load_config
from backend.database import Database, seed_default_users

def reset_database():
    cfg = load_config()
    db = Database(cfg)
    if db.connection_error:
        print(f"Lỗi kết nối MySQL: {db.connection_error}")
        sys.exit(1)
    print(f"Đang reset database: {cfg['db_name']}...")
    try:
        with closing(db.get_connection()) as conn, conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
            for tbl in ("fine_receipts", "borrows", "members", "books", "categories", "users"):
                cur.execute(f"TRUNCATE TABLE {tbl};")
            cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
            seed_default_users(cur)
        print("Reset thành công: Đã dọn sạch bảng và tạo tài khoản admin, staff mặc định.")
    except Exception as e:
        print(f"Lỗi khi reset: {e}")
        sys.exit(1)

if __name__ == "__main__":
    reset_database()
