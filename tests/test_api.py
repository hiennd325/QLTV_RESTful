"""
Kiểm thử toàn diện RESTful API cho LibMaster (new_python)
"""
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from fastapi.testclient import TestClient
from backend.core import get_config, get_db
from backend.main import app


class TestLibraryAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

        # Đăng nhập lấy admin token
        res = cls.client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
        if res.status_code != 200:
            raise RuntimeError(f"Admin login failed: {res.text}")
        cls.admin_token = res.json()["access_token"]
        cls.admin_headers = {"Authorization": f"Bearer {cls.admin_token}"}

        cls._temp_staff_id = None

        # Đăng nhập lấy staff token; nếu tài khoản staff mặc định không khả dụng thì tạo user test tạm thời
        res_s = cls.client.post("/api/auth/login", json={"username": "staff", "password": "staff123"})
        if res_s.status_code != 200:
            staff_username = "test_staff_api"
            staff_password = "staff123"
            r_create = cls.client.post(
                "/api/users",
                json={
                    "username": staff_username,
                    "password": staff_password,
                    "full_name": "Test Staff API",
                    "role": "staff",
                },
                headers=cls.admin_headers,
            )
            if r_create.status_code != 201:
                raise RuntimeError(f"Create temp staff failed: {r_create.text}")
            cls._temp_staff_id = r_create.json()["data"]["user_id"]
            res_s = cls.client.post("/api/auth/login", json={"username": staff_username, "password": staff_password})
            if res_s.status_code != 200:
                raise RuntimeError(f"Staff login failed: {res_s.text}")
        cls.staff_token = res_s.json()["access_token"]
        cls.staff_headers = {"Authorization": f"Bearer {cls.staff_token}"}

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "_temp_staff_id", None) is not None:
            cls.client.delete(f"/api/users/{cls._temp_staff_id}", headers=cls.admin_headers)

    def test_01_root_and_health(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "running")

        r_health = self.client.get("/health")
        self.assertEqual(r_health.status_code, 200)
        self.assertEqual(r_health.json()["status"], "healthy")

    def test_02_auth_flow(self):
        # 1. Login sai mật khẩu -> 401
        res = self.client.post("/api/auth/login", json={"username": "admin", "password": "wrongpassword"})
        self.assertEqual(res.status_code, 401)

        # 2. Get me có token -> 200
        res_me = self.client.get("/api/auth/me", headers=self.admin_headers)
        self.assertEqual(res_me.status_code, 200)
        self.assertEqual(res_me.json()["username"], "admin")
        self.assertEqual(res_me.json()["role"], "admin")

        # 3. Get me không token -> 401
        res_no_tok = self.client.get("/api/auth/me")
        self.assertEqual(res_no_tok.status_code, 401)

    def test_03_category_endpoints(self):
        test_cat = "Thể Loại API Test"
        # 1. Thêm thể loại mới
        r_add = self.client.post("/api/categories", json={"name": test_cat}, headers=self.staff_headers)
        self.assertEqual(r_add.status_code, 201)
        cat_id = r_add.json()["data"]["category_id"]

        # 2. Thêm trùng tên -> 409
        r_dup = self.client.post("/api/categories", json={"name": test_cat}, headers=self.staff_headers)
        self.assertEqual(r_dup.status_code, 409)

        # 3. Lấy danh sách tên
        r_names = self.client.get("/api/categories/names", headers=self.staff_headers)
        self.assertEqual(r_names.status_code, 200)
        self.assertIn(test_cat, r_names.json())

        # 4. Lấy chi tiết theo ID
        r_get = self.client.get(f"/api/categories/{cat_id}", headers=self.staff_headers)
        self.assertEqual(r_get.status_code, 200)
        self.assertEqual(r_get.json()["name"], test_cat)

        # 5. Cập nhật thể loại
        renamed_cat = "Thể Loại API Test Đã Sửa"
        r_up = self.client.put(f"/api/categories/{cat_id}", json={"name": renamed_cat}, headers=self.staff_headers)
        self.assertEqual(r_up.status_code, 200)

        # 6. Xóa thể loại
        r_del = self.client.delete(f"/api/categories/{cat_id}", headers=self.staff_headers)
        self.assertEqual(r_del.status_code, 200)

    def test_04_book_endpoints(self):
        # 1. Thêm sách
        payload = {
            "title": "Sách Lập Trình RESTful",
            "author": "Chuyên Gia API",
            "category": "Công Nghệ",
            "total": 6
        }
        r_add = self.client.post("/api/books", json=payload, headers=self.staff_headers)
        self.assertEqual(r_add.status_code, 201)
        book_id = r_add.json()["data"]["book_id"]

        # 2. Tìm kiếm sách
        r_search = self.client.get("/api/books?keyword=RESTful", headers=self.staff_headers)
        self.assertEqual(r_search.status_code, 200)
        books = r_search.json()
        self.assertGreater(len(books), 0)
        self.assertEqual(books[0]["id"], book_id)

        # 3. Cập nhật sách
        update_payload = {
            "title": "Sách Lập Trình RESTful Nâng Cao",
            "author": "Chuyên Gia API",
            "category": "Công Nghệ",
            "total": 10
        }
        r_up = self.client.put(f"/api/books/{book_id}", json=update_payload, headers=self.staff_headers)
        self.assertEqual(r_up.status_code, 200)

        # 3b. Kiểm tra upload ảnh bìa độc lập
        fake_img = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4"
        r_upload = self.client.post(
            "/api/books/upload-cover",
            files={"file": ("cover.png", fake_img, "image/png")},
            headers=self.staff_headers
        )
        self.assertEqual(r_upload.status_code, 200)
        cover_path = r_upload.json()["data"]["cover_image"]
        self.assertTrue(cover_path.startswith("/uploads/covers/"))

        # Kiểm tra file tĩnh có tải được không
        r_static = self.client.get(cover_path)
        self.assertEqual(r_static.status_code, 200)

        # Kiểm tra upload ảnh bìa trực tiếp cho sách
        r_book_cover = self.client.post(
            f"/api/books/{book_id}/cover",
            files={"file": ("book_cover.jpg", fake_img, "image/jpeg")},
            headers=self.staff_headers
        )
        self.assertEqual(r_book_cover.status_code, 200)
        book_cover_path = r_book_cover.json()["data"]["cover_image"]

        # Kiểm tra chi tiết sách đã có cover_image
        r_detail = self.client.get(f"/api/books/{book_id}", headers=self.staff_headers)
        self.assertEqual(r_detail.status_code, 200)
        self.assertEqual(r_detail.json()["cover_image"], book_cover_path)

        # Kiểm tra định dạng không hợp lệ -> 400
        r_bad_ext = self.client.post(
            "/api/books/upload-cover",
            files={"file": ("bad.exe", b"binary", "application/octet-stream")},
            headers=self.staff_headers
        )
        self.assertEqual(r_bad_ext.status_code, 400)

        # 4. Kiểm tra thống kê tồn kho
        r_stats = self.client.get("/api/books/stats/inventory", headers=self.staff_headers)
        self.assertEqual(r_stats.status_code, 200)
        self.assertIn("books_total", r_stats.json())
        self.assertIn("books_available", r_stats.json())

        # 5. Xóa sách
        r_del = self.client.delete(f"/api/books/{book_id}", headers=self.staff_headers)
        self.assertEqual(r_del.status_code, 200)

        # Kiểm tra sau xóa -> 404
        r_get = self.client.get(f"/api/books/{book_id}", headers=self.staff_headers)
        self.assertEqual(r_get.status_code, 404)

    def test_05_member_endpoints(self):
        # 1. Thêm độc giả
        mem_payload = {
            "name": "Độc Giả RESTful",
            "email": "restful_member@example.com",
            "phone": "0987654321"
        }
        r_add = self.client.post("/api/members", json=mem_payload, headers=self.staff_headers)
        self.assertEqual(r_add.status_code, 201)
        member_id = r_add.json()["data"]["member_id"]

        # 2. Lấy danh sách độc giả
        r_list = self.client.get("/api/members?keyword=restful_member@example.com", headers=self.staff_headers)
        self.assertEqual(r_list.status_code, 200)
        mems = r_list.json()
        self.assertGreater(len(mems), 0)
        self.assertEqual(mems[0]["id"], member_id)

        # 3. Lấy chi tiết
        r_get = self.client.get(f"/api/members/{member_id}", headers=self.staff_headers)
        self.assertEqual(r_get.status_code, 200)
        self.assertEqual(r_get.json()["name"], "Độc Giả RESTful")

        # 3b. Cập nhật thông tin độc giả
        r_upd = self.client.put(
            f"/api/members/{member_id}",
            json={"name": "Độc Giả Đã Sửa", "email": "updated_member@example.com", "phone": "0911222333"},
            headers=self.staff_headers,
        )
        self.assertEqual(r_upd.status_code, 200)
        r_get2 = self.client.get(f"/api/members/{member_id}", headers=self.staff_headers)
        self.assertEqual(r_get2.json()["name"], "Độc Giả Đã Sửa")
        self.assertEqual(r_get2.json()["email"], "updated_member@example.com")

        # 4. Xóa độc giả
        r_del = self.client.delete(f"/api/members/{member_id}", headers=self.staff_headers)
        self.assertEqual(r_del.status_code, 200)

    def test_06_borrow_and_return_flow(self):
        # Tạo sách và độc giả
        r_b = self.client.post("/api/books", json={
            "title": "Sách Mượn Trả API",
            "author": "Tác giả",
            "category": "Khoa Học",
            "total": 3
        }, headers=self.staff_headers)
        book_id = r_b.json()["data"]["book_id"]

        r_m = self.client.post("/api/members", json={
            "name": "Bạn Mượn API",
            "email": "borrower_api@example.com",
            "phone": "0912345678"
        }, headers=self.staff_headers)
        member_id = r_m.json()["data"]["member_id"]

        # 1. Mượn sách với độc giả không tồn tại -> 404
        r_bad_mem = self.client.post("/api/borrows", json={"member_id": 99999999, "book_id": book_id, "days": 7}, headers=self.staff_headers)
        self.assertEqual(r_bad_mem.status_code, 404)

        # 1b. Mượn sách hợp lệ (2 cuốn để test guard total < borrowed)
        r_borrow = self.client.post("/api/borrows", json={
            "member_id": member_id,
            "book_id": book_id,
            "days": 14
        }, headers=self.staff_headers)
        self.assertEqual(r_borrow.status_code, 201)
        borrow_id = r_borrow.json()["data"]["borrow_id"]

        r_borrow2 = self.client.post("/api/borrows", json={"member_id": member_id, "book_id": book_id, "days": 7}, headers=self.staff_headers)
        self.assertEqual(r_borrow2.status_code, 201)
        borrow2_id = r_borrow2.json()["data"]["borrow_id"]

        # 2. Kiểm tra tồn kho giảm, active_borrows thực tế, và các guard xóa/sửa total
        b_info = self.client.get(f"/api/books/{book_id}", headers=self.staff_headers).json()
        self.assertEqual(b_info["available"], 1)
        m_info = self.client.get(f"/api/members/{member_id}", headers=self.staff_headers).json()
        self.assertEqual(m_info["active_borrows"], 2)
        self.assertEqual(self.client.put(f"/api/books/{book_id}", json={"title": "Sách Mượn Trả API", "author": "Tác giả", "category": "Khoa Học", "total": 1}, headers=self.staff_headers).status_code, 400)
        self.assertEqual(self.client.delete(f"/api/books/{book_id}", headers=self.staff_headers).status_code, 400)
        self.assertEqual(self.client.delete(f"/api/members/{member_id}", headers=self.staff_headers).status_code, 400)

        # 3. Lấy danh sách mượn
        r_borrows = self.client.get(f"/api/borrows?keyword={borrow_id}", headers=self.staff_headers)
        self.assertEqual(r_borrows.status_code, 200)
        items = r_borrows.json()
        self.assertTrue(any(i["id"] == borrow_id for i in items))

        # 4. Trả cả 2 sách
        r_ret = self.client.post(f"/api/borrows/{borrow_id}/return", headers=self.staff_headers)
        self.assertEqual(r_ret.status_code, 200)
        self.assertEqual(r_ret.json()["borrow_id"], borrow_id)
        self.assertEqual(self.client.post(f"/api/borrows/{borrow2_id}/return", headers=self.staff_headers).status_code, 200)

        # 5. Kiểm tra sách tồn kho đã hồi phục
        b_info_restored = self.client.get(f"/api/books/{book_id}", headers=self.staff_headers).json()
        self.assertEqual(b_info_restored["available"], 3)

        # Dọn dẹp
        self.client.delete(f"/api/books/{book_id}", headers=self.staff_headers)
        self.client.delete(f"/api/members/{member_id}", headers=self.staff_headers)

    def test_07_overdue_and_emails(self):
        # 1. Lấy danh sách quá hạn
        r_over = self.client.get("/api/overdue", headers=self.staff_headers)
        self.assertEqual(r_over.status_code, 200)
        data = r_over.json()
        self.assertIn("items", data)
        self.assertIn("total_fine", data)

        # 2. Lên lịch gửi email nhắc nhở đơn lẻ
        r_mail = self.client.post("/api/overdue/send-reminder", json={
            "recipient": "test_reader@example.com",
            "name": "Độc Giả Thử Nghiệm",
            "book_title": "Sách Mượn Quá Hạn",
            "due_date": "2026-10-01",
            "fine": 15000
        }, headers=self.staff_headers)
        self.assertEqual(r_mail.status_code, 200)
        self.assertTrue(r_mail.json()["success"])

        # 3. Lên lịch gửi email hàng loạt
        r_bulk = self.client.post("/api/overdue/send-bulk", headers=self.staff_headers)
        self.assertEqual(r_bulk.status_code, 200)
        self.assertTrue(r_bulk.json()["success"])

    def test_08_dashboard_and_reports(self):
        # 1. Dashboard
        r_dash = self.client.get("/api/dashboard", headers=self.staff_headers)
        self.assertEqual(r_dash.status_code, 200)
        d = r_dash.json()
        self.assertIn("books_total", d)
        self.assertIn("books_available", d)
        self.assertIn("active_members_count", d)
        self.assertIn("recent_borrows", d)

        # 2. Reports + Export Excel (all incl. fines) & PDF (fines)
        r_rep = self.client.get("/api/reports?limit=5", headers=self.staff_headers)
        self.assertEqual(r_rep.status_code, 200)
        rep = r_rep.json()
        self.assertIn("kpis", rep)
        self.assertIn("top_books", rep)
        self.assertIn("top_categories", rep)
        self.assertEqual(self.client.get("/api/reports/export/excel?report_type=all", headers=self.staff_headers).status_code, 200)
        self.assertEqual(self.client.get("/api/reports/export/pdf?report_type=fines", headers=self.staff_headers).status_code, 200)

    def test_09_users_and_rbac(self):
        # 1. Staff không được phép truy cập /api/users -> 403 Forbidden
        r_forbidden = self.client.get("/api/users", headers=self.staff_headers)
        self.assertEqual(r_forbidden.status_code, 403)

        # 2. Admin truy cập /api/users -> 200
        r_users = self.client.get("/api/users", headers=self.admin_headers)
        self.assertEqual(r_users.status_code, 200)

        # 3. Admin tạo user mới
        u_payload = {
            "username": "api_new_staff",
            "password": "staff_pass_123",
            "full_name": "Nhân Viên Mới API",
            "role": "staff"
        }
        r_create = self.client.post("/api/users", json=u_payload, headers=self.admin_headers)
        self.assertEqual(r_create.status_code, 201)
        new_uid = r_create.json()["data"]["user_id"]

        # 4. User mới đăng nhập thành công & tự đổi mật khẩu
        r_login_new = self.client.post("/api/auth/login", json={"username": "api_new_staff", "password": "staff_pass_123"})
        self.assertEqual(r_login_new.status_code, 200)
        new_headers = {"Authorization": f"Bearer {r_login_new.json()['access_token']}"}
        self.assertEqual(self.client.post("/api/auth/change-password", json={"old_password": "wrong", "new_password": "changed_123"}, headers=new_headers).status_code, 400)
        self.assertEqual(self.client.post("/api/auth/change-password", json={"old_password": "staff_pass_123", "new_password": "changed_123"}, headers=new_headers).status_code, 200)
        self.assertEqual(self.client.post("/api/auth/login", json={"username": "api_new_staff", "password": "changed_123"}).status_code, 200)

        # 5. Cập nhật user
        r_up = self.client.put(f"/api/users/{new_uid}", json={
            "full_name": "Nhân Viên Đã Đổi Tên",
            "role": "staff",
            "password": "new_staff_pass"
        }, headers=self.admin_headers)
        self.assertEqual(r_up.status_code, 200)

        # 5.1. Admin tự khóa chính mình -> 400
        admin_info = self.client.get("/api/auth/me", headers=self.admin_headers).json()
        r_lock_self = self.client.put(f"/api/users/{admin_info['id']}/lock", json={"is_locked": True}, headers=self.admin_headers)
        self.assertEqual(r_lock_self.status_code, 400)

        # 5.2. Khóa tài khoản user mới -> 200
        r_lock = self.client.put(f"/api/users/{new_uid}/lock", json={"is_locked": True}, headers=self.admin_headers)
        self.assertEqual(r_lock.status_code, 200)

        # 5.3. Tài khoản bị khóa đăng nhập -> 403
        r_login_locked = self.client.post("/api/auth/login", json={"username": "api_new_staff", "password": "new_staff_pass"})
        self.assertEqual(r_login_locked.status_code, 403)

        # 5.4. Mở khóa tài khoản -> 200
        r_unlock = self.client.put(f"/api/users/{new_uid}/lock", json={"is_locked": False}, headers=self.admin_headers)
        self.assertEqual(r_unlock.status_code, 200)

        # 5.5. Đăng nhập lại sau khi mở khóa -> 200
        r_login_unlocked = self.client.post("/api/auth/login", json={"username": "api_new_staff", "password": "new_staff_pass"})
        self.assertEqual(r_login_unlocked.status_code, 200)

        # 6. Admin tự xóa chính mình -> 400
        r_del_self = self.client.delete(f"/api/users/{admin_info['id']}", headers=self.admin_headers)
        self.assertEqual(r_del_self.status_code, 400)

        # 7. Xóa user mới tạo -> 200
        r_del = self.client.delete(f"/api/users/{new_uid}", headers=self.admin_headers)
        self.assertEqual(r_del.status_code, 200)

    def test_10_fines_flow(self):
        uid = int(time.time() * 1000)
        db = get_db()
        book_id = member_id = borrow_id = None
        borrow2_id = borrow_ontime_id = None
        fine_id = fine2_id = None
        created_ids = []
        try:
            # 1) Create book + member with unique names
            r_b = self.client.post("/api/books", json={
                "title": f"Sách Phạt API {uid}",
                "author": "Tác Giả Phạt",
                "category": "Công Nghệ",
                "total": 3,
            }, headers=self.staff_headers)
            self.assertEqual(r_b.status_code, 201)
            book_id = r_b.json()["data"]["book_id"]

            r_m = self.client.post("/api/members", json={
                "name": f"Độc Giả Phạt {uid}",
                "email": f"fine_{uid}@example.com",
                "phone": "0900009999",
            }, headers=self.staff_headers)
            self.assertEqual(r_m.status_code, 201)
            member_id = r_m.json()["data"]["member_id"]

            # 2) Borrow (will become overdue)
            r_borrow = self.client.post("/api/borrows", json={
                "book_id": book_id,
                "member_id": member_id,
                "days": 14,
            }, headers=self.staff_headers)
            self.assertEqual(r_borrow.status_code, 201)
            borrow_id = r_borrow.json()["data"]["borrow_id"]

            # 2b) A fresh on-time borrow must NOT get an auto-created receipt
            r_ontime = self.client.post("/api/borrows", json={
                "book_id": book_id,
                "member_id": member_id,
                "days": 14,
            }, headers=self.staff_headers)
            self.assertEqual(r_ontime.status_code, 201)
            borrow_ontime_id = r_ontime.json()["data"]["borrow_id"]
            r_ontime_fines = self.client.get(f"/api/fines?keyword={borrow_ontime_id}", headers=self.staff_headers)
            self.assertEqual(r_ontime_fines.status_code, 200)
            self.assertFalse(any(f.get("borrow_id") == borrow_ontime_id for f in r_ontime_fines.json()),
                             "Phiếu mượn chưa quá hạn không được tự tạo phiếu phạt")

            # 3) Force overdue directly in DB
            overdue_due = (date.today() - timedelta(days=3)).strftime("%Y-%m-%d")
            db.execute("UPDATE borrows SET due_date=%s WHERE id=%s", (overdue_due, borrow_id))

            # 4) Auto-sync: before returning, an unpaid receipt must already exist
            r_list = self.client.get("/api/fines?status=unpaid", headers=self.staff_headers)
            self.assertEqual(r_list.status_code, 200)
            fines = r_list.json()
            self.assertIsInstance(fines, list)
            receipt = next((f for f in fines if f.get("borrow_id") == borrow_id), None)
            self.assertIsNotNone(receipt, f"Không tìm thấy phiếu phạt tự tạo cho borrow_id={borrow_id}")
            fine_id = receipt["id"]
            created_ids.append(fine_id)
            self.assertEqual(receipt["status"], "unpaid")
            self.assertGreaterEqual(int(receipt.get("overdue_days") or 0), 3)
            self.assertGreater(int(receipt.get("fine_amount") or 0), 0)
            self.assertTrue(receipt.get("member_email"))

            # 4b) Không được xác nhận nộp phạt hoặc hủy phiếu phạt khi sách chưa trả -> 400
            r_pay_early = self.client.post(f"/api/fines/{fine_id}/pay", json={}, headers=self.staff_headers)
            self.assertEqual(r_pay_early.status_code, 400)
            r_cancel_early = self.client.post(f"/api/fines/{fine_id}/cancel", json={}, headers=self.staff_headers)
            self.assertEqual(r_cancel_early.status_code, 400)

            # 5) Return; fine must be > 0 and the SAME receipt is finalized (not duplicated)
            r_ret = self.client.post(f"/api/borrows/{borrow_id}/return", headers=self.staff_headers)
            self.assertEqual(r_ret.status_code, 200)
            ret = r_ret.json()
            self.assertEqual(ret["borrow_id"], borrow_id)
            self.assertGreater(ret["fine_amount"], 0)
            self.assertGreaterEqual(ret["overdue_days"], 1)
            expected_fine = ret["fine_amount"]
            expected_days = ret["overdue_days"]

            r_list2 = self.client.get(f"/api/fines?keyword={borrow_id}", headers=self.staff_headers)
            self.assertEqual(r_list2.status_code, 200)
            same_receipts = [f for f in r_list2.json() if f.get("borrow_id") == borrow_id]
            self.assertEqual(len(same_receipts), 1, "Không được tạo trùng phiếu phạt khi trả sách")
            finalized = same_receipts[0]
            self.assertEqual(finalized["id"], fine_id)
            self.assertEqual(finalized["status"], "unpaid")
            self.assertEqual(int(finalized.get("overdue_days") or 0), int(expected_days))
            self.assertEqual(int(finalized.get("fine_amount") or 0), int(expected_fine))
            self.assertTrue(finalized.get("member_email"))

            # 5b) Không được xóa độc giả khi còn phiếu phạt chưa thu -> 400
            self.assertEqual(self.client.delete(f"/api/members/{member_id}", headers=self.staff_headers).status_code, 400)

            # 6) Summary
            r_sum = self.client.get("/api/fines/summary", headers=self.staff_headers)
            self.assertEqual(r_sum.status_code, 200)
            summary = r_sum.json()
            for key in ("unpaid_count", "unpaid_amount", "paid_count", "paid_amount", "cancelled_count"):
                self.assertIn(key, summary)
            self.assertGreaterEqual(summary["unpaid_count"], 1)
            self.assertGreaterEqual(summary["unpaid_amount"], expected_fine)

            # 7) Pay fine
            r_pay = self.client.post(f"/api/fines/{fine_id}/pay", json={"note": "Đã thu test"}, headers=self.staff_headers)
            self.assertEqual(r_pay.status_code, 200)
            pay_body = r_pay.json()
            self.assertTrue(pay_body["success"])
            paid = pay_body["data"]
            self.assertEqual(paid["status"], "paid")
            self.assertTrue(paid.get("paid_by"))
            self.assertTrue(paid.get("paid_at"))

            # 8) Paying again -> 400
            r_pay2 = self.client.post(f"/api/fines/{fine_id}/pay", json={}, headers=self.staff_headers)
            self.assertEqual(r_pay2.status_code, 400)

            # 9) History contains this fine
            r_hist = self.client.get(f"/api/fines/history?member_id={member_id}", headers=self.staff_headers)
            self.assertEqual(r_hist.status_code, 200)
            hist = r_hist.json()
            self.assertIsInstance(hist, list)
            self.assertTrue(any(item.get("id") == fine_id for item in hist))

            # 10) Backfill: delete receipt then backfill recreates it for this returned borrow
            db.execute("DELETE FROM fine_receipts WHERE id=%s", (fine_id,))
            r_backfill = self.client.post("/api/fines/backfill", headers=self.staff_headers)
            self.assertEqual(r_backfill.status_code, 200)
            bf = r_backfill.json()
            self.assertTrue(bf["success"])
            self.assertGreaterEqual(bf["data"]["created"], 1)
            r_list3 = self.client.get(f"/api/fines?keyword={borrow_id}", headers=self.staff_headers)
            self.assertEqual(r_list3.status_code, 200)
            recreated = next((f for f in r_list3.json() if f.get("borrow_id") == borrow_id), None)
            self.assertIsNotNone(recreated, "Backfill phải tạo lại phiếu phạt cho borrow quá hạn đã trả")
            if recreated:
                created_ids.append(recreated["id"])

            # Cancel flow (small): create 2nd overdue borrow -> receipt -> cancel -> invalid transitions
            r_borrow2 = self.client.post("/api/borrows", json={
                "book_id": book_id,
                "member_id": member_id,
                "days": 14,
            }, headers=self.staff_headers)
            self.assertEqual(r_borrow2.status_code, 201)
            borrow2_id = r_borrow2.json()["data"]["borrow_id"]
            db.execute("UPDATE borrows SET due_date=%s WHERE id=%s", ((date.today() - timedelta(days=2)).strftime("%Y-%m-%d"), borrow2_id))
            r_ret2 = self.client.post(f"/api/borrows/{borrow2_id}/return", headers=self.staff_headers)
            self.assertEqual(r_ret2.status_code, 200)
            self.assertGreater(r_ret2.json()["fine_amount"], 0)

            r_list4 = self.client.get(f"/api/fines?keyword={borrow2_id}", headers=self.staff_headers)
            self.assertEqual(r_list4.status_code, 200)
            receipt2 = next((f for f in r_list4.json() if f.get("borrow_id") == borrow2_id), None)
            self.assertIsNotNone(receipt2)
            fine2_id = receipt2["id"]
            created_ids.append(fine2_id)

            r_cancel = self.client.post(f"/api/fines/{fine2_id}/cancel", json={"note": "Hủy test"}, headers=self.staff_headers)
            self.assertEqual(r_cancel.status_code, 200)
            cancelled = r_cancel.json()["data"]
            self.assertEqual(cancelled["status"], "cancelled")

            r_cancel2 = self.client.post(f"/api/fines/{fine2_id}/cancel", json={}, headers=self.staff_headers)
            self.assertEqual(r_cancel2.status_code, 400)
            r_pay_cancelled = self.client.post(f"/api/fines/{fine2_id}/pay", json={}, headers=self.staff_headers)
            self.assertEqual(r_pay_cancelled.status_code, 400)
        finally:
            # Cleanup fine receipts first (members/books delete may SET NULL / cascade borrows)
            cleanup_ids = list({x for x in created_ids if x})
            for fid in cleanup_ids:
                try:
                    db.execute("DELETE FROM fine_receipts WHERE id=%s", (fid,))
                except Exception:
                    pass
            for bid in (borrow_id, borrow2_id, borrow_ontime_id):
                if bid:
                    try:
                        db.execute("DELETE FROM fine_receipts WHERE borrow_id=%s", (bid,))
                    except Exception:
                        pass
            if member_id:
                try:
                    db.execute("DELETE FROM fine_receipts WHERE member_id=%s", (member_id,))
                except Exception:
                    pass
            # Return the on-time borrow if still active so book available is restored before delete
            if borrow_ontime_id:
                try:
                    self.client.post(f"/api/borrows/{borrow_ontime_id}/return", headers=self.staff_headers)
                except Exception:
                    pass
            if book_id:
                try:
                    self.client.delete(f"/api/books/{book_id}", headers=self.staff_headers)
                except Exception:
                    pass
            if member_id:
                try:
                    self.client.delete(f"/api/members/{member_id}", headers=self.staff_headers)
                except Exception:
                    pass

    def test_11_renew_return_and_concurrent_last_copy(self):
        uid = int(time.time() * 1000)
        db = get_db()
        rate = get_config().get("fine_per_day", 5000)
        book_id = member_id = None
        borrow_ids = []
        try:
            # 1) Tạo sách chỉ có 1 bản sao và 1 độc giả
            r_b = self.client.post("/api/books", json={
                "title": f"Sách Bản Cuối {uid}",
                "author": "Tác Giả C1",
                "category": "Công Nghệ",
                "total": 1,
            }, headers=self.staff_headers)
            self.assertEqual(r_b.status_code, 201)
            book_id = r_b.json()["data"]["book_id"]

            r_m = self.client.post("/api/members", json={
                "name": f"Độc Giả C1 {uid}",
                "email": f"c1_{uid}@example.com",
                "phone": "0900008888",
            }, headers=self.staff_headers)
            self.assertEqual(r_m.status_code, 201)
            member_id = r_m.json()["data"]["member_id"]

            # 2) Mượn đồng thời bản sách cuối cùng bằng 2 luồng -> đúng 1 thành công (201), 1 bị từ chối (400)
            def _try_borrow():
                with TestClient(app) as c:
                    return c.post("/api/borrows", json={
                        "book_id": book_id,
                        "member_id": member_id,
                        "days": 7,
                    }, headers=self.staff_headers)

            with ThreadPoolExecutor(max_workers=2) as pool:
                f1 = pool.submit(_try_borrow)
                f2 = pool.submit(_try_borrow)
                responses = [f1.result(), f2.result()]

            statuses = sorted(r.status_code for r in responses)
            self.assertEqual(statuses, [201, 400], f"Mượn đồng thời bản cuối phải trả [201, 400], thực tế: {statuses}")
            ok_resp = next(r for r in responses if r.status_code == 201)
            borrow_id = ok_resp.json()["data"]["borrow_id"]
            borrow_ids.append(borrow_id)

            book_after = self.client.get(f"/api/books/{book_id}", headers=self.staff_headers).json()
            self.assertEqual(book_after["available"], 0)

            # 3) Gia hạn lần 1 & lần 2 thành công (200), gia hạn lần 3 bị từ chối (400)
            r_ren1 = self.client.post(f"/api/borrows/{borrow_id}/renew", json={"days": 7}, headers=self.staff_headers)
            self.assertEqual(r_ren1.status_code, 200)
            self.assertEqual(r_ren1.json()["data"]["renew_count"], 1)

            r_ren2 = self.client.post(f"/api/borrows/{borrow_id}/renew", json={"days": 7}, headers=self.staff_headers)
            self.assertEqual(r_ren2.status_code, 200)
            self.assertEqual(r_ren2.json()["data"]["renew_count"], 2)

            r_ren3 = self.client.post(f"/api/borrows/{borrow_id}/renew", json={"days": 7}, headers=self.staff_headers)
            self.assertEqual(r_ren3.status_code, 400)

            # 4) Trả đúng hạn -> overdue_days == 0, fine_amount == 0
            r_ret_ontime = self.client.post(f"/api/borrows/{borrow_id}/return", headers=self.staff_headers)
            self.assertEqual(r_ret_ontime.status_code, 200)
            ret_ok = r_ret_ontime.json()
            self.assertEqual(ret_ok["overdue_days"], 0)
            self.assertEqual(ret_ok["fine_amount"], 0)

            # 5) Trả muộn 2 ngày -> overdue_days == 2, fine_amount == 2 * fine_per_day (mặc định 10.000đ)
            r_b2 = self.client.post("/api/borrows", json={
                "book_id": book_id,
                "member_id": member_id,
                "days": 7,
            }, headers=self.staff_headers)
            self.assertEqual(r_b2.status_code, 201)
            borrow2_id = r_b2.json()["data"]["borrow_id"]
            borrow_ids.append(borrow2_id)

            two_days_ago = (date.today() - timedelta(days=2)).strftime("%Y-%m-%d")
            db.execute("UPDATE borrows SET due_date=%s WHERE id=%s", (two_days_ago, borrow2_id))

            r_ret_late = self.client.post(f"/api/borrows/{borrow2_id}/return", headers=self.staff_headers)
            self.assertEqual(r_ret_late.status_code, 200)
            ret_late = r_ret_late.json()
            self.assertEqual(ret_late["overdue_days"], 2)
            self.assertEqual(ret_late["fine_amount"], 2 * rate)
        finally:
            for bid in borrow_ids:
                try:
                    db.execute("DELETE FROM fine_receipts WHERE borrow_id=%s", (bid,))
                except Exception:
                    pass
            if book_id:
                try:
                    self.client.delete(f"/api/books/{book_id}", headers=self.staff_headers)
                except Exception:
                    pass
            if member_id:
                try:
                    self.client.delete(f"/api/members/{member_id}", headers=self.staff_headers)
                except Exception:
                    pass


if __name__ == "__main__":
    unittest.main()
