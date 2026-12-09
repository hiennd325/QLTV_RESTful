import sys
from contextlib import closing
from datetime import date, timedelta
from config import load_config
from backend.database import Database
from backend.models.fine import FineModel

BOOKS = [
    ("Lập Trình Python Cơ Bản & Nâng Cao", "Nguyễn Văn Hoài", "Công Nghệ Thông Tin", 5),
    ("Clean Code — Nghệ Thuật Viết Mã Sạch", "Robert C. Martin", "Công Nghệ Thông Tin", 4),
    ("Thiết Kế Hệ Thống Phân Tán Quy Mô Lớn", "Alex Xu", "Công Nghệ Thông Tin", 3),
    ("Cấu Trúc Dữ Liệu & Giải Thuật Thực Chiến", "Trần Đình Quế", "Công Nghệ Thông Tin", 6),
    ("Nhập Môn Trí Tuệ Nhân Tạo & Deep Learning", "Andrew Ng", "Công Nghệ Thông Tin", 4),
    ("Đắc Nhân Tâm", "Dale Carnegie", "Kỹ Năng & Kinh Tế", 8),
    ("Cha Giàu Cha Nghèo", "Robert T. Kiyosaki", "Kỹ Năng & Kinh Tế", 6),
    ("Kinh Tế Học Hài Hước", "Steven D. Levitt", "Kỹ Năng & Kinh Tế", 5),
    ("Tư Duy Nhanh Và Chậm", "Daniel Kahneman", "Kỹ Năng & Kinh Tế", 4),
    ("Khởi Nghiệp Tinh Gọn (The Lean Startup)", "Eric Ries", "Kỹ Năng & Kinh Tế", 5),
    ("Số Đỏ", "Vũ Trọng Phụng", "Văn Học", 6),
    ("Dế Mèn Phiêu Lưu Ký", "Tô Hoài", "Văn Học", 7),
    ("Tuổi Thơ Dữ Dội", "Phùng Quán", "Văn Học", 5),
    ("Rừng Na Uy", "Haruki Murakami", "Văn Học", 4),
    ("Nhà Giả Kim", "Paulo Coelho", "Văn Học", 10),
    ("Sapiens — Lược Sử Loài Người", "Yuval Noah Harari", "Khoa Học & Lịch Sử", 6),
    ("Vũ Trụ Trong Vỏ Hạt Dẻ", "Stephen Hawking", "Khoa Học & Lịch Sử", 4),
    ("Vũ Trụ — Cosmos", "Carl Sagan", "Khoa Học & Lịch Sử", 5),
]

MEMBERS = [
    ("Nguyễn Hoàng Long", "long.nh@example.com", "0901234567"),
    ("Trần Thị Mai Anh", "maianh.tran@example.com", "0912345678"),
    ("Lê Quang Huy", "huy.le@example.com", "0923456789"),
    ("Phạm Minh Tuấn", "tuan.pham@example.com", "0934567890"),
    ("Đỗ Phương Thảo", "thao.dophuong@example.com", "0945678901"),
    ("Vũ Đức Thịnh", "thinh.vu@example.com", "0956789012"),
    ("Bùi Thu Hà", "ha.bui@example.com", "0967890123"),
    ("Hoàng Gia Bảo", "bao.hoang@example.com", "0978901234"),
    ("Đặng Thanh Hằng", "hang.dang@example.com", "0989012345"),
    ("Ngô Quốc Hùng", "hung.ngo@example.com", "0990123456"),
    ("Nguyễn Thu Trang", "trang.nt@example.com", "0909876543"),
    ("Đinh Trọng Nghĩa", "nghia.dt@example.com", "0918765432"),
]

def seed():
    cfg = load_config()
    db = Database(cfg)
    if db.connection_error:
        print(f"Lỗi kết nối MySQL: {db.connection_error}"); sys.exit(1)
    try:
        with closing(db.get_connection()) as conn, conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
            for tbl in ("fine_receipts", "borrows", "members", "books", "categories"):
                cur.execute(f"TRUNCATE TABLE {tbl};")
            cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
            cur.executemany("INSERT INTO categories (name) VALUES (%s)", [(c,) for c in sorted({b[2] for b in BOOKS})])
            cur.executemany("INSERT INTO books (title, author, category, total, available) VALUES (%s, %s, %s, %s, %s)", [(t, a, c, n, n) for t, a, c, n in BOOKS])
            cur.executemany("INSERT INTO members (name, email, phone) VALUES (%s, %s, %s)", MEMBERS)
            today, rate = date.today(), cfg.get("fine_per_day", 5000)
            d = lambda n: today + timedelta(days=n)
            # IDs are 1..len(BOOKS) and 1..len(MEMBERS) after TRUNCATE
            borrows = [
                (1, 1, d(-40), d(-26), d(-30), 0, "returned"), (2, 2, d(-35), d(-21), d(-22), 0, "returned"),
                (5, 3, d(-30), d(-16), d(-18), 0, "returned"), (6, 4, d(-28), d(-14), d(-14), 0, "returned"),
                (10, 5, d(-25), d(-11), d(-12), 0, "returned"), (15, 6, d(-20), d(-6), d(-8), 0, "returned"),
                (3, 7, d(-30), d(-16), d(-12), 4 * rate, "returned"), (8, 8, d(-24), d(-10), d(-5), 5 * rate, "returned"),
                (11, 9, d(-18), d(-4), d(-1), 3 * rate, "returned"),
                (1, 10, d(-4), d(10), None, 0, "borrowed"), (4, 11, d(-2), d(12), None, 0, "borrowed"),
                (7, 12, d(-5), d(9), None, 0, "borrowed"), (12, 1, d(-1), d(13), None, 0, "borrowed"),
                (15, 2, d(-3), d(11), None, 0, "borrowed"),
                (2, 3, d(-24), d(-10), None, 0, "borrowed"), (6, 4, d(-20), d(-6), None, 0, "borrowed"),
                (9, 5, d(-18), d(-4), None, 0, "borrowed"), (13, 6, d(-16), d(-2), None, 0, "borrowed"),
            ]
            cur.executemany("INSERT INTO borrows (book_id, member_id, borrow_date, due_date, return_date, fine_amount, status) VALUES (%s, %s, %s, %s, %s, %s, %s)", borrows)
            cur.execute("UPDATE books bk SET available = total - (SELECT COUNT(*) FROM borrows b WHERE b.book_id = bk.id AND b.status = 'borrowed')")
        FineModel(db).backfill(date.today(), cfg.get("fine_per_day", 5000))
        print(f"Chèn dữ liệu thành công: {len(BOOKS)} sách, {len(MEMBERS)} độc giả, {len(borrows)} phiếu mượn.")
    except Exception as e:
        print(f"Lỗi khi chèn dữ liệu: {e}"); sys.exit(1)

if __name__ == "__main__":
    seed()
