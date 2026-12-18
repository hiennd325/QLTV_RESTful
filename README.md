# LibMaster RESTful API Server (new_python)

Dự án chuyển đổi toàn diện hệ thống Quản lý Thư viện sang mô hình **RESTful API** hiện đại bằng **FastAPI**, giữ nguyên 100% chức năng và quy tắc nghiệp vụ từ phiên bản gốc.

---

## 🚀 Tính Năng Chính (Full Features)

- **Authentication & RBAC**: Đăng nhập qua HMAC-SHA256 Bearer Token, phân quyền Admin / Staff, tự động bảo vệ tài khoản admin duy nhất và chặn xóa chính mình.
- **Quản Lý Sách (Books)**: CRUD sách, tìm kiếm theo từ khóa/mã, cập nhật tồn kho tự động, thống kê tồn kho (`/api/books/stats/inventory`), upload ảnh bìa sách (phục vụ tĩnh qua `/uploads`).
- **Quản Lý Thể Loại (Categories)**: CRUD thể loại, đồng bộ tên thể loại trong toàn bộ sách liên quan, bảo vệ không cho xóa thể loại nếu còn sách.
- **Quản Lý Độc Giả (Members)**: CRUD bạn đọc, tự động đếm số sách đang mượn (`active_borrows`).
- **Quy Trình Mượn / Trả (Borrows)**: Ghi nhận mượn sách, tự động trừ số lượng sách sẵn có, gia hạn phiếu mượn (`POST /api/borrows/{borrow_id}/renew`), ghi nhận trả sách, tính số ngày quá hạn và tiền phạt theo ngày (`fine_per_day`), đồng thời chốt (finalize) số tiền/số ngày trên phiếu phạt tương ứng.
- **Quá Hạn & Phiếu Phạt (Fines, màn hình gộp)**: Một màn hình duy nhất "Quá Hạn & Phiếu Phạt" để theo dõi phiếu quá hạn, xem/thu/hủy phiếu phạt và gửi email nhắc nhở đơn lẻ/hàng loạt. Phiếu phạt được **tự tạo/làm mới** cho mọi phiếu mượn đang quá hạn (`status='borrowed' AND due_date < today`) khi đồng bộ; `GET /api/fines`, `GET /api/fines/summary` và `GET /api/overdue` đều kích hoạt đồng bộ (overdue là best-effort).
- **Dashboard & Báo Cáo (Dashboard & Reports)**: Tổng quan số liệu tức thời, danh sách mượn gần nhất, KPIs, Top sách và Top thể loại được mượn nhiều nhất, xuất báo cáo Excel/PDF (`GET /api/reports/export/excel`, `GET /api/reports/export/pdf`).
- **Tài Liệu API Trực Quan**: Tự động sinh Swagger UI (`/docs`) và ReDoc (`/redoc`).

---

## 📦 Cài Đặt & Khởi Chạy

### Yêu cầu hệ thống
- **Python 3.10+** (trên Windows, tích chọn **"Add python.exe to PATH"** khi cài đặt; giữ mặc định cài kèm `tcl/tk` để chạy giao diện CustomTkinter).
- **MySQL Server** đang chạy (MySQL Community Server, XAMPP, hoặc Laragon). Hệ thống sẽ tự động tạo database và các bảng khi khởi chạy lần đầu.

### 1. Cài đặt môi trường ảo và thư viện:

- **Linux / macOS:**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

- **Windows (PowerShell):**
  ```powershell
  py -m venv .venv
  # Nếu PowerShell chặn chạy script, chạy lệnh sau một lần rồi kích hoạt lại:
  # Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```

- **Windows (Command Prompt / CMD):**
  ```cmd
  py -m venv .venv
  .venv\Scripts\activate.bat
  pip install -r requirements.txt
  ```
  > *Ghi chú: nếu máy Windows không có lệnh `py`, thay bằng `python`.*

### 2. Cấu hình CSDL & Hệ thống (`.env`):
Sao chép `.env.example` thành `.env` (nếu chưa có) và điều chỉnh thông số cho đúng với MySQL đang chạy:
- **Linux / macOS:** `cp .env.example .env`
- **Windows (CMD):** `copy .env.example .env`
- **Windows (PowerShell):** `Copy-Item .env.example .env`

Giá trị mặc định trong `config.py`:
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=""
DB_NAME=library_db
FINE_PER_DAY=5000

SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_EMAIL=example@gmail.com
SMTP_PASSWORD=""

API_BASE_URL=http://127.0.0.1:8080
```

> **Gmail SMTP:** bật Xác minh 2 bước cho tài khoản Google, tạo **App Password** (16 ký tự) rồi dùng làm `SMTP_PASSWORD`; `SMTP_EMAIL` là địa chỉ Gmail đầy đủ. Không dùng mật khẩu đăng nhập Google thông thường. Sau khi điền `.env`, khởi động lại server và kiểm tra bằng:
> ```bash
> python -m scripts.test_mail nguoinhan@example.com
> ```

### 3. Khởi tạo dữ liệu mẫu (Tùy chọn):
> Đảm bảo **MySQL Server** đã được bật (trên Windows có thể bật qua XAMPP Control Panel → Start MySQL hoặc Windows Services) và môi trường ảo `.venv` đang được kích hoạt.
```bash
python -m scripts.reset_db
python -m scripts.seed_data
```

### 4. Khởi chạy Ứng Dụng

> **Lưu ý khi chạy đồng thời Backend & GUI Client (đặc biệt trên Windows):** cần mở **2 cửa sổ terminal** (PowerShell / CMD / Terminal), cả hai đều kích hoạt môi trường ảo `.venv`:
> - **Cửa sổ 1** chạy Backend Server và giữ mở.
> - **Cửa sổ 2** chạy Desktop GUI Client.
>
> *(Nếu không muốn kích hoạt `.venv` trên Windows, có thể gọi trực tiếp `.venv\Scripts\python.exe` thay cho `python`, ví dụ: `.venv\Scripts\python.exe app.py --server`.)*

#### Cách A: Dùng file điều phối tổng hợp (`app.py`)
```bash
# Cửa sổ 1 - Khởi chạy FastAPI Server (cổng 8080):
python app.py --server

# Cửa sổ 2 - Khởi chạy Desktop GUI Client (CustomTkinter):
python app.py

# Kiểm tra nhanh kết nối Server API (Self-test):
python app.py --test
```

#### Cách B: Khởi chạy từng module độc lập
- **Khởi chạy Máy chủ RESTful API (Backend)**:
  ```bash
  python -m backend.main
  # hoặc dùng uvicorn trực tiếp:
  uvicorn backend.main:app --host 0.0.0.0 --port 8080 --reload
  ```
  - **Tài liệu Swagger UI**: `http://localhost:8080/docs`
  - **Tài liệu ReDoc**: `http://localhost:8080/redoc`

- **Khởi chạy Giao diện Desktop (CustomTkinter GUI Client)**:
  ```bash
  python -m client.main
  ```

---

## 🧪 Chạy Kiểm Thử Tự Động (Unit & Integration Tests)


Dự án đi kèm bộ kiểm thử API toàn diện kiểm tra tất cả endpoint và mã trạng thái HTTP:
```bash
python -m unittest discover tests
```

---

## 📋 Danh Sách Endpoint RESTful API

### 🌐 Hệ Thống (General)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/` | Thông tin API & đường dẫn tài liệu | Public |
| `GET` | `/health` | Kiểm tra trạng thái API và kết nối MySQL | Public |

### 🔐 Xác Thực (Auth)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `POST` | `/api/auth/login` | Đăng nhập lấy Bearer Token | Public |
| `GET` | `/api/auth/me` | Lấy thông tin tài khoản hiện tại | Đã đăng nhập |
| `POST` | `/api/auth/change-password` | Tự đổi mật khẩu tài khoản đang đăng nhập | Đã đăng nhập |

### 👥 Người Dùng (Users)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/api/users` | Danh sách người dùng (hỗ trợ `keyword`) | Admin |
| `GET` | `/api/users/{id}` | Chi tiết người dùng | Admin |
| `POST` | `/api/users` | Tạo tài khoản người dùng | Admin |
| `PUT` | `/api/users/{id}` | Cập nhật thông tin & mật khẩu | Admin |
| `PUT` | `/api/users/{id}/lock` | Khóa hoặc mở khóa tài khoản | Admin |
| `DELETE` | `/api/users/{id}` | Xóa tài khoản người dùng | Admin |

### 📚 Sách (Books)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/api/books` | Danh sách sách (hỗ trợ `keyword`) | Đã đăng nhập |
| `GET` | `/api/books/stats/inventory` | Thống kê số lượng tồn kho | Đã đăng nhập |
| `GET` | `/api/books/{id}` | Chi tiết sách | Đã đăng nhập |
| `POST` | `/api/books` | Thêm sách mới | Đã đăng nhập |
| `PUT` | `/api/books/{id}` | Cập nhật thông tin sách | Đã đăng nhập |
| `POST` | `/api/books/upload-cover` | Tải lên ảnh bìa sách | Đã đăng nhập |
| `POST` | `/api/books/{book_id}/cover` | Tải lên và gắn ảnh bìa cho sách | Đã đăng nhập |
| `DELETE` | `/api/books/{id}` | Xóa sách | Đã đăng nhập |

### 🏷️ Thể Loại (Categories)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/api/categories` | Danh sách thể loại kèm số lượng sách | Đã đăng nhập |
| `GET` | `/api/categories/names` | Danh sách tên các thể loại | Đã đăng nhập |
| `GET` | `/api/categories/{id}` | Chi tiết thể loại | Đã đăng nhập |
| `POST` | `/api/categories` | Thêm thể loại mới | Đã đăng nhập |
| `PUT` | `/api/categories/{id}` | Sửa tên thể loại (đồng bộ vào sách) | Đã đăng nhập |
| `DELETE` | `/api/categories/{id}` | Xóa thể loại (chặn nếu còn sách) | Đã đăng nhập |

### 👤 Độc Giả (Members)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/api/members` | Danh sách độc giả kèm số sách đang mượn | Đã đăng nhập |
| `GET` | `/api/members/{id}` | Chi tiết độc giả | Đã đăng nhập |
| `POST` | `/api/members` | Thêm độc giả mới | Đã đăng nhập |
| `PUT` | `/api/members/{id}` | Cập nhật thông tin độc giả | Đã đăng nhập |
| `DELETE` | `/api/members/{id}` | Xóa độc giả (chặn nếu đang mượn sách hoặc còn phiếu phạt chưa thu) | Đã đăng nhập |

### 🔄 Mượn / Trả (Borrows)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/api/borrows` | Danh sách phiếu mượn kèm trạng thái | Đã đăng nhập |
| `GET` | `/api/borrows/book/{book_id}` | Lịch sử mượn theo sách | Đã đăng nhập |
| `GET` | `/api/borrows/member/{member_id}` | Lịch sử mượn theo độc giả | Đã đăng nhập |
| `POST` | `/api/borrows` | Tạo phiếu mượn sách mới | Đã đăng nhập |
| `POST` | `/api/borrows/{borrow_id}/renew` | Gia hạn phiếu mượn | Đã đăng nhập |
| `POST` | `/api/borrows/{id}/return` | Trả sách, tính phạt quá hạn | Đã đăng nhập |

### ⏰ Quá Hạn & Email (Overdue)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/api/overdue` | Danh sách phiếu quá hạn (live) & tổng phạt; best-effort đồng bộ phiếu phạt. Endpoint tương thích ngược. | Đã đăng nhập |
| `POST` | `/api/overdue/send-reminder` | Gửi email nhắc nhở đơn lẻ | Đã đăng nhập |
| `POST` | `/api/overdue/send-bulk` | Gửi email nhắc nhở hàng loạt | Đã đăng nhập |

### 💸 Phiếu Phạt (Fines)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/api/fines` | Danh sách phiếu phạt (hỗ trợ `keyword`, `status`); chạy đồng bộ trước khi trả về | Đã đăng nhập |
| `GET` | `/api/fines/summary` | Tổng hợp số lượng / tổng tiền theo trạng thái; chạy đồng bộ trước khi trả về | Đã đăng nhập |
| `GET` | `/api/fines/history` | Lịch sử phiếu đã thu (hỗ trợ `member_id`, `limit`) | Đã đăng nhập |
| `POST` | `/api/fines/backfill` | Đồng bộ thủ công phiếu phạt (idempotent) | Đã đăng nhập |
| `GET` | `/api/fines/{id}` | Chi tiết phiếu phạt | Đã đăng nhập |
| `POST` | `/api/fines/{id}/pay` | Xác nhận đã thu phạt (chỉ khi `unpaid`) | Đã đăng nhập |
| `POST` | `/api/fines/{id}/cancel` | Hủy phiếu phạt (chỉ khi `unpaid`) | Đã đăng nhập |

> **Lưu ý:** Phiếu phạt được lưu bền trong bảng `fine_receipts` (snapshot tên độc giả / email / tên sách / hạn trả / số tiền / `overdue_days`). Đồng bộ (`backfill`) chạy idempotent: xóa phiếu `unpaid` không còn áp dụng, chốt phiếu của phiếu mượn đã trả có phạt, **tự tạo/làm mới phiếu `unpaid` cho mọi phiếu mượn đang quá hạn** (`status='borrowed' AND due_date < today`) và cập nhật `overdue_days`/`fine_amount` theo ngày. `GET /api/fines` và `GET /api/fines/summary` tự kích hoạt đồng bộ; `GET /api/overdue` cũng kích hoạt best-effort. Khi trả sách quá hạn qua `POST /api/borrows/{id}/return`, hệ thống chốt (finalize) phiếu phạt hiện có với số ngày/số tiền thực tế (không tạo trùng) và không làm thay đổi shape response của API trả sách.

### 📊 Tổng Quan & Báo Cáo (Dashboard & Reports)
| Phương thức | Endpoint | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/api/dashboard` | Thống kê số lượng & giao dịch gần nhất | Đã đăng nhập |
| `GET` | `/api/reports` | KPIs, Top 10 sách & Top 10 thể loại | Đã đăng nhập |
| `GET` | `/api/reports/export/excel` | Xuất báo cáo thống kê ra file Excel (`.xlsx`) | Đã đăng nhập |
| `GET` | `/api/reports/export/pdf` | Xuất báo cáo kho sách ra file PDF (`.pdf`) | Đã đăng nhập |

---

## 📁 Cấu Trúc Dự Án `new_python`

```text
new_python/
├── backend/                  # Toàn bộ mã nguồn RESTful API (FastAPI)
│   ├── models/               # Business models truy vấn MySQL
│   │   ├── book.py
│   │   ├── borrow.py
│   │   ├── category.py
│   │   ├── fine.py           # Model phiếu phạt (fine_receipts)
│   │   ├── member.py
│   │   ├── report.py
│   │   └── user.py
│   ├── routers/              # Các RESTful API router theo tài nguyên
│   │   ├── analytics.py
│   │   ├── auth_users.py
│   │   ├── catalog.py
│   │   ├── circulation.py
│   │   └── fines.py          # Router /api/fines
│   ├── core.py               # Token HMAC-SHA256, FastAPI dependencies (DB, Auth, RBAC), SMTP mailer & helpers
│   ├── database.py           # Kết nối & quản lý MySQL connection
│   ├── schemas.py            # Pydantic schemas (Request validation)
│   └── main.py               # FastAPI App instance & RESTful API entrypoint
│
├── client/                   # Toàn bộ ứng dụng Desktop GUI (CustomTkinter)
│   ├── views/                # Các view / màn hình giao diện người dùng
│   │   ├── books_view.py
│   │   ├── borrows_view.py
│   │   ├── categories_view.py
│   │   ├── dashboard_view.py
│   │   ├── fines_view.py     # Màn hình gộp "Quá Hạn & Phiếu Phạt" (gồm nhắc email)
│   │   ├── login_view.py
│   │   ├── members_view.py
│   │   ├── reports_view.py
│   │   └── users_view.py
│   ├── api_client.py         # HTTP client, _BaseController & API Controllers kết nối Backend
│   ├── theme.py              # Bảng màu Neon Purple & Slate theme
│   ├── widgets.py            # Custom UI components & helpers (make_button, build_treeview, ...)
│   └── main.py               # Giao diện chính ModernLibraryApp entrypoint
│
├── uploads/                  # Thư mục lưu tệp tĩnh (mount tại /uploads)
│   └── covers/               # Ảnh bìa sách tải lên
│
├── scripts/                  # Bộ tiện ích khởi tạo và quản lý dữ liệu CSDL
│   ├── schema.sql            # Cấu trúc bảng MySQL
│   ├── reset_db.py           # Dọn dẹp và đặt lại CSDL
│   ├── seed_data.py          # Chèn dữ liệu mẫu thực tế
│   └── test_mail.py          # Kiểm tra cấu hình gửi email SMTP trong .env
│
├── tests/                    # Bộ kiểm thử tự động API & GUI Client
│   ├── test_api.py
│   └── test_gui_integration.py
│
├── app.py                    # File điều phối khởi chạy tổng thể (GUI / Server / Test)
├── config.py                 # Tiện ích đọc cấu hình từ .env
├── requirements.txt          # Danh sách thư viện Python phụ thuộc
├── .env.example              # Mẫu cấu hình biến môi trường
└── .env                      # File cấu hình biến môi trường
```

