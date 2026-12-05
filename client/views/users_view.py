import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import BaseViewMixin, CARD_OPTS, INP_KW, build_header, build_table_card, fill_tree, make_button, selected_row


class UsersView(BaseViewMixin, ctk.CTkFrame):
    _ctrl_key = "user"

    def setup_ui(self):
        _, self.u_search_var = build_header(self, "Quản Lý Người Dùng & Phân Quyền", search=("Tìm theo ID, Username, Họ tên...", lambda *_: self.load_data()))

        top = ctk.CTkFrame(self, **CARD_OPTS)
        top.pack(fill="x", pady=(0, 16))

        self.u_id_var, self.u_username_var, self.u_password_var, self.u_fullname_var = tk.StringVar(), tk.StringVar(), tk.StringVar(), tk.StringVar()

        for idx, (lbl, attr, var, w, extra) in enumerate([
            ("Tên đăng nhập:", "entry_username", self.u_username_var, 160, {}),
            ("Mật khẩu:", "entry_password", self.u_password_var, 160, {"show": "*", "placeholder_text": "Mật khẩu..."}),
            ("Họ và tên:", "entry_fullname", self.u_fullname_var, 200, {}),
        ]):
            ctk.CTkLabel(top, text=lbl, font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=idx * 2, padx=(16, 6), pady=(12, 6), sticky="e")
            entry = ctk.CTkEntry(top, textvariable=var, width=w, **INP_KW, **extra)
            entry.grid(row=0, column=idx * 2 + 1, padx=6, pady=(12, 6), sticky="w")
            setattr(self, attr, entry)

        ctk.CTkLabel(top, text="Quyền hạn:", font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=6, padx=(16, 6), pady=(12, 6), sticky="e")
        self.role_menu = ctk.CTkOptionMenu(
            top, values=["Admin (Quản trị)", "Nhân viên"], width=160, height=36, corner_radius=RADIUS["input"],
            fg_color=THEME["input_bg"], text_color=THEME["text_primary"],
            button_color=THEME["primary"], button_hover_color=THEME["primary_hover"],
        )
        self.role_menu.grid(row=0, column=7, padx=(6, 16), pady=(12, 6), sticky="w")
        self.role_menu.set("Nhân viên")

        btn_box = ctk.CTkFrame(top, fg_color="transparent")
        btn_box.grid(row=1, column=0, columnspan=8, padx=16, pady=(8, 14), sticky="w")
        for text, cmd, var, w, extra in [
            ("Thêm Mới", self.add_user, "primary", 100, {}),
            ("Cập Nhật", self.update_user, "orange", 100, {}),
            ("Xóa", self.delete_user, "danger", 80, {}),
            ("Khóa / Mở Khóa", self.toggle_lock_user, "secondary", 125, {"text_color": THEME["text_primary"]}),
            ("Làm Mới", self.clear_form, "secondary", 90, {"font": ctk.CTkFont(size=12)}),
        ]:
            btn = make_button(btn_box, text, cmd, variant=var, width=w, **extra)
            btn.pack(side="left", padx=4)
            if text == "Khóa / Mở Khóa":
                self.btn_toggle_lock = btn

        _, self.tree = build_table_card(self, [
            ("id", "Mã", 70, "center"), ("username", "Tên Đăng Nhập", 180, "w"), ("fullname", "Họ Và Tên", 260, "w"),
            ("role", "Quyền Hạn", 150, "center"), ("status", "Trạng Thái", 130, "center"),
        ])
        self.tree.tag_configure("status_active", foreground="#16A34A")
        self.tree.tag_configure("status_locked", foreground="#DC2626")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def _role(self):
        return "admin" if "Admin" in self.role_menu.get() else "staff"

    def _require_uid(self, action):
        uid = self.u_id_var.get()
        if not uid:
            messagebox.showwarning("Chọn mục", f"Vui lòng chọn người dùng cần {action} từ danh sách.")
        return uid

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        rows = [
            (u["id"], u["username"], u["full_name"], "Quản trị viên (Admin)" if u["role"] == "admin" else "Nhân viên", "Đã khóa" if u.get("is_locked") else "●")
            for u in ctrl.get_users(self.u_search_var.get().strip())
        ]
        fill_tree(self.tree, rows, tags_fn=lambda r: ("status_locked" if r[4] == "Đã khóa" else "status_active",))

    def on_select(self, _):
        v = selected_row(self.tree)
        if not v:
            return
        self.u_id_var.set(v[0])
        self.u_username_var.set(v[1])
        self.entry_username.configure(state="disabled")
        self.u_fullname_var.set(v[2])
        self.u_password_var.set("")
        self.entry_password.configure(placeholder_text="Để trống nếu không đổi")
        self.role_menu.set("Admin (Quản trị)" if "Admin" in str(v[3]) else "Nhân viên")
        self.btn_toggle_lock.configure(text="Mở Khóa Tài Khoản" if str(v[4]) == "Đã khóa" else "Khóa Tài Khoản")

    def clear_form(self):
        for var in (self.u_id_var, self.u_username_var, self.u_password_var, self.u_fullname_var):
            var.set("")
        self.entry_username.configure(state="normal")
        self.entry_password.configure(placeholder_text="Mật khẩu...")
        self.role_menu.set("Nhân viên")
        self.btn_toggle_lock.configure(text="Khóa / Mở Khóa")
        self.tree.selection_remove(*self.tree.selection())

    def _finish(self, ok, msg, err_title="Lỗi", error=False):
        if not ok:
            (messagebox.showerror if error else messagebox.showwarning)(err_title, msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.clear_form()
        self.load_data()

    def add_user(self):
        ok, msg = self._ctrl().add_user(self.u_username_var.get(), self.u_password_var.get(), self.u_fullname_var.get(), self._role())
        self._finish(ok, msg)

    def update_user(self):
        uid = self._require_uid("cập nhật")
        if not uid:
            return
        ok, msg = self._ctrl().update_user(uid, self.u_fullname_var.get(), self._role(), self.u_password_var.get() or None)
        self._finish(ok, msg)

    def delete_user(self):
        uid = self._require_uid("xóa")
        if not uid or not messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn xóa người dùng này?"):
            return
        ok, msg = self._ctrl().delete_user(uid)
        self._finish(ok, msg, "Không thể xóa", error=True)

    def toggle_lock_user(self):
        uid = self._require_uid("khóa/mở khóa")
        vals = selected_row(self.tree) if uid else None
        if not vals:
            return
        is_locked = str(vals[4]) == "Đã khóa"
        if not messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn {'mở khóa' if is_locked else 'khóa'} tài khoản '{self.u_username_var.get()}'?"):
            return
        ok, msg = self._ctrl().toggle_user_lock(uid, not is_locked)
        self._finish(ok, msg, "Thao tác thất bại", error=True)
