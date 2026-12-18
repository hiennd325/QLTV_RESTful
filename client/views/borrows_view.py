from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME
from client.widgets import BaseViewMixin, CARD_OPTS, INP_KW, build_header, build_table_card, fill_tree, make_button, resolve_ctrl, selected_row


class BorrowsView(BaseViewMixin, ctk.CTkFrame):
    _ctrl_key = "borrow"

    def setup_ui(self):
        _, self.br_search_var = build_header(self, "Giao Dịch Mượn & Trả Sách", search=("Tìm theo ID, Tên độc giả, Tên sách...", lambda *_: self.load_data()))

        top = ctk.CTkFrame(self, **CARD_OPTS)
        top.pack(fill="x", pady=(0, 16))
        lbl_kw = {"font": ctk.CTkFont(size=12), "text_color": THEME["text_secondary"]}

        combo_kw = {"button_color": THEME["primary"], "button_hover_color": THEME["primary_hover"], **INP_KW}
        for col, (lbl, attr, w) in enumerate([("Độc Giả:", "borrow_mem_id", 200), ("Sách:", "borrow_book_id", 240)]):
            ctk.CTkLabel(top, text=lbl, **lbl_kw).grid(row=0, column=col * 2, padx=(16 if col == 0 else 10, 6), pady=(12, 6), sticky="e")
            cb = ctk.CTkComboBox(top, values=[], width=w, **combo_kw)
            cb.set("")
            cb.grid(row=0, column=col * 2 + 1, padx=6, pady=(12, 6), sticky="w")
            setattr(self, attr, cb)

        ctk.CTkLabel(top, text="Thời hạn:", **lbl_kw).grid(row=0, column=4, padx=(10, 6), pady=(12, 6), sticky="e")
        self.borrow_days = ctk.CTkComboBox(top, values=["7 ngày", "14 ngày", "30 ngày"], width=110, **combo_kw)
        self.borrow_days.set("14 ngày")
        self.borrow_days.grid(row=0, column=5, padx=(6, 16), pady=(12, 6), sticky="w")

        btn_box = ctk.CTkFrame(top, fg_color="transparent")
        btn_box.grid(row=1, column=0, columnspan=6, padx=16, pady=(8, 14), sticky="w")
        for text, variant, cmd in [
            ("Xác Nhận Mượn", "primary", self.do_borrow),
            ("Trả Sách Đã Chọn", "cyan", self.do_return),
            ("Gia Hạn (+7 Ngày)", "orange", self.do_renew),
        ]:
            make_button(btn_box, text, cmd, variant=variant).pack(side="left", padx=4)

        _, self.tree = build_table_card(self, [
            ("id", "Mã", 50, "center"), ("member", "Độc Giả", 170, "w"), ("book", "Tên Sách", 220, "w"),
            ("borrow_date", "Ngày Mượn", 95, "center"), ("due_date", "Hạn Trả", 95, "center"),
            ("return_date", "Ngày Trả", 95, "center"), ("status", "Trạng Thái", 100, "center"),
            ("renew", "Gia Hạn", 70, "center"), ("fine", "Tiền Phạt", 90, "center"),
        ])

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        fill_tree(self.tree, [
            (r["id"], r["member_name"], r["book_title"], r["borrow_date"], r["due_date"],
             r["return_date"] or "-", r["display_status"], f"{r.get('renew_count', 0)}/2", f"{r['fine_amount']:,}đ")
            for r in ctrl.get_borrows(self.br_search_var.get().strip())
        ])
        if m_ctrl := resolve_ctrl(self.app, "member"):
            self.borrow_mem_id.configure(values=[f"{m['id']} - {m['name']}" for m in m_ctrl.get_members()])
        if b_ctrl := resolve_ctrl(self.app, "book"):
            self.borrow_book_id.configure(values=[f"{b['id']} - {b['title']} (Còn {b['available']})" for b in b_ctrl.get_books()])

    def _reload_related(self, *view_keys, stats=False):
        self.load_data()
        for k in view_keys:
            if k in self.app.views:
                self.app.views[k].load_data()
        if stats:
            self.app.refresh_stats()

    def do_renew(self):
        v = selected_row(self.tree, "Vui lòng chọn phiếu mượn cần gia hạn.")
        if not v or not messagebox.askyesno("Gia hạn", f"Gia hạn thêm 7 ngày cho phiếu mượn #{v[0]}?"):
            return
        ok, msg = self._ctrl().renew_book(v[0], days=7)
        if not ok:
            messagebox.showerror("Lỗi gia hạn", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self._reload_related("fines")

    def do_borrow(self):
        mem_id = self.borrow_mem_id.get().split("-", 1)[0].strip()
        book_id = self.borrow_book_id.get().split("-", 1)[0].strip()
        ok, msg = self._ctrl().borrow_book(mem_id, book_id, self.borrow_days.get())
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self._reload_related("books", stats=True)

    def do_return(self):
        v = selected_row(self.tree, "Vui lòng chọn giao dịch cần trả.")
        if not v or not messagebox.askyesno("Xác nhận trả sách", f"Xác nhận trả sách cho phiếu mượn #{v[0]} ({v[2]})?"):
            return
        ok, msg = self._ctrl().return_book(v[0])
        if not ok:
            messagebox.showinfo("Thông báo", msg)
            return
        messagebox.showinfo("Hoàn tất", msg)
        self._reload_related("books", "fines", stats=True)
