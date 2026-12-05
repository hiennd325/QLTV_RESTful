import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import make_button, build_treeview


class MembersView(ctk.CTkFrame):
    def __init__(self, parent, app, controller=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.controller = controller or getattr(app, "controllers", {}).get("member")
        self.setup_ui()

    def _ctrl(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("member")
        return self.controller

    def setup_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(header, text="Quản Lý Bạn Đọc", font=ctk.CTkFont(size=22, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")

        search_box = ctk.CTkFrame(header, fg_color="transparent")
        search_box.pack(side="right")
        self.m_search_var = tk.StringVar()
        search_entry = ctk.CTkEntry(
            search_box, placeholder_text="Tìm theo ID, Tên bạn đọc...", textvariable=self.m_search_var,
            width=260, height=38, fg_color=THEME["input_bg"], border_color=THEME["input_border"], border_width=1,
            corner_radius=RADIUS["pill"], text_color=THEME["text_primary"], placeholder_text_color=THEME["text_muted"],
        )
        search_entry.pack(side="left", padx=6)
        search_entry.bind("<Return>", lambda _: self.load_data())
        make_button(search_box, "Tìm Kiếm", self.load_data, width=85, height=38).pack(side="left", padx=3)
        make_button(search_box, "Tất Cả", lambda: [self.m_search_var.set(""), self.load_data()], variant="secondary", width=70, height=38, font=ctk.CTkFont(size=12)).pack(side="left", padx=3)

        top = ctk.CTkFrame(self, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1)
        top.pack(fill="x", pady=(0, 16))
        self.m_name_var, self.m_email_var, self.m_phone_var = tk.StringVar(), tk.StringVar(), tk.StringVar()

        for i, (label, var, w) in enumerate([("Họ và tên:", self.m_name_var, 200), ("Email:", self.m_email_var, 220), ("Số ĐT:", self.m_phone_var, 150)]):
            ctk.CTkLabel(top, text=label, font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=i * 2, padx=10, pady=14, sticky="e")
            ctk.CTkEntry(
                top, textvariable=var, width=w, height=36,
                fg_color=THEME["input_bg"], border_color=THEME["input_border"], border_width=1,
                corner_radius=RADIUS["input"], text_color=THEME["text_primary"],
            ).grid(row=0, column=i * 2 + 1, padx=6, pady=14)

        for idx, (text, w, variant, cmd) in enumerate([
            ("Thêm Bạn Đọc", 110, "primary", self.add_member),
            ("Xóa Đã Chọn", 100, "danger", self.delete_member),
            ("Lịch Sử Mượn", 110, "cyan", self.view_member_history),
        ]):
            make_button(top, text, cmd, variant=variant, width=w).grid(row=0, column=idx + 6, padx=8)

        tbl_card = ctk.CTkFrame(self, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1)
        tbl_card.pack(fill="both", expand=True)
        tree_box, self.tree = build_treeview(
            tbl_card, ("id", "name", "email", "phone", "active"),
            headings=["Mã", "Tên Độc Giả", "Email", "Điện Thoại", "Đang Mượn"],
            widths=[60, 240, 280, 160, 110], anchors=["center", "w", "w", "w", "center"],
        )
        tree_box.pack(fill="both", expand=True, padx=14, pady=14)

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl or (hasattr(self.app, "db") and self.app.db.connection_error):
            return
        self.tree.delete(*self.tree.get_children())
        kw = self.m_search_var.get().strip() if hasattr(self, "m_search_var") else None
        for m in ctrl.get_members(kw):
            self.tree.insert("", "end", values=(m["id"], m["name"], m["email"], m["phone"], m.get("active_borrows", 0)))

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
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn độc giả cần xem lịch sử.")
            return
        m_id, m_name = self.tree.item(sel[0])["values"][:2]
        borrow_ctrl = getattr(self.app, "controllers", {}).get("borrow")
        if not borrow_ctrl:
            return

        win = ctk.CTkToplevel(self)
        win.title(f"Lịch Sử Mượn Trả — Độc Giả #{m_id}: {m_name}")
        win.geometry("700x420")
        win.grab_set()
        ctk.CTkLabel(win, text=f"Lịch Sử Mượn Trả: {m_name}", font=ctk.CTkFont(size=16, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=16, pady=12)

        tbl_f = ctk.CTkFrame(win, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"])
        tbl_f.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        tree_box, tree = build_treeview(
            tbl_f, ("id", "book", "borrow_date", "due_date", "return_date", "status", "fine"),
            headings=["Mã", "Tên Sách", "Ngày Mượn", "Hạn Trả", "Ngày Trả", "Trạng Thái", "Phạt"],
            widths=[50, 200, 90, 90, 90, 90, 70],
            anchors=["center", "w", "center", "center", "center", "center", "center"],
        )
        tree_box.pack(fill="both", expand=True, padx=10, pady=10)
        for h in borrow_ctrl.get_borrows_by_member(m_id):
            tree.insert("", "end", values=(h["id"], h["book_title"], h["borrow_date"], h["due_date"], h["return_date"] or "-", h["display_status"], f"{h.get('fine_amount', 0):,}đ"))

    def delete_member(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn độc giả cần xóa.")
            return
        if not messagebox.askyesno("Xác nhận", "Xóa độc giả này?"):
            return
        ok, msg = self._ctrl().delete_member(self.tree.item(sel[0])["values"][0])
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        self.load_data()
        self.app.refresh_stats()
