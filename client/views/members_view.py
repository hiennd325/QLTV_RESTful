import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import BaseViewMixin, CARD_OPTS, INP_KW, build_header, build_table_card, build_treeview, fill_tree, make_button, resolve_ctrl, selected_row


class MembersView(BaseViewMixin, ctk.CTkFrame):
    _ctrl_key = "member"

    def setup_ui(self):
        _, self.m_search_var = build_header(self, "Quản Lý Bạn Đọc", search=("Tìm theo ID, Tên bạn đọc...", lambda *_: self.load_data()))

        top = ctk.CTkFrame(self, **CARD_OPTS)
        top.pack(fill="x", pady=(0, 16))
        self.m_name_var, self.m_email_var, self.m_phone_var = tk.StringVar(), tk.StringVar(), tk.StringVar()

        for i, (label, var, w) in enumerate([("Họ và tên:", self.m_name_var, 200), ("Email:", self.m_email_var, 220), ("Số ĐT:", self.m_phone_var, 150)]):
            ctk.CTkLabel(top, text=label, font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=i * 2, padx=10, pady=14, sticky="e")
            ctk.CTkEntry(top, textvariable=var, width=w, **INP_KW).grid(row=0, column=i * 2 + 1, padx=6, pady=14)

        for idx, (text, w, variant, cmd) in enumerate([
            ("Thêm Bạn Đọc", 110, "primary", self.add_member),
            ("Xóa Đã Chọn", 100, "danger", self.delete_member),
            ("Lịch Sử Mượn", 110, "cyan", self.view_member_history),
        ]):
            make_button(top, text, cmd, variant=variant, width=w).grid(row=0, column=idx + 6, padx=8)

        _, self.tree = build_table_card(self, [
            ("id", "Mã", 60, "center"), ("name", "Tên Độc Giả", 240, "w"), ("email", "Email", 280, "w"),
            ("phone", "Điện Thoại", 160, "w"), ("active", "Đang Mượn", 110, "center"),
        ])

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        fill_tree(self.tree, [(m["id"], m["name"], m["email"], m["phone"], m.get("active_borrows", 0)) for m in ctrl.get_members(self.m_search_var.get().strip())])

    def add_member(self):
        ok, msg = self._ctrl().add_member(self.m_name_var.get(), self.m_email_var.get(), self.m_phone_var.get())
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        for v in (self.m_name_var, self.m_email_var, self.m_phone_var):
            v.set("")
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

        win = ctk.CTkToplevel(self)
        win.title(f"Lịch Sử Mượn Trả — Độc Giả #{m_id}: {m_name}")
        win.geometry("700x420")
        win.grab_set()
        ctk.CTkLabel(win, text=f"Lịch Sử Mượn Trả: {m_name}", font=ctk.CTkFont(size=16, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=16, pady=12)

        tbl_f = ctk.CTkFrame(win, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"])
        tbl_f.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        tree_box, tree = build_treeview(tbl_f, [
            ("id", "Mã", 50, "center"), ("book", "Tên Sách", 200, "w"), ("borrow_date", "Ngày Mượn", 90, "center"),
            ("due_date", "Hạn Trả", 90, "center"), ("return_date", "Ngày Trả", 90, "center"),
            ("status", "Trạng Thái", 90, "center"), ("fine", "Phạt", 70, "center"),
        ])
        tree_box.pack(fill="both", expand=True, padx=10, pady=10)
        fill_tree(tree, [
            (h["id"], h["book_title"], h["borrow_date"], h["due_date"], h["return_date"] or "-", h["display_status"], f"{h.get('fine_amount', 0):,}đ")
            for h in borrow_ctrl.get_borrows_by_member(m_id)
        ])

    def delete_member(self):
        v = selected_row(self.tree, "Vui lòng chọn độc giả cần xóa.")
        if not v or not messagebox.askyesno("Xác nhận", "Xóa độc giả này?"):
            return
        ok, msg = self._ctrl().delete_member(v[0])
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        self.load_data()
        self.app.refresh_stats()
