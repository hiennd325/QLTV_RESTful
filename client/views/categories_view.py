import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME
from client.widgets import BaseViewMixin, CARD_OPTS, INP_KW, build_header, build_table_card, fill_tree, make_button, selected_row


class CategoriesView(BaseViewMixin, ctk.CTkFrame):
    _ctrl_key = "category"

    def setup_ui(self):
        _, self.c_search_var = build_header(self, "Quản Lý Thể Loại Sách", search=("Tìm theo ID, Tên thể loại...", lambda *_: self.load_data()))

        top = ctk.CTkFrame(self, **CARD_OPTS)
        top.pack(fill="x", pady=(0, 16))
        self.c_id_var, self.c_name_var = tk.StringVar(), tk.StringVar()

        ctk.CTkLabel(top, text="Tên thể loại:", font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=0, padx=(16, 8), pady=14, sticky="e")
        ctk.CTkEntry(top, textvariable=self.c_name_var, width=260, placeholder_text="Ví dụ: Khoa Học, Văn Học, ...", **INP_KW).grid(row=0, column=1, padx=6, pady=14)

        for idx, (text, w, variant, cmd, extra) in enumerate([
            ("Thêm Mới", 100, "primary", self.add_category, {}),
            ("Cập Nhật", 100, "orange", self.update_category, {}),
            ("Xóa", 80, "danger", self.delete_category, {}),
            ("Làm Mới", 90, "secondary", self.clear_form, {"font": ctk.CTkFont(size=12)}),
        ]):
            make_button(top, text, cmd, variant=variant, width=w, **extra).grid(row=0, column=idx + 2, padx=6)

        _, self.tree = build_table_card(self, [("id", "Mã", 80, "center"), ("name", "Tên Thể Loại", 400, "w"), ("book_count", "Số Lượng Đầu Sách", 160, "center")])
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        fill_tree(self.tree, [(c["id"], c["name"], c.get("book_count", 0)) for c in ctrl.get_categories(self.c_search_var.get().strip())])

    def on_select(self, _):
        v = selected_row(self.tree)
        if v:
            self.c_id_var.set(v[0])
            self.c_name_var.set(v[1])

    def clear_form(self):
        self.c_id_var.set("")
        self.c_name_var.set("")
        self.tree.selection_remove(*self.tree.selection())

    def _refresh(self):
        self.clear_form()
        self.load_data()
        books_view = getattr(self.app, "views", {}).get("books")
        if hasattr(books_view, "refresh_categories"):
            books_view.refresh_categories()
        self.app.refresh_stats()

    def add_category(self):
        ok, msg = self._ctrl().add_category(self.c_name_var.get())
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        self._refresh()

    def update_category(self):
        cat_id = self.c_id_var.get()
        if not cat_id:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn thể loại cần cập nhật từ danh sách.")
            return
        ok, msg = self._ctrl().update_category(cat_id, self.c_name_var.get())
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        self._refresh()

    def delete_category(self):
        cat_id = self.c_id_var.get()
        if not cat_id:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn thể loại cần xóa từ danh sách.")
            return
        if not messagebox.askyesno("Xác nhận", "Bạn có chắc muốn xóa thể loại này?"):
            return
        ok, msg = self._ctrl().delete_category(cat_id)
        if not ok:
            messagebox.showerror("Không thể xóa", msg)
            return
        self._refresh()
