"""
API Client & API Controllers — Cầu nối HTTP giữa Giao diện CustomTkinter và RESTful API
"""
import logging
import os
import threading
import httpx

logger = logging.getLogger(__name__)


class APIClient:
    def __init__(self, base_url="http://127.0.0.1:8080"):
        self.base_url = base_url.rstrip("/")
        self.token = None
        self.client = httpx.Client(base_url=self.base_url, timeout=10.0)

    def set_token(self, token):
        self.token = token

    def clear_token(self):
        self.token = None

    def get_headers(self):
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def check_health(self) -> tuple[bool, str]:
        try:
            r = self.client.get("/health", headers=self.get_headers())
            if r.status_code == 200:
                data = r.json()
                if data.get("status") == "healthy":
                    return True, "API kết nối bình thường."
                return False, f"CSDL chưa sẵn sàng: {data.get('database_error')}"
            return False, f"Mã phản hồi từ máy chủ API: {r.status_code}"
        except Exception as e:
            return False, f"Không thể kết nối máy chủ RESTful API tại {self.base_url}: {e}"

    def request(self, method, endpoint, **kwargs):
        headers = self.get_headers()
        if "headers" in kwargs:
            headers.update(kwargs.pop("headers"))
        return self.client.request(method, endpoint, headers=headers, **kwargs)

    @staticmethod
    def _extract_error(response, default_msg: str) -> str:
        try:
            return response.json().get("detail", default_msg)
        except ValueError:
            return default_msg

    def get_json(self, endpoint: str, params=None, default=None):
        """Gửi GET request và trả về JSON, hoặc default nếu lỗi."""
        fallback = [] if default is None else default
        try:
            r = self.request("GET", endpoint, params=params)
            return r.json() if r.status_code == 200 else fallback
        except (httpx.RequestError, ValueError) as e:
            logger.warning("GET %s failed: %s", endpoint, e)
            return fallback

    def mutate(
        self,
        method: str,
        endpoint: str,
        ok_statuses=(200, 201),
        default_ok="Thành công.",
        default_err="Thao tác thất bại.",
        **kwargs,
    ) -> tuple[bool, str]:
        """Gửi request thay đổi dữ liệu và chuẩn hóa kết quả (ok, message)."""
        try:
            r = self.request(method, endpoint, **kwargs)
            if r.status_code in ok_statuses:
                try:
                    msg = r.json().get("message", default_ok)
                except ValueError:
                    msg = default_ok
                return True, msg
            return False, self._extract_error(r, default_err)
        except httpx.RequestError as e:
            return False, f"Lỗi kết nối API: {e}"


class _BaseController:
    def __init__(self, api: APIClient):
        self.api = api

    def _list(self, endpoint: str, keyword=None):
        return self.api.get_json(endpoint, params={"keyword": keyword} if keyword else None, default=[])

    def _post(self, endpoint: str, ok_msg: str, err_msg: str, ok_statuses=(200, 201), **kwargs):
        return self.api.mutate("POST", endpoint, ok_statuses=ok_statuses, default_ok=ok_msg, default_err=err_msg, **kwargs)

    def _put(self, endpoint: str, ok_msg: str, err_msg: str, **kwargs):
        return self.api.mutate("PUT", endpoint, ok_statuses=(200,), default_ok=ok_msg, default_err=err_msg, **kwargs)

    def _delete(self, endpoint: str, ok_msg: str, err_msg: str):
        return self.api.mutate("DELETE", endpoint, ok_statuses=(200,), default_ok=ok_msg, default_err=err_msg)


class UserAPIController(_BaseController):
    def login(self, username, password):
        u, p = (username or "").strip(), (password or "").strip()
        if not u or not p:
            return None, "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu."
        try:
            r = self.api.request("POST", "/api/auth/login", json={"username": u, "password": p})
            if r.status_code == 200:
                data = r.json()
                self.api.set_token(data.get("access_token"))
                return data.get("user"), "Đăng nhập thành công."
            return None, r.json().get("detail", "Đăng nhập thất bại.")
        except Exception as e:
            return None, f"Lỗi kết nối API: {e}"

    def get_users(self, keyword=None):
        return self._list("/api/users", keyword)

    def add_user(self, username, password, full_name, role="staff"):
        return self._post(
            "/api/users",
            "Thêm người dùng thành công.",
            "Lỗi khi thêm người dùng.",
            json={"username": username, "password": password, "full_name": full_name, "role": role},
        )

    def update_user(self, user_id, full_name, role, password=None, current_user_id=None):
        payload = {"full_name": full_name, "role": role}
        if password:
            payload["password"] = password
        return self._put(f"/api/users/{user_id}", "Cập nhật người dùng thành công.", "Lỗi khi cập nhật người dùng.", json=payload)

    def delete_user(self, user_id, current_user_id=None):
        return self._delete(f"/api/users/{user_id}", "Xóa người dùng thành công.", "Lỗi khi xóa người dùng.")

    def toggle_user_lock(self, user_id, is_locked):
        return self._put(
            f"/api/users/{user_id}/lock",
            "Cập nhật trạng thái khóa thành công.",
            "Lỗi khi cập nhật trạng thái khóa.",
            json={"is_locked": is_locked},
        )


class BookAPIController(_BaseController):
    def get_books(self, keyword=None):
        return self._list("/api/books", keyword)

    def add_book(self, title, author, category, total_str, cover_image=None):
        try:
            total = int(total_str)
        except (ValueError, TypeError):
            return False, "Vui lòng nhập tên sách và số lượng hợp lệ (lớn hơn 0)."
        payload = {
            "title": (title or "").strip(),
            "author": (author or "").strip(),
            "category": (category or "").strip(),
            "total": total,
        }
        if cover_image:
            payload["cover_image"] = cover_image
        return self._post("/api/books", "Thêm sách thành công.", "Lỗi khi thêm sách.", json=payload)

    def update_book(self, book_id, title, author, category, total_str, cover_image=None):
        if not book_id:
            return False, "Hãy chọn sách cần cập nhật."
        try:
            total = int(total_str)
        except (ValueError, TypeError):
            return False, "Vui lòng nhập tên sách và số lượng hợp lệ."
        payload = {
            "title": (title or "").strip(),
            "author": (author or "").strip(),
            "category": (category or "").strip(),
            "total": total,
        }
        if cover_image is not None:
            payload["cover_image"] = cover_image
        return self._put(f"/api/books/{book_id}", "Cập nhật sách thành công.", "Lỗi khi cập nhật sách.", json=payload)

    def upload_cover(self, file_source, filename="cover.jpg", book_id=None):
        try:
            if isinstance(file_source, str):
                filename = os.path.basename(file_source)
                with open(file_source, "rb") as f:
                    content = f.read()
            elif hasattr(file_source, "read"):
                content = file_source.read()
            else:
                content = file_source

            endpoint = f"/api/books/{book_id}/cover" if book_id else "/api/books/upload-cover"
            r = self.api.request("POST", endpoint, files={"file": (filename, content)})
            if r.status_code in (200, 201):
                data = r.json()
                cover_url = data.get("data", {}).get("cover_image") or data.get("cover_image")
                return True, cover_url, data.get("message", "Tải ảnh thành công.")
            return False, None, r.json().get("detail", "Lỗi khi tải ảnh bìa.")
        except Exception as e:
            return False, None, f"Lỗi kết nối upload ảnh: {e}"

    def delete_book(self, book_id):
        if not book_id:
            return False, "Hãy chọn sách cần xóa."
        return self._delete(f"/api/books/{book_id}", "Xóa sách thành công.", "Lỗi khi xóa sách.")


class CategoryAPIController(_BaseController):
    def get_categories(self, keyword=None):
        return self._list("/api/categories", keyword)

    def get_category_names(self):
        return self.api.get_json("/api/categories/names", default=[])

    def add_category(self, name):
        return self._post("/api/categories", "Thêm thể loại thành công.", "Lỗi khi thêm thể loại.", json={"name": (name or "").strip()})

    def update_category(self, cat_id, new_name):
        return self._put(f"/api/categories/{cat_id}", "Cập nhật thể loại thành công.", "Lỗi khi cập nhật thể loại.", json={"name": (new_name or "").strip()})

    def delete_category(self, cat_id):
        return self._delete(f"/api/categories/{cat_id}", "Xóa thể loại thành công.", "Lỗi khi xóa thể loại.")


class MemberAPIController(_BaseController):
    def get_members(self, keyword=None):
        return self._list("/api/members", keyword)

    def add_member(self, name, email, phone):
        payload = {"name": (name or "").strip(), "email": (email or "").strip(), "phone": (phone or "").strip()}
        return self._post("/api/members", "Thêm độc giả thành công.", "Lỗi khi thêm độc giả.", json=payload)

    def delete_member(self, member_id):
        return self._delete(f"/api/members/{member_id}", "Xóa độc giả thành công.", "Lỗi khi xóa độc giả.")


class BorrowAPIController(_BaseController):
    def get_borrows(self, keyword=None):
        return self._list("/api/borrows", keyword)

    def get_borrows_by_book(self, book_id):
        return self.api.get_json(f"/api/borrows/book/{book_id}", default=[])

    def get_borrows_by_member(self, member_id):
        return self.api.get_json(f"/api/borrows/member/{member_id}", default=[])

    def renew_book(self, borrow_id, days=7):
        return self._post(f"/api/borrows/{borrow_id}/renew", "Gia hạn mượn sách thành công.", "Lỗi khi gia hạn mượn sách.", ok_statuses=(200,), json={"days": days})

    def borrow_book(self, member_id_str, book_id_str, days_str):
        try:
            m_id, b_id = int(str(member_id_str).strip()), int(str(book_id_str).strip())
        except (ValueError, AttributeError):
            return False, "Vui lòng nhập đúng ID độc giả và ID sách (dạng số)."
        try:
            days = int(str(days_str).strip().split()[0])
            if days <= 0:
                return False, "Thời hạn mượn (số ngày) phải lớn hơn 0."
        except (ValueError, IndexError, AttributeError):
            return False, "Thời hạn mượn không hợp lệ. Vui lòng nhập số ngày hợp lệ."
        return self._post("/api/borrows", "Đã ghi nhận mượn sách.", "Lỗi khi ghi nhận mượn.", json={"member_id": m_id, "book_id": b_id, "days": days})

    def return_book(self, borrow_id):
        return self._post(f"/api/borrows/{borrow_id}/return", "Đã trả sách thành công.", "Lỗi khi trả sách.", ok_statuses=(200,))


class OverdueAPIController(_BaseController):
    def get_overdue_data(self):
        data = self.api.get_json("/api/overdue", default={})
        return data.get("items", []), data.get("total_fine", 0)

    def send_single_reminder_async(self, recipient, name, book_title, due_date, fine_str, callback):
        def worker():
            try:
                digits = "".join(ch for ch in str(fine_str) if ch.isdigit()) if fine_str else ""
                payload = {
                    "recipient": recipient,
                    "name": name,
                    "book_title": book_title,
                    "due_date": str(due_date),
                    "fine": int(digits) if digits else None,
                }
                ok = self.api.request("POST", "/api/overdue/send-reminder", json=payload).status_code == 200
            except Exception:
                ok = False
            if callback:
                callback(ok, recipient)

        threading.Thread(target=worker, daemon=True).start()

    def send_bulk_reminders_async(self, callback):
        def worker():
            try:
                r = self.api.request("POST", "/api/overdue/send-bulk")
                if r.status_code == 200:
                    cnt = r.json().get("data", {}).get("count", 0)
                    if callback:
                        callback(cnt, cnt)
                    return
            except Exception:
                pass
            if callback:
                callback(0, 0)

        threading.Thread(target=worker, daemon=True).start()


class DashboardAPIController(_BaseController):
    def get_dashboard_data(self):
        return self.api.get_json(
            "/api/dashboard",
            default={
                "books_count": 0, "books_total": 0, "books_available": 0,
                "books_borrowed": 0, "members_count": 0, "borrows_count": 0,
                "recent_borrows": [],
            },
        )


class ReportAPIController(_BaseController):
    def get_report_data(self):
        return self.api.get_json(
            "/api/reports",
            default={
                "kpis": {"books_count": 0, "members_count": 0, "borrows_count": 0, "fines_total": 0},
                "top_books": [],
                "top_categories": [],
            },
        )

    def _export_file(self, endpoint: str, save_path: str, report_type: str, label: str):
        try:
            r = self.api.request("GET", endpoint, params={"report_type": report_type})
            if r.status_code == 200:
                with open(save_path, "wb") as f:
                    f.write(r.content)
                return True, f"Xuất file {label} thành công!"
            return False, f"Lỗi từ máy chủ: {r.status_code}"
        except (httpx.RequestError, OSError) as e:
            return False, f"Lỗi khi lưu file: {e}"

    def export_excel(self, save_path, report_type="all"):
        return self._export_file("/api/reports/export/excel", save_path, report_type, "Excel")

    def export_pdf(self, save_path, report_type="books"):
        return self._export_file("/api/reports/export/pdf", save_path, report_type, "PDF")
