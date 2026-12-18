from tkinter import ttk, messagebox
import customtkinter as ctk

from config import load_config
from client.theme import THEME, RADIUS
from client.widgets import INP_KW, make_button
from client.api_client import (
    APIClient, UserAPIController, BookAPIController, CategoryAPIController,
    MemberAPIController, BorrowAPIController,
    FineAPIController, DashboardAPIController, ReportAPIController,
)
from client.views import (
    DashboardView, BooksView, CategoriesView, MembersView,
    BorrowsView, FinesView, ReportsView, UsersView, LoginView,
)

_VIEW_SPECS = [
    ("login", None, LoginView, "user"),
    ("dashboard", "Tổng Quan", DashboardView, "dashboard"),
    ("books", "Quản Lý Sách", BooksView, "book"),
    ("categories", "Thể Loại Sách", CategoriesView, "category"),
    ("members", "Bạn Đọc", MembersView, "member"),
    ("borrows", "Mượn & Trả Sách", BorrowsView, "borrow"),
    ("fines", "Quá Hạn & Phiếu Phạt", FinesView, "fine"),
    ("reports", "Báo Cáo & Thống Kê", ReportsView, "report"),
    ("users", "Người Dùng", UsersView, "user"),
]


class ModernLibraryApp(ctk.CTk):
    def __init__(self, api_url=None):
        super().__init__()
        self.current_user = None
        self._init_api(api_url)

        self.title("LibMaster — Hệ Thống Quản Lý Thư Viện (RESTful API Client)")
        self.geometry("1240x760")
        self.minsize(1020, 660)
        ctk.set_appearance_mode("Light")
        ctk.set_default_color_theme("blue")
        self.configure(fg_color=THEME["bg_window"])
        self.withdraw()

        self.style_tables()
        self.setup_layout()

        ok, err_msg = self.api.check_health()
        self.show_api_error_screen(err_msg) if not ok else self.show_login_screen()
        self.deiconify()

    def _init_api(self, api_url=None):
        self.cfg = load_config()
        self.api = APIClient(api_url or self.cfg.get("api_base_url", "http://127.0.0.1:8080"))
        self.init_controllers()

    def style_tables(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=THEME["tree_bg"], foreground=THEME["tree_fg"], fieldbackground=THEME["tree_bg"], borderwidth=0, rowheight=36, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=THEME["tree_head_bg"], foreground=THEME["tree_head_fg"], relief="flat", borderwidth=0, font=("Segoe UI", 10, "bold"), padding=8)
        style.map("Treeview", background=[("selected", THEME["tree_selected_bg"])], foreground=[("selected", THEME["tree_selected_fg"])])

    def init_controllers(self):
        self.controllers = {
            "user": UserAPIController(self.api), "book": BookAPIController(self.api),
            "category": CategoryAPIController(self.api), "member": MemberAPIController(self.api),
            "borrow": BorrowAPIController(self.api),
            "fine": FineAPIController(self.api),
            "dashboard": DashboardAPIController(self.api), "report": ReportAPIController(self.api),
        }

    def setup_layout(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=THEME["bg_sidebar"], border_color=THEME["card_border"], border_width=1)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)

        logo_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_box.grid(row=0, column=0, padx=20, pady=(28, 24), sticky="w")
        ctk.CTkLabel(logo_box, text="LibMaster", font=ctk.CTkFont(size=22, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w")
        tag_box = ctk.CTkFrame(logo_box, fg_color=THEME["primary_subtle"], corner_radius=8)
        tag_box.pack(anchor="w", pady=(4, 0))
        ctk.CTkLabel(tag_box, text="RESTFUL API", font=ctk.CTkFont(size=9, weight="bold"), text_color=THEME["primary_glow"]).pack(padx=8, pady=2)

        self.nav_buttons = {}
        for row, (key, label, _, _) in enumerate((s for s in _VIEW_SPECS if s[1]), start=1):
            btn = ctk.CTkButton(
                self.sidebar, text=label, anchor="w", font=ctk.CTkFont(size=13, weight="bold"), height=44,
                corner_radius=RADIUS["pill"], fg_color="transparent", hover_color=THEME["card_inner"],
                text_color=THEME["text_secondary"], command=lambda k=key: self.show_page(k),
            )
            btn.grid(row=row, column=0, padx=14, pady=4, sticky="ew")
            self.nav_buttons[key] = btn

        footer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        footer.grid(row=11, column=0, padx=14, pady=20, sticky="ew")
        self.user_card = ctk.CTkFrame(footer, fg_color=THEME["card_inner"], corner_radius=RADIUS["card_sm"], border_color=THEME["card_border"], border_width=1)
        self.user_card.pack(fill="x")

        u_top = ctk.CTkFrame(self.user_card, fg_color="transparent")
        u_top.pack(fill="x", padx=10, pady=(8, 2))
        self.user_name_lbl = ctk.CTkLabel(u_top, text="", font=ctk.CTkFont(size=12, weight="bold"), text_color=THEME["text_primary"])
        self.user_name_lbl.pack(anchor="center")
        self.user_role_badge = ctk.CTkLabel(u_top, text="", font=ctk.CTkFont(size=10, weight="bold"))
        self.user_role_badge.pack(anchor="center", pady=(2, 0))

        self.change_pw_btn = ctk.CTkButton(
            self.user_card, text="Đổi Mật Khẩu", height=28, font=ctk.CTkFont(size=11), fg_color="transparent",
            hover_color=THEME["primary_subtle"], text_color=THEME["primary_glow"], corner_radius=RADIUS["pill"],
            command=self.open_change_password_dialog,
        )
        self.change_pw_btn.pack(fill="x", padx=10, pady=(4, 2))

        self.logout_btn = ctk.CTkButton(
            self.user_card, text="Đăng Xuất", height=28, font=ctk.CTkFont(size=11), fg_color="transparent",
            hover_color=THEME["accent_red_subtle"], text_color=THEME["accent_red"], corner_radius=RADIUS["pill"], command=self.logout,
        )
        self.logout_btn.pack(fill="x", padx=10, pady=(2, 8))

        self.main_container = ctk.CTkFrame(self, fg_color=THEME["bg_main"], corner_radius=0)
        self.main_container.grid(row=0, column=1, sticky="nsew")
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        self.error_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.build_error_screen()
        self.views = {k: cls(self.main_container, self, self.controllers[ctrl]) for k, _, cls, ctrl in _VIEW_SPECS}

    def build_error_screen(self):
        box = ctk.CTkFrame(self.error_frame, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["accent_red"], border_width=1, width=650)
        box.place(relx=0.5, rely=0.5, anchor="center")

        err_tag = ctk.CTkFrame(box, fg_color=THEME["accent_red_subtle"], corner_radius=RADIUS["pill"])
        err_tag.pack(pady=(30, 10))
        ctk.CTkLabel(err_tag, text="API CONNECTION FAILED", font=ctk.CTkFont(size=11, weight="bold"), text_color=THEME["accent_red"]).pack(padx=16, pady=5)
        ctk.CTkLabel(box, text="Không Thể Kết Nối Tới RESTful API", font=ctk.CTkFont(size=22, weight="bold"), text_color=THEME["text_primary"]).pack(pady=(0, 10))

        desc = f"Ứng dụng giao diện yêu cầu máy chủ RESTful API đang chạy.\nĐang kiểm tra kết nối tới: {self.api.base_url}"
        ctk.CTkLabel(box, text=desc, font=ctk.CTkFont(size=13), text_color=THEME["text_secondary"], justify="center").pack(padx=30, pady=(0, 15))

        self.err_detail_box = ctk.CTkTextbox(box, width=540, height=100, corner_radius=RADIUS["input"], fg_color=THEME["input_bg"], text_color=THEME["accent_red"])
        self.err_detail_box.pack(padx=20, pady=10)
        make_button(box, "Thử Kết Nối Lại", self.retry_connection, height=42, font_size=13).pack(pady=(15, 30))

    def _hide_views(self, **nav_cfg):
        for v in self.views.values():
            v.grid_remove()
        if nav_cfg:
            for b in self.nav_buttons.values():
                b.configure(**nav_cfg)

    def show_api_error_screen(self, err_msg=""):
        self._hide_views(state="disabled", fg_color="transparent")
        self.err_detail_box.configure(state="normal")
        self.err_detail_box.delete("1.0", "end")
        self.err_detail_box.insert("1.0", f"Chi tiết lỗi kết nối:\n{err_msg}\n\nVui lòng chạy máy chủ API bằng lệnh:\n  python app.py --server  (hoặc uvicorn backend.main:app --port 8080)")
        self.err_detail_box.configure(state="disabled")
        self.error_frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)

    def retry_connection(self):
        self._init_api()
        ok, err_msg = self.api.check_health()
        if not ok:
            self.show_api_error_screen(err_msg)
            messagebox.showerror("Kết nối thất bại", f"Vẫn chưa thể kết nối tới máy chủ API:\n{err_msg}")
            return

        self.error_frame.grid_remove()
        for b in self.nav_buttons.values():
            b.configure(state="normal")
        for key, _, _, ctrl_key in _VIEW_SPECS:
            if key in self.views:
                self.views[key].controller = self.controllers[ctrl_key]

        messagebox.showinfo("Thành công", "Đã kết nối thành công tới máy chủ RESTful API.")
        self.show_login_screen()

    def show_login_screen(self):
        self._hide_views(fg_color="transparent", text_color=THEME["text_secondary"])
        self.sidebar.grid_remove()
        self.main_container.grid(row=0, column=0, columnspan=2, sticky="nsew")
        if "login" in self.views:
            self.views["login"].grid(row=0, column=0, sticky="nsew")
            self.views["login"].load_data()

    def on_login_success(self, user):
        self.current_user = user
        self.user_name_lbl.configure(text=user.get("full_name") or user.get("username"))
        is_admin = user.get("role", "staff") == "admin"
        self.user_role_badge.configure(text="ADMIN" if is_admin else "NHÂN VIÊN", text_color=THEME["primary_glow"] if is_admin else THEME["text_secondary"])
        if "users" in self.nav_buttons:
            if is_admin:
                self.nav_buttons["users"].grid()
            else:
                self.nav_buttons["users"].grid_remove()

        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.main_container.grid(row=0, column=1, sticky="nsew")
        self.show_page("dashboard")
        self.refresh_all()

    def open_change_password_dialog(self):
        win = ctk.CTkToplevel(self)
        win.title("Đổi Mật Khẩu")
        win.geometry("380x310")
        win.resizable(False, False)
        win.configure(fg_color=THEME["bg_window"])
        win.grab_set()

        box = ctk.CTkFrame(win, fg_color="transparent")
        box.pack(fill="both", expand=True, padx=24, pady=18)

        entries = {}
        for key, label in [
            ("old", "Mật khẩu hiện tại"),
            ("new", "Mật khẩu mới"),
            ("confirm", "Xác nhận mật khẩu mới"),
        ]:
            ctk.CTkLabel(box, text=label, font=ctk.CTkFont(size=12, weight="bold"), text_color=THEME["text_secondary"]).pack(anchor="w", pady=(6, 2))
            e = ctk.CTkEntry(box, show="*", **INP_KW)
            e.pack(fill="x", pady=(0, 4))
            entries[key] = e

        def submit(_=None):
            old_pw, new_pw, confirm_pw = entries["old"].get(), entries["new"].get(), entries["confirm"].get()
            if not old_pw or not new_pw or not confirm_pw:
                messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ thông tin mật khẩu.", parent=win)
                return
            if new_pw != confirm_pw:
                messagebox.showerror("Lỗi", "Mật khẩu mới và xác nhận mật khẩu không khớp.", parent=win)
                return
            ok, msg = self.controllers["user"].change_password(old_pw, new_pw)
            if not ok:
                messagebox.showerror("Lỗi", msg, parent=win)
                return
            messagebox.showinfo("Thành công", msg, parent=win)
            win.destroy()

        entries["confirm"].bind("<Return>", submit)
        make_button(box, "Lưu Mật Khẩu", submit, height=38).pack(fill="x", pady=(14, 0))
        entries["old"].focus()

    def logout(self):
        if messagebox.askyesno("Đăng xuất", "Bạn có chắc chắn muốn đăng xuất khỏi hệ thống?"):
            self.api.clear_token()
            self.current_user = None
            self.show_login_screen()

    def show_page(self, name):
        if name == "users" and (not self.current_user or self.current_user.get("role") != "admin"):
            messagebox.showwarning("Từ chối truy cập", "Chỉ Quản trị viên (Admin) mới có quyền truy cập chức năng này.")
            return
        self._hide_views(fg_color="transparent", text_color=THEME["text_secondary"])
        if name in self.views:
            self.views[name].grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
            if name in self.nav_buttons:
                self.nav_buttons[name].configure(fg_color=THEME["primary"], text_color=THEME["text_white"])
            self.views[name].load_data()

    def refresh_stats(self):
        for key in ("dashboard", "reports"):
            if key in self.views:
                self.views[key].load_data()

    def refresh_all(self):
        for v in self.views.values():
            v.load_data()


if __name__ == "__main__":
    app = ModernLibraryApp()
    app.mainloop()
