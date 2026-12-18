# PHÂN CÔNG CÔNG VIỆC BACKEND LIBMASTER CHO 6 THÀNH VIÊN

> **Dự án**: LibMaster RESTful API Server (FastAPI + MySQL + Pydantic v2)  
> **Nguyên tắc phân chia**: Mỗi thành viên phụ trách trọn vẹn 1 phân hệ nghiệp vụ độc lập tương ứng với 1 bảng CSDL chính (riêng thành viên 6 phụ trách tổng hợp, báo cáo và kiểm thử toàn hệ thống). Đảm bảo không bị chồng chéo code khi làm việc nhóm qua Git.

---

## 📊 BẢNG TỔNG QUAN PHÂN CHIA (6 THÀNH VIÊN)

| STT | Thành Viên | Phân Hệ / Chức Năng Đảm Nhiệm | Các File Phụ Trách | Bảng DB Chính | Độ Khó |
|:---:|:---|:---|:---|:---:|:---:|
| **1** | **Thành viên 1** | **Xác thực, Phân quyền & Quản lý Tài khoản (Auth & Users)** | `backend/routers/auth_users.py`<br>`backend/core.py` *(token, auth/RBAC)*<br>`backend/models/user.py` | `users` | ⭐⭐⭐⭐ |
| **2** | **Thành viên 2** | **Quản lý Kho Sách & Tồn Kho (Books & Inventory)** | `backend/routers/catalog.py` *(`/api/books`)*<br>`backend/models/book.py` | `books` | ⭐⭐⭐ |
| **3** | **Thành viên 3** | **Quản lý Thể Loại Sách & Đồng Bộ Danh Mục (Categories)** | `backend/routers/catalog.py` *(`/api/categories`)*<br>`backend/models/category.py` | `categories`<br>*(liên kết `books`)* | ⭐⭐⭐ |
| **4** | **Thành viên 4** | **Quản lý Độc Giả & Hồ Sơ Bạn Đọc (Members)** | `backend/routers/catalog.py` *(`/api/members`)*<br>`backend/models/member.py` | `members`<br>*(liên kết `borrows`)* | ⭐⭐⭐ |
| **5** | **Thành viên 5** | **Mượn - Trả Sách, Quá Hạn, Tiền Phạt, Phiếu Phạt & Email Nhắc Nhở (Borrows, Fines & Overdue)** | `backend/routers/circulation.py`<br>`backend/routers/fines.py`<br>`backend/models/borrow.py`<br>`backend/models/fine.py`<br>`backend/core.py` *(mailer)* | `borrows`, `fine_receipts`<br>*(liên kết `books`, `members`)* | ⭐⭐⭐⭐⭐ |
| **6** | **Thành viên 6** | **Dashboard, Thống Kê Báo Cáo & Kiểm Thử Tự Động (Reports & Testing)** | `backend/routers/analytics.py`<br>`backend/models/report.py`<br>`backend/database.py`<br>`backend/main.py`<br>`tests/test_api.py` | Tất cả các bảng | ⭐⭐⭐⭐ |

---

## 👤 CHI TIẾT NHIỆM VỤ TỪNG THÀNH VIÊN

---

### 1. THÀNH VIÊN 1: XÁC THỰC, PHÂN QUYỀN & TÀI KHOẢN (AUTH & USERS)

#### a. Chức năng đảm nhiệm
- **Đăng nhập (`POST /api/auth/login`)**: Xác thực tài khoản/mật khẩu, sinh Bearer Token (chặn đăng nhập nếu tài khoản bị khóa `is_locked = 1`).
- **Xác thực phiên (`GET /api/auth/me`)**: Giải mã token, kiểm tra phiên làm việc hiện tại của người dùng.
- **Đổi mật khẩu (`POST /api/auth/change-password`)**: Cho phép người dùng đang đăng nhập (Admin/Staff) tự đổi mật khẩu của mình sau khi xác thực mật khẩu hiện tại.
- **Quản lý người dùng (`/api/users`)**: Toàn bộ CRUD tài khoản thủ thư/nhân viên (Staff/Admin).
- **Khóa & Mở khóa tài khoản (`PUT /api/users/{id}/lock`)**: Cho phép Admin khóa/mở khóa tài khoản nhân viên; chặn tự khóa chính mình và chặn khóa Admin duy nhất đang hoạt động.
- **Phân quyền RBAC**: Cơ chế bảo vệ endpoint bằng dependency `require_admin`; bảo vệ tài khoản admin duy nhất, không cho tự xóa tài khoản của chính mình.

#### b. Luồng hoạt động (Workflow)
```
[Client] 
   │  1. POST /api/auth/login (username, password)
   ▼
[routers/auth_users.py] ──> [models/user.py] (Tìm user theo username)
   │                           │
   │  2. So khớp hash          ▼
   ├────────────────────── [core.py: hash_password]
   │  3. Tạo Bearer Token
   ├────────────────────── [core.py: create_token]
   ▼
[Client nhận Token] ──> Gửi Header: Authorization: Bearer <token>
   │
   ▼
[Mọi Request API khác] ──> [core.py: get_current_user] ──> [core.py: verify_token]
                           └──> [core.py: require_admin] (Nếu cần quyền Admin)
```

#### c. File phụ trách
- Router: `backend/routers/auth_users.py`
- Model: `backend/models/user.py`
- Token & Bảo mật: `backend/core.py` (`create_token`, `verify_token`, `hash_password`, `get_current_user`, `require_admin`)
- Schema: `LoginRequest`, `ChangePasswordRequest`, `UserCreate`, `UserUpdate`, `UserLockRequest` trong `backend/schemas.py`
- Test liên quan: `tests/test_api.py` (Method `test_02_auth_flow`, `test_09_users_and_rbac`)

#### d. Bảng DB liên quan
- **Bảng `users`**:
  - `id`: Khóa chính (INT, Auto Increment)
  - `username`: Tên đăng nhập duy nhất (VARCHAR 50, UNIQUE)
  - `password_hash`: Chuỗi mật khẩu băm bảo mật (VARCHAR 255)
  - `full_name`: Họ và tên (VARCHAR 100)
  - `role`: Vai trò (`admin` hoặc `staff`)
  - `is_locked`: Trạng thái khóa tài khoản (TINYINT 1: 0 = hoạt động, 1 = bị khóa)

#### e. Cần học gì & Học ở đâu?
- **Kiến thức cần học**:
  - Cơ chế xác thực HTTP Authorization Header (Bearer Token).
  - FastAPI Security: `HTTPBearer`, Dependency Injection với `Depends()`.
  - Thuật toán băm mật khẩu an toàn (`hashlib`, `bcrypt`, `secrets`).
  - Xử lý mã lỗi HTTP: `401 Unauthorized`, `403 Forbidden`, `409 Conflict`.
- **Tài liệu tham khảo**:
  - [FastAPI Security & OAuth2](https://fastapi.tiangolo.com/tutorial/security/)
  - [FastAPI Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/)
  - [Password Hashing Best Practices (OWASP)](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)

---

### 2. THÀNH VIÊN 2: QUẢN LÝ KHO SÁCH & TỒN KHO (BOOKS & INVENTORY)

#### a. Chức năng đảm nhiệm
- **Danh sách & Tìm kiếm sách (`GET /api/books`)**: Hỗ trợ tìm kiếm theo từ khóa `keyword` (tìm theo tên sách, tác giả, thể loại).
- **CRUD Sách (`/api/books/{id}`)**: Thêm sách mới, xem chi tiết, sửa thông tin, xóa sách.
- **Upload & Cập nhật ảnh bìa sách (`POST /api/books/upload-cover`, `POST /api/books/{book_id}/cover`)**: Tải lên ảnh bìa sách vào thư mục `uploads/covers/` và gắn đường dẫn `cover_image` cho sách.
- **Ràng buộc tồn kho & bảo vệ xóa**: Đảm bảo khi cập nhật `total` không nhỏ hơn số cuốn đang cho mượn (`total >= old_total - old_available`), `available` không âm, và **chặn xóa sách (`400`)** nếu đang có lượt mượn chưa trả (`BookModel.active_borrow_count`).
- **Thống kê tồn kho (`GET /api/books/stats/inventory`)**: Báo cáo tổng đầu sách, tổng lượng sách hiện có, số lượng đang mượn.

#### b. Luồng hoạt động (Workflow)
```
[Client] 
   │  GET /api/books?keyword=python
   ▼
[routers/catalog.py] (Validate tham số query, kiểm tra Token)
   │
   ▼
[models/book.py] ──> Chạy query SQL:
   │                  SELECT * FROM books 
   │                  WHERE title LIKE %kw% OR author LIKE %kw% OR category LIKE %kw%
   ▼
[Client nhận JSON danh sách sách]
```

#### c. File phụ trách
- Router: `backend/routers/catalog.py` (nhóm endpoint `/api/books`)
- Model: `backend/models/book.py`
- Schema: `BookCreate` trong `backend/schemas.py`
- Test liên quan: `tests/test_api.py` (Method `test_04_book_endpoints`)

#### d. Bảng DB liên quan
- **Bảng `books`**:
  - `id`: Khóa chính (INT, Auto Increment)
  - `title`: Tựa đề sách (VARCHAR 255)
  - `author`: Tác giả (VARCHAR 255)
  - `category`: Tên thể loại (VARCHAR 100)
  - `total`: Tổng số sách thư viện có (INT >= 1)
  - `available`: Số sách hiện còn trong kho (INT >= 0, available <= total)
  - `cover_image`: Đường dẫn ảnh bìa (VARCHAR 255, nullable)

#### e. Cần học gì & Học ở đâu?
- **Kiến thức cần học**:
  - FastAPI Query Parameters (`keyword: Optional[str] = None`) và Path Parameters (`id: int`).
  - Pydantic Field Validation (`total: int = Field(gt=0)`) và logic tính tồn kho `available` khi cập nhật trong `BookModel.update`.
  - Truy vấn MySQL: `LIKE %keyword%`, `SUM()`, `COUNT()`.
- **Tài liệu tham khảo**:
  - [FastAPI Query Parameters and String Validations](https://fastapi.tiangolo.com/tutorial/query-params/)
  - [Pydantic Field Validation](https://docs.pydantic.dev/latest/concepts/validators/)
  - [MySQL LIKE Syntax & Pattern Matching](https://dev.mysql.com/doc/refman/8.0/en/pattern-matching.html)

---

### 3. THÀNH VIÊN 3: QUẢN LÝ THỂ LOẠI SÁCH & ĐỒNG BỘ DANH MỤC (CATEGORIES)

#### a. Chức năng đảm nhiệm
- **Danh sách thể loại (`GET /api/categories`)**: Trả về danh sách thể loại kèm số lượng sách tương ứng (`book_count`).
- **Danh sách tên thể loại (`GET /api/categories/names`)**: Phục vụ dropdown chọn thể loại bên client.
- **Thêm thể loại mới (`POST /api/categories`)**: Kiểm tra không cho phép tạo trùng tên thể loại.
- **Sửa thể loại (`PUT /api/categories/{id}`)**: Cập nhật tên thể loại và **đồng bộ cập nhật tên mới vào toàn bộ các sách** đang thuộc thể loại đó trong bảng `books`.
- **Xóa thể loại (`DELETE /api/categories/{id}`)**: Kiểm tra ràng buộc toàn vẹn, chặn xóa nếu vẫn còn sách thuộc thể loại này.

#### b. Luồng hoạt động (Workflow)
```
[Client] 
   │  PUT /api/categories/3 (Đổi "CNTT" -> "Công Nghệ Thông Tin")
   ▼
[routers/catalog.py]
   │
   ▼
[models/category.py: rename]
   ├── 1. Router kiểm tra trùng tên và kiểm tra ID thể loại tồn tại qua `CategoryModel.get(3)`.
   ├── 2. Thực thi tuần tự 2 câu lệnh UPDATE (với `autocommit=True`):
   │      - UPDATE categories SET name = 'Công Nghệ Thông Tin' WHERE id = 3;
   │      - UPDATE books SET category = 'Công Nghệ Thông Tin' WHERE category = 'CNTT';
   └── 3. Trả về 200 OK.
```

#### c. File phụ trách
- Router: `backend/routers/catalog.py` (nhóm endpoint `/api/categories`)
- Model: `backend/models/category.py`
- Schema: `CategoryCreate` trong `backend/schemas.py`
- Test liên quan: `tests/test_api.py` (Method `test_03_category_endpoints`)

#### d. Bảng DB liên quan
- **Bảng `categories`**:
  - `id`: Khóa chính (INT, Auto Increment)
  - `name`: Tên thể loại (VARCHAR 100, UNIQUE)
- **Bảng `books` (liên kết)**: Đồng bộ trường `category` và đếm số lượng sách (`COUNT(books.id)`).

#### e. Cần học gì & Học ở đâu?
- **Kiến thức cần học**:
  - Cập nhật đồng bộ dữ liệu nhiều bảng tuần tự trong MySQL (`autocommit=True`).
  - Truy vấn `LEFT JOIN` và `GROUP BY` để đếm số sách thuộc từng thể loại.
  - Xử lý mã lỗi HTTP: `409 Conflict` (trùng tên), `400 Bad Request` (chặn xóa khi còn sách).
- **Tài liệu tham khảo**:
  - [MySQL Transactions in Python](https://dev.mysql.com/doc/connector-python/en/connector-python-api-mysqlconnection-commit.html)
  - [FastAPI Handling Errors (HTTPException)](https://fastapi.tiangolo.com/tutorial/handling-errors/)
  - [SQL Joins & Group By Guide](https://www.w3schools.com/sql/sql_join.asp)

---

### 4. THÀNH VIÊN 4: QUẢN LÝ ĐỘC GIẢ & HỒ SƠ BẠN ĐỌC (MEMBERS)

#### a. Chức năng đảm nhiệm
- **Danh sách độc giả (`GET /api/members`)**: Lấy danh sách bạn đọc kèm số lượng sách đang mượn thực tế (`active_borrows`).
- **Chi tiết độc giả (`GET /api/members/{id}`)**: Xem thông tin chi tiết độc giả kèm `active_borrows` thực tế.
- **Thêm độc giả (`POST /api/members`)**: Nhận thông tin bạn đọc (`name`, `email`, `phone`) và lưu vào CSDL.
- **Cập nhật độc giả (`PUT /api/members/{id}`)**: Cập nhật họ tên, email, số điện thoại bạn đọc qua `MemberModel.update`.
- **Xóa độc giả (`DELETE /api/members/{id}`)**: Kiểm tra ràng buộc toàn vẹn trước khi xóa — **chặn xóa (`400`)** nếu độc giả đang mượn sách (`active_borrow_count > 0`) hoặc còn phiếu phạt chưa thu (`unpaid_fine_count > 0`).

#### b. Luồng hoạt động (Workflow)
```
[Client] 
   │  1. DELETE /api/members/10
   ▼
[routers/catalog.py]
   │
   ▼
[models/member.py: exists, active_borrow_count, unpaid_fine_count, delete]
   ├── 1. Kiểm tra độc giả tồn tại qua `MemberModel.exists(10)` (Nếu không có -> 404 Not Found)
   ├── 2. Kiểm tra đang mượn sách (`active_borrow_count > 0`) hoặc còn phiếu phạt chưa thu (`unpaid_fine_count > 0`) -> 400 Bad Request
   └── 3. Nếu hợp lệ, thực thi xóa:
          DELETE FROM members WHERE id = 10; -> Trả về 200 OK.
```

#### c. File phụ trách
- Router: `backend/routers/catalog.py` (nhóm endpoint `/api/members`)
- Model: `backend/models/member.py`
- Schema: `MemberCreate` trong `backend/schemas.py`
- Test liên quan: `tests/test_api.py` (Method `test_05_member_endpoints`)

#### d. Bảng DB liên quan
- **Bảng `members`**:
  - `id`: Khóa chính (INT, Auto Increment)
  - `name`: Tên bạn đọc (VARCHAR 255)
  - `email`: Email liên hệ (VARCHAR 255)
  - `phone`: Số điện thoại (VARCHAR 50)
- **Bảng `borrows` (liên kết)**: Đếm số phiếu mượn có `status = 'borrowed'` của bạn đọc và gắn `FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE`.

#### e. Cần học gì & Học ở đâu?
- **Kiến thức cần học**:
  - Pydantic Request Body (`MemberCreate`) và kiểm tra dữ liệu đầu vào.
  - `LEFT JOIN` và `GROUP BY` để tính toán trường động `active_borrows`.
  - Ràng buộc khóa ngoại `ON DELETE CASCADE` trong MySQL.
- **Tài liệu tham khảo**:
  - [Pydantic EmailStr & String Constraints](https://docs.pydantic.dev/latest/concepts/types/#extra-data-types)
  - [FastAPI Request Body & Data Validation](https://fastapi.tiangolo.com/tutorial/body/)
  - [Database Integrity Rules Tutorial](https://dev.mysql.com/doc/refman/8.0/en/constraint-foreign-key.html)

---

### 5. THÀNH VIÊN 5: MƯỢN - TRẢ SÁCH, QUÁ HẠN, TIỀN PHẠT, PHIẾU PHẠT & EMAIL NHẮC NHỞ (BORROWS, FINES & OVERDUE)

> **UI (client):** một màn hình gộp duy nhất "Quá Hạn & Phiếu Phạt" (`client/views/fines_view.py`); không còn màn hình Overdue riêng.

#### a. Chức năng đảm nhiệm
- **Tra cứu phiếu mượn (`GET /api/borrows`, `GET /api/borrows/book/{book_id}`, `GET /api/borrows/member/{member_id}`)**: Xem toàn bộ phiếu mượn (có tìm kiếm `keyword`) hoặc lọc lịch sử mượn theo từng đầu sách / từng độc giả.
- **Tạo phiếu mượn (`POST /api/borrows`)**:
  - Kiểm tra độc giả (`MemberModel.exists` -> `404`) và sách có tồn tại (`404`) cũng như còn trong kho (`available > 0` -> `400`).
  - Nhận `book_id`, `member_id`, `days` (mặc định `14`), tự động tính `due_date = borrow_date + timedelta(days=days)`.
  - Tạo phiếu mượn với trạng thái `borrowed` và tự động trừ số lượng sách sẵn có: `books.available -= 1`.
- **Ghi nhận trả sách (`POST /api/borrows/{id}/return`)**:
  - Kiểm tra phiếu mượn hợp lệ và chưa trả.
  - Tự động cộng trả lại sách vào kho: `books.available += 1`.
  - **Tính tiền phạt trễ hạn**: So sánh ngày trả thực tế với hạn trả. Nếu trễ `N` ngày thì tính `fine_amount = N * FINE_PER_DAY` (lấy từ `config.py`).
  - Đổi trạng thái phiếu thành `returned`.
  - **Chốt phiếu phạt**: nếu `fine_amount > 0`, gọi `FineModel.create_from_borrow(borrow_id, fine, overdue_days)` để tạo hoặc **cập nhật phiếu `unpaid` hiện có** với số tiền/số ngày thực tế (không tạo trùng) và snapshot `member_email`/tên/sách/hạn trả. Response trả sách giữ nguyên shape cũ (`borrow_id`, `return_date`, `overdue_days`, `fine_amount`, `message`); lỗi tạo/chốt phiếu phạt chỉ được log, không làm fail trả sách.
- **Gia hạn sách (`POST /api/borrows/{id}/renew`)**: Tăng ngày hẹn trả nếu chưa quá hạn.
- **Danh sách quá hạn & Tiền phạt (`GET /api/overdue`)**:
  - Lọc toàn bộ phiếu có `status = 'borrowed'` và `due_date < CURRENT_DATE()` (live).
  - Tính số ngày quá hạn và tiền phạt tạm tính theo thời gian thực; thống kê tổng số phiếu quá hạn và tổng tiền phạt đang nợ.
  - Endpoint tương thích ngược; có đồng bộ phiếu phạt best-effort (try/except + log) trước khi trả về.
- **Quản lý phiếu phạt (`/api/fines`)** (đồng bộ idempotent, tự tạo/làm mới phiếu cho mọi phiếu mượn đang quá hạn `borrowed & due_date < today`):
  - `GET /api/fines?keyword=&status=`: chạy đồng bộ rồi trả danh sách phiếu phạt (tìm theo mã phiếu/mã mượn/tên độc giả/tên sách).
  - `GET /api/fines/summary?sync=true`: tổng hợp số lượng/tổng tiền theo trạng thái `unpaid/paid/cancelled` (mặc định chạy đồng bộ trước; có thể truyền `sync=false` để bỏ qua đồng bộ lặp khi vừa gọi `/api/fines`).
  - `GET /api/fines/history?member_id=&limit=`: lịch sử phiếu đã thu.
  - `POST /api/fines/backfill`: đồng bộ thủ công (idempotent) — dọn phiếu `unpaid` không còn áp dụng, chốt phiếu đã trả có phạt, tạo phiếu thiếu cho phiếu đã trả có phạt và cho phiếu đang quá hạn chưa có phiếu, làm mới `overdue_days`/`fine_amount`/snapshot (`member_email`, tên, hạn trả).
  - `GET /api/fines/{id}`: chi tiết phiếu phạt (gồm `member_email`, `overdue_days`).
  - `POST /api/fines/{id}/pay`: xác nhận thu phạt (chỉ khi `unpaid` và phiếu mượn liên kết đã trả sách; lưu `paid_at`, `paid_by`, `note`).
  - `POST /api/fines/{id}/cancel`: hủy phiếu phạt (chỉ khi `unpaid`).
- **Gửi Email nhắc nhở (`POST /api/overdue/send-reminder`, `POST /api/overdue/send-bulk`)**:
  - Gửi email nhắc nhở riêng lẻ hoặc hàng loạt (kèm số tiền phạt quá hạn tính theo ngày) cho các độc giả đến hạn / quá hạn thông qua `backend/core.py` (`send_reminder_email`) chạy nền với `BackgroundTasks`.

#### b. Luồng hoạt động (Workflow)
```
--- 1. LUỒNG MƯỢN SÁCH ---
[Client] ──> POST /api/borrows (book_id=3, member_id=2, days=14)
   │
   ▼
[routers/circulation.py + models/borrow.py: create]
   ├── Kiểm tra sách tồn tại và `books.available > 0` (Nếu không có -> 404, hết sách -> 400)
   ├── Tính due_date = borrow_date + timedelta(days=14)
   ├── INSERT INTO borrows (book_id, member_id, borrow_date, due_date, status, renew_count)
   ├── UPDATE books SET available = available - 1 WHERE id = 3;
   └── Trả về 201 Created.

--- 2. LUỒNG TRẢ SÁCH & PHẠT ---
[Client] ──> POST /api/borrows/7/return
   │
   ▼
[routers/circulation.py + models/borrow.py: mark_returned]
   ├── Lấy due_date. Overdue days = max(0, (today - due_date).days)
   ├── fine_amount = overdue_days * FINE_PER_DAY (ví dụ: 3 ngày * 5000 = 15000 VNĐ)
   ├── UPDATE borrows SET return_date=today, fine_amount=..., status='returned' WHERE id=7;
   ├── UPDATE books SET available = available + 1 WHERE id = borrow.book_id;
   ├── Nếu fine_amount > 0: FineModel.create_from_borrow(...) -> tạo mới hoặc chốt phiếu `unpaid` hiện có trong `fine_receipts`
   └── Trả về thông tin phiếu trả và tiền phạt (response shape không đổi).

--- 3. LUỒNG DANH SÁCH QUÁ HẠN & GỬI EMAIL ---
[Client] ──> GET /api/overdue
   │
   ▼
[routers/circulation.py + models/borrow.py: overdue]
   ├── Đồng bộ phiếu phạt best-effort qua `FineModel.backfill(...)`
   ├── Query JOIN borrows + members + books WHERE status='borrowed' AND due_date < today
   └── Tính overdue_days và fine_amount tạm tính cho từng bạn đọc.

[Client] ──> POST /api/overdue/send-reminder | POST /api/overdue/send-bulk
   │
   ▼
[routers/circulation.py] ──> BackgroundTasks ──> [backend/core.py: send_reminder_email]
```

#### c. File phụ trách
- Router: `backend/routers/circulation.py` (`/api/borrows`, `/api/overdue`), `backend/routers/fines.py` (`/api/fines`)
- Model: `backend/models/borrow.py` (phối hợp cập nhật `backend/models/book.py`), `backend/models/fine.py` (`fine_receipts`)
- Email & Helpers: `backend/core.py` (`send_reminder_email`, `parse_date`), `scripts/test_mail.py`
- Schema: `BorrowCreate`, `BorrowRenew`, `EmailReminderRequest`, `FineActionRequest` trong `backend/schemas.py`
- Cấu hình: `config.py` (biến `FINE_PER_DAY` / `fine_per_day`, cấu hình SMTP)
- Test liên quan: `tests/test_api.py` (Method `test_06_borrow_and_return_flow`, `test_07_overdue_and_emails`, `test_10_fines_flow`)

#### d. Bảng DB liên quan
- **Bảng `borrows`**:
  - `id`: Khóa chính (INT, Auto Increment)
  - `book_id`: Khóa ngoại -> `books(id)`
  - `member_id`: Khóa ngoại -> `members(id)`
  - `borrow_date`: Ngày mượn (DATE)
  - `due_date`: Hạn trả (DATE)
  - `return_date`: Ngày trả thực tế (DATE, NULL khi đang mượn)
  - `fine_amount`: Tiền phạt (INT, mặc định 0)
  - `renew_count`: Số lần gia hạn (INT, mặc định 0)
  - `status`: Trạng thái (`borrowed` hoặc `returned`)
- **Bảng `fine_receipts`**:
  - `id`: Khóa chính (INT, Auto Increment)
  - `borrow_id`: Khóa ngoại -> `borrows(id)` (UNIQUE, `ON DELETE SET NULL`)
  - `member_id`: Khóa ngoại -> `members(id)` (`ON DELETE SET NULL`)
  - `member_name`, `member_email`, `book_title`: snapshot thông tin độc giả & sách tại thời điểm lập/đồng bộ phiếu
  - `due_date`, `overdue_days`, `fine_amount`: hạn trả, số ngày quá hạn và số tiền phạt
  - `status`: `unpaid` / `paid` / `cancelled`
  - `paid_at`, `paid_by`, `note`, `created_at`: thông tin thu/hủy và thời gian
- **Bảng `books`**: Tự động trừ/cộng cột `available`.

#### e. Cần học gì & Học ở đâu?
- **Kiến thức cần học**:
  - Xử lý ngày tháng trong Python: Thư viện `datetime.date`, tính khoảng cách ngày (`delta.days`).
  - Giao dịch CSDL an toàn (Transaction ACID: Mượn sách và trừ kho phải đồng bộ).
  - Lập trình State Machine: Chuyển đổi trạng thái mượn -> trả, chặn trả 2 lần.
- **Tài liệu tham khảo**:
  - [Python datetime — Basic date and time types](https://docs.python.org/3/library/datetime.html)
  - [FastAPI Response Status Codes](https://fastapi.tiangolo.com/tutorial/response-status-code/)
  - [Database Transactions Tutorial](https://www.geeksforgeeks.org/sql-transactions/)

---

### 6. THÀNH VIÊN 6: DASHBOARD, BÁO CÁO THỐNG KÊ & HẠ TẦNG TEST (REPORTS & TESTING)

#### a. Chức năng đảm nhiệm
- **Tổng quan Dashboard (`GET /api/dashboard`)**:
  - Thống kê các chỉ số thời gian thực: Tổng đầu sách, tổng số lượng sách, sách sẵn có, sách đang mượn, tổng bạn đọc, số bạn đọc đang mượn (`active_members_count`), tổng phiếu mượn.
  - Danh sách 8 giao dịch mượn/trả gần nhất (trong `ReportModel.dashboard()`).
- **Báo cáo & Phân tích (`GET /api/reports`)**:
  - KPIs hoạt động thư viện (trong đó `fines_total` tính tổng tiền phạt đã thu từ `fine_receipts WHERE status='paid'`).
  - Top sách được mượn nhiều nhất (mặc định `limit=10`).
  - Top các thể loại sách được mượn nhiều nhất.
- **Xuất báo cáo (`GET /api/reports/export/excel`, `GET /api/reports/export/pdf`)**:
  - Xuất file Excel (`.xlsx` với `openpyxl`) và PDF (`.pdf` với `reportlab`, tối đa 200 dòng) cho các báo cáo kho sách (`books`), mượn trả (`borrows`), độc giả (`members`) và phiếu phạt (`fines`).
- **Hạ tầng Server & Database**:
  - Quản lý kết nối MySQL trong `backend/database.py` (mở kết nối mới cho mỗi lần gọi qua `mysql.connector.connect(..., autocommit=True)`).
  - Khởi tạo FastAPI App, cấu hình CORS Middleware, mount `StaticFiles` tại `/uploads`, và cung cấp endpoint hệ thống `GET /`, `GET /health` trong `backend/main.py`.
- **Kiểm thử tự động toàn diện (Integration Testing)**:
  - Duy trì và mở rộng bộ test `tests/test_api.py`.
  - Đảm bảo toàn bộ 100% test cases pass sau khi các thành viên ghép code.

#### b. Luồng hoạt động (Workflow)
```
[Client] ──> GET /api/dashboard
   │
   ▼
[routers/analytics.py] ──> [models/report.py: ReportModel.dashboard()]
   │
   ├── Query 1: Tổng hợp số liệu `books`, `members`, `borrows`
   └── Query 2: Lấy 8 giao dịch mượn/trả gần nhất kèm `display_status`
   │
   ▼
[Trả JSON tổng hợp cho Client hiển thị biểu đồ]
```

#### c. File phụ trách
- Router: `backend/routers/analytics.py` (`/api/dashboard`, `/api/reports`)
- Model: `backend/models/report.py`
- Cấu hình & Hạ tầng: `backend/database.py`, `backend/main.py`
- Bộ test tự động: `tests/test_api.py`, `tests/test_gui_integration.py`

#### d. Bảng DB liên quan
- **Truy vấn tổng hợp trên tất cả các bảng**:
  - `books`, `categories`, `members`, `borrows`, `fine_receipts`, `users`.
  - Áp dụng kỹ thuật SQL tổng hợp: `COUNT()`, `SUM()`, `COALESCE()`, `GROUP BY`, `ORDER BY ... DESC LIMIT`.

#### e. Cần học gì & Học ở đâu?
- **Kiến thức cần học**:
  - Truy vấn phân tích và tổng hợp số liệu SQL (`GROUP BY`, `ORDER BY`, Aggregate Functions).
  - Viết Unit Test & Integration Test trong Python với `unittest` và `fastapi.testclient.TestClient`.
  - Quản lý vòng đời ứng dụng FastAPI (`StaticFiles`, middleware CORS, `GET /`, `GET /health`).
  - Kết nối MySQL qua `mysql.connector.connect(..., autocommit=True)` và tự động khởi tạo schema DB.
- **Tài liệu tham khảo**:
  - [FastAPI Testing Tutorial](https://fastapi.tiangolo.com/tutorial/testing/)
  - [Python unittest framework](https://docs.python.org/3/library/unittest.html)
  - [MySQL Aggregate Functions & Analytics](https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html)
  - [FastAPI CORS Guide](https://fastapi.tiangolo.com/tutorial/cors/)

---

## 🛠️ TIÊU CHUẨN NGHIỆM THU & QUY TRÌNH GHÉP CODE

### 1. Phân chia nhánh Git (Branching Strategy)
- Mỗi thành viên làm việc độc lập trên 1 nhánh tính năng:
  - Thành viên 1: `feature/auth-and-users`
  - Thành viên 2: `feature/books-inventory`
  - Thành viên 3: `feature/categories-management`
  - Thành viên 4: `feature/members-management`
  - Thành viên 5: `feature/borrows-and-overdue`
  - Thành viên 6: `feature/dashboard-reports-tests`

### 2. Tiêu chí hoàn thành (Definition of Done)
1. **Kiểm tra Swagger UI**: Truy cập `http://localhost:8080/docs`, test các endpoint của module mình đảm bảo trả về đúng mã HTTP (200, 201, 400, 401, 404, 409).
2. **Schema đầy đủ**: 100% Request body đều có schema validate rõ ràng trong `backend/schemas.py`.
3. **Chạy test tự động**: Trước khi tạo Pull Request, chạy lệnh test toàn diện và đảm bảo **OK** 100%:
   ```bash
   python -m unittest discover tests
   ```
