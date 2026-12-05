import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import make_button, build_treeview


class CategoriesView(ctk.CTkFrame):
    def __init__(self, parent, app, controller=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.controller = controller or getattr(app, "controllers", {}).get("category")
        self.setup_ui()

    def _ctrl(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("category")
        return self.controller

    def setup_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(header, text="Quản Lý Thể Loại Sách", font=ctk.CTkFont(size=22, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")

        search_box = ctk.CTkFrame(header, fg_color="transparent")
        search_box.pack(side="right")
        self.c_search_var = tk.StringVar()
        search_entry = ctk.CTkEntry(
            search_box, placeholder_text="Tìm theo ID, Tên thể loại...", textvariable=self.c_search_var,
            width=260, height=38, fg_color=THEME["input_bg"], border_color=THEME["input_border"], border_width=1,
            corner_radius=RADIUS["pill"], text_color=THEME["text_primary"], placeholder_text_color=THEME["text_muted"],
        )
        search_entry.pack(side="left", padx=6)
        search_entry.bind("<Return>", lambda _: self.load_data())
        make_button(search_box, "Tìm Kiếm", self.load_data, width=85, height=38).pack(side="left", padx=3)
        make_button(search_box, "Tất Cả", lambda: [self.c_search_var.set(""), self.load_data()], variant="secondary", width=70, height=38, font=ctk.CTkFont(size=12)).pack(side="left", padx=3)

        top = ctk.CTkFrame(self, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1)
        top.pack(fill="x", pady=(0, 16))
        self.c_id_var, self.c_name_var = tk.StringVar(), tk.StringVar()

        ctk.CTkLabel(top, text="Tên thể loại:", font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=0, padx=(16, 8), pady=14, sticky="e")
        ctk.CTkEntry(
            top, textvariable=self.c_name_var, width=260, height=36,
            fg_color=THEME["input_bg"], border_color=THEME["input_border"], border_width=1,
            corner_radius=RADIUS["input"], text_color=THEME["text_primary"], placeholder_text="Ví dụ: Khoa Học, Văn Học, ...",
        ).grid(row=0, column=1, padx=6, pady=14)

        for idx, (text, w, variant, cmd, extra) in enumerate([
            ("Thêm Mới", 100, "primary", self.add_category, {}),
            ("Cập Nhật", 100, "orange", self.update_category, {}),
            ("Xóa", 80, "danger", self.delete_category, {}),
            ("Làm Mới", 90, "secondary", self.clear_form, {"font": ctk.CTkFont(size=12)}),
        ]):
            make_button(top, text, cmd, variant=variant, width=w, **extra).grid(row=0, column=idx + 2, padx=6)

        tbl_card = ctk.CTkFrame(self, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1)
        tbl_card.pack(fill="both", expand=True)
        tree_box, self.tree = build_treeview(
            tbl_card, ("id", "name", "book_count"),
            headings=["Mã", "Tên Thể Loại", "Số Lượng Đầu Sách"],
            widths=[80, 400, 160], anchors=["center", "w", "center"],
        )
        tree_box.pack(fill="both", expand=True, padx=14, pady=14)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl or (hasattr(self.app, "db") and self.app.db.connection_error):
            return
        self.tree.delete(*self.tree.get_children())
        kw = self.c_search_var.get().strip() if hasattr(self, "c_search_var") else None
        for cat in ctrl.get_categories(kw):
            self.tree.insert("", "end", values=(cat["id"], cat["name"], cat.get("book_count", 0)))

    def on_select(self, _):
        sel = self.tree.selection()
        if sel:
            v = self.tree.item(sel[0])["values"]
            self.c_id_var.set(v[0])
            self.c_name_var.set(v[1])

    def clear_form(self):
        self.c_id_var.set("")
        self.c_name_var.set("")
        if self.tree.selection():
            self.tree.selection_remove(self.tree.selection())

    def add_category(self):
        ok, msg = self._ctrl().add_category(self.c_name_var.get())
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        self.clear_form()
        self.load_data()
        self._notify_changes()

    def update_category(self):
        cat_id = self.c_id_var.get()
        if not cat_id:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn thể loại cần cập nhật từ danh sách.")
            return
        ok, msg = self._ctrl().update_category(cat_id, self.c_name_var.get())
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        self.clear_form()
        self.load_data()
        self._notify_changes()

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
        self.clear_form()
        self.load_data()
        self._notify_changes()

    def _notify_changes(self):
        books_view = getattr(self.app, "views", {}).get("books")
        if hasattr(books_view, "refresh_categories"):
            books_view.refresh_categories()
        if hasattr(self.app, "refresh_stats"):
            self.app.refresh_stats()
