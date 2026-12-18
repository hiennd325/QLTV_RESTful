import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME
from client.widgets import BaseViewMixin, CARD_OPTS, INP_KW, build_header, build_table_card, fill_tree, make_button, resolve_ctrl, selected_row, show_table_dialog


class MembersView(BaseViewMixin, ctk.CTkFrame):
    _ctrl_key = "member"

    def setup_ui(self):
        _, self.m_search_var = build_header(self, "Quản Lý Bạn Đọc", search=("Tìm theo ID, Tên bạn đọc...", lambda *_: self.load_data()))

        top = ctk.CTkFrame(self, **CARD_OPTS)
        top.pack(fill="x", pady=(0, 16))
        self.m_id_var, self.m_name_var, self.m_email_var, self.m_phone_var = tk.StringVar(), tk.StringVar(), tk.StringVar(), tk.StringVar()

        for i, (label, var, w) in enumerate([("Họ và tên:", self.m_name_var, 200), ("Email:", self.m_email_var, 220), ("Số ĐT:", self.m_phone_var, 150)]):
            ctk.CTkLabel(top, text=label, font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=i * 2, padx=(16 if i == 0 else 10, 6), pady=(12, 6), sticky="e")
            ctk.CTkEntry(top, textvariable=var, width=w, **INP_KW).grid(row=0, column=i * 2 + 1, padx=6, pady=(12, 6), sticky="w")

        btn_box = ctk.CTkFrame(top, fg_color="transparent")
        btn_box.grid(row=1, column=0, columnspan=6, padx=16, pady=(8, 14), sticky="w")
        for text, w, variant, cmd in [
            ("Thêm Mới", 100, "primary", self.add_member),
            ("Cập Nhật", 100, "orange", self.update_member),
            ("Xóa", 80, "danger", self.delete_member),
            ("Lịch Sử Mượn", 110, "cyan", self.view_member_history),
            ("Làm Mới", 90, "secondary", self.clear_form),
        ]:
            make_button(btn_box, text, cmd, variant=variant, width=w).pack(side="left", padx=4)

        self._members_by_id = {}
        _, self.tree = build_table_card(self, [
            ("id", "Mã", 60, "center"), ("name", "Tên Độc Giả", 240, "w"), ("email", "Email", 280, "w"),
            ("phone", "Điện Thoại", 160, "w"), ("active", "Đang Mượn", 110, "center"),
        ])
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        members = ctrl.get_members(self.m_search_var.get().strip())
        self._members_by_id = {str(m["id"]): m for m in members}
        fill_tree(self.tree, [(m["id"], m["name"], m["email"], m["phone"], m.get("active_borrows", 0)) for m in members])

    def on_select(self, _):
        v = selected_row(self.tree)
        if not v:
            return
        m = self._members_by_id.get(str(v[0]))
        self.m_id_var.set(v[0])
        self.m_name_var.set(m["name"] if m else v[1])
        self.m_email_var.set((m["email"] or "") if m else v[2])
        self.m_phone_var.set((m["phone"] or "") if m else v[3])

    def clear_form(self):
        for v in (self.m_id_var, self.m_name_var, self.m_email_var, self.m_phone_var):
            v.set("")
        self.tree.selection_remove(*self.tree.selection())

    def add_member(self):
        ok, msg = self._ctrl().add_member(self.m_name_var.get(), self.m_email_var.get(), self.m_phone_var.get())
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        self.clear_form()
        self.load_data()
        self.app.refresh_stats()

    def update_member(self):
        m_id = self.m_id_var.get().strip()
        if not m_id:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn độc giả cần cập nhật.")
            return
        ok, msg = self._ctrl().update_member(m_id, self.m_name_var.get(), self.m_email_var.get(), self.m_phone_var.get())
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.clear_form()
        self.load_data()
        self.app.refresh_stats()

    def view_member_history(self):
        v = selected_row(self.tree, "Vui lòng chọn độc giả cần xem lịch sử.")
        if not v:
            return
        m_id, m_name = v[:2]
        borrow_ctrl = resolve_ctrl(self.app, "borrow")
        if not borrow_ctrl:
            return

        show_table_dialog(
            self,
            f"Lịch Sử Mượn Trả — Độc Giả #{m_id}: {m_name}",
            [
                ("id", "Mã", 50, "center"), ("book", "Tên Sách", 200, "w"), ("borrow_date", "Ngày Mượn", 90, "center"),
                ("due_date", "Hạn Trả", 90, "center"), ("return_date", "Ngày Trả", 90, "center"),
                ("status", "Trạng Thái", 90, "center"), ("fine", "Phạt", 70, "center"),
            ],
            [
                (h["id"], h["book_title"], h["borrow_date"], h["due_date"], h["return_date"] or "-", h["display_status"], f"{h.get('fine_amount', 0):,}đ")
                for h in borrow_ctrl.get_borrows_by_member(m_id)
            ],
            geometry="700x420",
            header=f"Lịch Sử Mượn Trả: {m_name}",
        )

    def delete_member(self):
        v = selected_row(self.tree, "Vui lòng chọn độc giả cần xóa.")
        if not v or not messagebox.askyesno("Xác nhận", "Xóa độc giả này?"):
            return
        ok, msg = self._ctrl().delete_member(v[0])
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        self.clear_form()
        self.load_data()
        self.app.refresh_stats()
