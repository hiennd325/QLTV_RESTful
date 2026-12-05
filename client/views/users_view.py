import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import make_button, build_treeview


class UsersView(ctk.CTkFrame):
    def __init__(self, parent, app, controller=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.controller = controller or getattr(app, "controllers", {}).get("user")
        self.setup_ui()

    def setup_ui(self):
        card_opts = dict(fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(header, text="Quản Lý Người Dùng & Phân Quyền", font=ctk.CTkFont(size=22, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")

        search_box = ctk.CTkFrame(header, fg_color="transparent")
        search_box.pack(side="right")
        self.u_search_var = tk.StringVar()
        u_search = ctk.CTkEntry(
            search_box, placeholder_text="Tìm theo ID, Username, Họ tên...", textvariable=self.u_search_var,
            width=260, height=38, fg_color=THEME["input_bg"], border_color=THEME["input_border"],
            border_width=1, corner_radius=RADIUS["pill"], text_color=THEME["text_primary"], placeholder_text_color=THEME["text_muted"],
        )
        u_search.pack(side="left", padx=6)
        u_search.bind("<Return>", lambda _: self.load_data())
        make_button(search_box, "Tìm Kiếm", self.load_data, width=85, height=38).pack(side="left", padx=3)
        make_button(
            search_box, "Tất Cả", lambda: [self.u_search_var.set(""), self.load_data()],
            variant="secondary", width=70, height=38, font=ctk.CTkFont(size=12),
        ).pack(side="left", padx=3)

        top = ctk.CTkFrame(self, **card_opts)
        top.pack(fill="x", pady=(0, 16))

        self.u_id_var = tk.StringVar()
        self.u_username_var = tk.StringVar()
        self.u_password_var = tk.StringVar()
        self.u_fullname_var = tk.StringVar()
        self.u_role_var = tk.StringVar(value="staff")

        fields = [
            ("Tên đăng nhập:", "entry_username", self.u_username_var, 160, {}),
            ("Mật khẩu:", "entry_password", self.u_password_var, 160, {"show": "*", "placeholder_text": "Mật khẩu..."}),
            ("Họ và tên:", "entry_fullname", self.u_fullname_var, 200, {}),
        ]
        for idx, (lbl, attr, var, w, extra) in enumerate(fields):
            ctk.CTkLabel(top, text=lbl, font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=idx * 2, padx=(16, 6), pady=(12, 6), sticky="e")
            entry = ctk.CTkEntry(
                top, textvariable=var, width=w, height=36, fg_color=THEME["input_bg"],
                border_color=THEME["input_border"], border_width=1, corner_radius=RADIUS["input"], text_color=THEME["text_primary"], **extra,
            )
            entry.grid(row=0, column=idx * 2 + 1, padx=6, pady=(12, 6), sticky="w")
            setattr(self, attr, entry)

        ctk.CTkLabel(top, text="Quyền hạn:", font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=6, padx=(16, 6), pady=(12, 6), sticky="e")
        self.role_menu = ctk.CTkOptionMenu(
            top, values=["Admin (Quản trị)", "Nhân viên"], width=160, height=36, corner_radius=RADIUS["input"],
            fg_color=THEME["input_bg"], text_color=THEME["text_primary"],
            button_color=THEME["primary"], button_hover_color=THEME["primary_hover"], command=self._on_role_change,
        )
        self.role_menu.grid(row=0, column=7, padx=(6, 16), pady=(12, 6), sticky="w")
        self.role_menu.set("Nhân viên")

        btn_box = ctk.CTkFrame(top, fg_color="transparent")
        btn_box.grid(row=1, column=0, columnspan=8, padx=16, pady=(8, 14), sticky="w")
        make_button(btn_box, "Thêm Mới", self.add_user, width=100).pack(side="left", padx=4)
        make_button(btn_box, "Cập Nhật", self.update_user, variant="orange", width=100).pack(side="left", padx=4)
        make_button(btn_box, "Xóa", self.delete_user, variant="danger", width=80).pack(side="left", padx=4)
        self.btn_toggle_lock = make_button(btn_box, "Khóa / Mở Khóa", self.toggle_lock_user, variant="secondary", width=125, text_color=THEME["text_primary"])
        self.btn_toggle_lock.pack(side="left", padx=4)
        make_button(btn_box, "Làm Mới", self.clear_form, variant="secondary", width=90, font=ctk.CTkFont(size=12)).pack(side="left", padx=4)

        tbl_card = ctk.CTkFrame(self, **card_opts)
        tbl_card.pack(fill="both", expand=True)
        box, self.tree = build_treeview(
            tbl_card, ("id", "username", "fullname", "role", "status"),
            ["Mã", "Tên Đăng Nhập", "Họ Và Tên", "Quyền Hạn", "Trạng Thái"],
            [70, 180, 260, 150, 130], ["center", "w", "w", "center", "center"],
        )
        box.pack(fill="both", expand=True, padx=14, pady=14)
        self.tree.tag_configure("status_active", foreground="#16A34A")
        self.tree.tag_configure("status_locked", foreground="#DC2626")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def _get_ctrl(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("user")
        return self.controller

    def _current_uid(self):
        user = getattr(self.app, "current_user", None)
        return user.get("id") if user else None

    def _on_role_change(self, val):
        self.u_role_var.set("admin" if "Admin" in val else "staff")

    def load_data(self):
        ctrl = self._get_ctrl()
        if not ctrl or (hasattr(self.app, "db") and self.app.db.connection_error):
            return
        self.tree.delete(*self.tree.get_children())
        kw = self.u_search_var.get().strip() if hasattr(self, "u_search_var") else None
        for u in ctrl.get_users(kw):
            role_label = "Quản trị viên (Admin)" if u["role"] == "admin" else "Nhân viên"
            locked = bool(u.get("is_locked"))
            self.tree.insert(
                "", "end",
                values=(u["id"], u["username"], u["full_name"], role_label, "Đã khóa" if locked else "●"),
                tags=("status_locked" if locked else "status_active",),
            )

    def on_select(self, _):
        sel = self.tree.selection()
        if not sel:
            return
        v = self.tree.item(sel[0])["values"]
        self.u_id_var.set(v[0])
        self.u_username_var.set(v[1])
        self.entry_username.configure(state="disabled")
        self.u_fullname_var.set(v[2])
        self.u_password_var.set("")
        self.entry_password.configure(placeholder_text="Để trống nếu không đổi")

        is_admin = "Admin" in str(v[3])
        self.role_menu.set("Admin (Quản trị)" if is_admin else "Nhân viên")
        self.u_role_var.set("admin" if is_admin else "staff")
        self.btn_toggle_lock.configure(text="Mở Khóa Tài Khoản" if len(v) > 4 and str(v[4]) == "Đã khóa" else "Khóa Tài Khoản")

    def clear_form(self):
        for var in (self.u_id_var, self.u_username_var, self.u_password_var, self.u_fullname_var):
            var.set("")
        self.entry_username.configure(state="normal")
        self.entry_password.configure(placeholder_text="Mật khẩu...")
        self.role_menu.set("Nhân viên")
        self.u_role_var.set("staff")
        self.btn_toggle_lock.configure(text="Khóa / Mở Khóa")
        if self.tree.selection():
            self.tree.selection_remove(self.tree.selection())

    def add_user(self):
        ok, msg = self._get_ctrl().add_user(self.u_username_var.get(), self.u_password_var.get(), self.u_fullname_var.get(), self.u_role_var.get())
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.clear_form()
        self.load_data()

    def update_user(self):
        uid = self.u_id_var.get()
        if not uid:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn người dùng cần cập nhật từ danh sách.")
            return
        ok, msg = self._get_ctrl().update_user(
            uid, self.u_fullname_var.get(), self.u_role_var.get(), self.u_password_var.get() or None, current_user_id=self._current_uid(),
        )
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.clear_form()
        self.load_data()

    def delete_user(self):
        uid = self.u_id_var.get()
        if not uid:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn người dùng cần xóa từ danh sách.")
            return
        if not messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn xóa người dùng này?"):
            return
        ok, msg = self._get_ctrl().delete_user(uid, current_user_id=self._current_uid())
        if not ok:
            messagebox.showerror("Không thể xóa", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.clear_form()
        self.load_data()

    def toggle_lock_user(self):
        uid = self.u_id_var.get()
        if not uid:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn người dùng cần khóa/mở khóa từ danh sách.")
            return
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0])["values"]
        is_locked = len(vals) > 4 and str(vals[4]) == "Đã khóa"
        action_word = "mở khóa" if is_locked else "khóa"
        if not messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn {action_word} tài khoản '{self.u_username_var.get()}'?"):
            return
        ok, msg = self._get_ctrl().toggle_user_lock(uid, not is_locked)
        if not ok:
            messagebox.showerror("Thao tác thất bại", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.clear_form()
        self.load_data()
