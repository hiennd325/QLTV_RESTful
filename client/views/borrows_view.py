import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import make_button, build_treeview


class BorrowsView(ctk.CTkFrame):
    def __init__(self, parent, app, controller=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.controller = controller or getattr(app, "controllers", {}).get("borrow")
        self.setup_ui()

    def _ctrl(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("borrow")
        return self.controller

    def setup_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(header, text="Giao Dịch Mượn & Trả Sách", font=ctk.CTkFont(size=22, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")

        search_box = ctk.CTkFrame(header, fg_color="transparent")
        search_box.pack(side="right")
        self.br_search_var = tk.StringVar()
        search_entry = ctk.CTkEntry(
            search_box, placeholder_text="Tìm theo ID, Tên độc giả, Tên sách...", textvariable=self.br_search_var,
            width=280, height=38, fg_color=THEME["input_bg"], border_color=THEME["input_border"], border_width=1,
            corner_radius=RADIUS["pill"], text_color=THEME["text_primary"], placeholder_text_color=THEME["text_muted"],
        )
        search_entry.pack(side="left", padx=6)
        search_entry.bind("<Return>", lambda _: self.load_data())
        make_button(search_box, "Tìm Kiếm", self.load_data, width=85, height=38).pack(side="left", padx=3)
        make_button(search_box, "Tất Cả", lambda: [self.br_search_var.set(""), self.load_data()], variant="secondary", width=70, height=38, font=ctk.CTkFont(size=12)).pack(side="left", padx=3)

        top = ctk.CTkFrame(self, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1)
        top.pack(fill="x", pady=(0, 16))

        inp_kw = {"height": 36, "fg_color": THEME["input_bg"], "border_color": THEME["input_border"], "border_width": 1, "corner_radius": RADIUS["input"], "text_color": THEME["text_primary"]}
        lbl_kw = {"font": ctk.CTkFont(size=12), "text_color": THEME["text_secondary"]}

        ctk.CTkLabel(top, text="Mã Độc Giả:", **lbl_kw).grid(row=0, column=0, padx=10, pady=14, sticky="e")
        self.borrow_mem_id = ctk.CTkEntry(top, width=90, **inp_kw)
        self.borrow_mem_id.grid(row=0, column=1, padx=6, pady=14)

        ctk.CTkLabel(top, text="Mã Sách:", **lbl_kw).grid(row=0, column=2, padx=10, pady=14, sticky="e")
        self.borrow_book_id = ctk.CTkEntry(top, width=90, **inp_kw)
        self.borrow_book_id.grid(row=0, column=3, padx=6, pady=14)

        ctk.CTkLabel(top, text="Thời hạn:", **lbl_kw).grid(row=0, column=4, padx=10, pady=14, sticky="e")
        self.borrow_days = ctk.CTkComboBox(
            top, values=["7 ngày", "14 ngày", "30 ngày"], width=110,
            button_color=THEME["primary"], button_hover_color=THEME["primary_hover"], **inp_kw,
        )
        self.borrow_days.set("14 ngày")
        self.borrow_days.grid(row=0, column=5, padx=6, pady=14)

        for idx, (text, variant, cmd, px) in enumerate([
            ("Xác Nhận Mượn", "primary", self.do_borrow, 10),
            ("Trả Sách Đã Chọn", "cyan", self.do_return, 6),
            ("Gia Hạn (+7 Ngày)", "orange", self.do_renew, 6),
        ]):
            make_button(top, text, cmd, variant=variant).grid(row=0, column=idx + 6, padx=px)

        tbl_card = ctk.CTkFrame(self, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1)
        tbl_card.pack(fill="both", expand=True)
        tree_box, self.tree = build_treeview(
            tbl_card, ("id", "member", "book", "borrow_date", "due_date", "return_date", "status", "renew", "fine"),
            headings=["Mã", "Độc Giả", "Tên Sách", "Ngày Mượn", "Hạn Trả", "Ngày Trả", "Trạng Thái", "Gia Hạn", "Tiền Phạt"],
            widths=[50, 170, 220, 95, 95, 95, 100, 70, 90],
            anchors=["center", "w", "w", "center", "center", "center", "center", "center", "center"],
        )
        tree_box.pack(fill="both", expand=True, padx=14, pady=14)

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl or (hasattr(self.app, "db") and self.app.db.connection_error):
            return
        self.tree.delete(*self.tree.get_children())
        kw = self.br_search_var.get().strip() if hasattr(self, "br_search_var") else None
        for r in ctrl.get_borrows(kw):
            self.tree.insert("", "end", values=(
                r["id"], r["member_name"], r["book_title"], r["borrow_date"], r["due_date"],
                r["return_date"] or "-", r["display_status"], f"{r.get('renew_count', 0)}/2", f"{r['fine_amount']:,}đ",
            ))

    def do_renew(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn phiếu mượn cần gia hạn.")
            return
        b_id = self.tree.item(sel[0])["values"][0]
        if not messagebox.askyesno("Gia hạn", f"Gia hạn thêm 7 ngày cho phiếu mượn #{b_id}?"):
            return
        ok, msg = self._ctrl().renew_book(b_id, days=7)
        if not ok:
            messagebox.showerror("Lỗi gia hạn", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.load_data()
        if "overdue" in self.app.views:
            self.app.views["overdue"].load_data()

    def do_borrow(self):
        ok, msg = self._ctrl().borrow_book(self.borrow_mem_id.get(), self.borrow_book_id.get(), self.borrow_days.get())
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.load_data()
        if "books" in self.app.views:
            self.app.views["books"].load_data()
        self.app.refresh_stats()

    def do_return(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn giao dịch cần trả.")
            return
        ok, msg = self._ctrl().return_book(self.tree.item(sel[0])["values"][0])
        if not ok:
            messagebox.showinfo("Thông báo", msg)
            return
        messagebox.showinfo("Hoàn tất", msg)
        self.load_data()
        for view_key in ("books", "overdue"):
            if view_key in self.app.views:
                self.app.views[view_key].load_data()
        self.app.refresh_stats()
