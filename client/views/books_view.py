import io
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image

from client.theme import THEME, RADIUS
from client.widgets import BaseViewMixin, CARD_OPTS, INP_KW, build_header, build_treeview, fill_tree, make_button, resolve_ctrl, selected_row


class BooksView(BaseViewMixin, ctk.CTkFrame):
    _ctrl_key = "book"

    def setup_ui(self):
        self.books_cache, self._cover_cache = {}, {}
        self.current_cover_url = self.selected_local_image = self._current_ctk_image = None
        _empty_pil = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
        self._empty_ctk_image = ctk.CTkImage(light_image=_empty_pil, dark_image=_empty_pil, size=(1, 1))

        _, self.b_search_var = build_header(self, "Quản Lý Kho Sách", pady=14, search=("Tìm theo ID, Tên sách, Tác giả...", lambda *_: self.load_data()))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=6)
        body.grid_columnconfigure(1, weight=4)
        body.grid_rowconfigure(0, weight=1)

        left_card = ctk.CTkFrame(body, **CARD_OPTS)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ctk.CTkLabel(left_card, text="Danh Sách Sách", font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=14, pady=(12, 6))

        tree_box, self.tree = build_treeview(left_card, [
            ("id", "ID", 45, "center"), ("title", "Tên Sách", 180, "w"), ("author", "Tác Giả", 120, "w"),
            ("cat", "Thể Loại", 100, "w"), ("total", "Tổng", 50, "center"), ("avail", "Sẵn", 50, "center"), ("cover", "Bìa", 45, "center"),
        ])
        tree_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        right_card = ctk.CTkScrollableFrame(body, **CARD_OPTS)
        right_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        ctk.CTkLabel(right_card, text="Chi Tiết & Thông Tin Sách", font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", pady=(4, 10))

        cover_box = ctk.CTkFrame(right_card, fg_color="transparent")
        cover_box.pack(fill="x", pady=(0, 12))
        self.cover_label = ctk.CTkLabel(
            cover_box, text="Chưa có ảnh bìa\n(Chọn sách hoặc bấm Chọn Ảnh)", width=160, height=200,
            fg_color=THEME["input_bg"], corner_radius=RADIUS["input"], text_color=THEME["text_muted"], font=ctk.CTkFont(size=12),
        )
        self.cover_label.pack(pady=(0, 8))
        cover_btns = ctk.CTkFrame(cover_box, fg_color="transparent")
        cover_btns.pack()
        make_button(cover_btns, "Chọn Ảnh", self.choose_cover_image, width=90, height=30, font_size=11).pack(side="left", padx=4)
        make_button(cover_btns, "Bỏ Ảnh", self.remove_cover_image, variant="secondary", width=80, height=30, font=ctk.CTkFont(size=11)).pack(side="left", padx=4)

        self.b_id_var, self.b_title_var = tk.StringVar(), tk.StringVar()
        self.b_author_var, self.b_cat_var, self.b_total_var = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")

        form = ctk.CTkFrame(right_card, fg_color="transparent")
        form.pack(fill="x", padx=6, pady=4)
        inp_kw = {**INP_KW, "height": 34}
        lbl_kw = {"font": ctk.CTkFont(size=12, weight="bold"), "text_color": THEME["text_secondary"]}

        for idx, (label, var, ph) in enumerate([("Tên sách:", self.b_title_var, "Nhập tên sách..."), ("Tác giả:", self.b_author_var, "Nhập tên tác giả...")]):
            ctk.CTkLabel(form, text=label, **lbl_kw).pack(anchor="w", pady=(4 if idx == 0 else 2, 2))
            ctk.CTkEntry(form, textvariable=var, placeholder_text=ph, **inp_kw).pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(form, text="Thể loại:", **lbl_kw).pack(anchor="w", pady=(2, 2))
        self.b_cat_combo = ctk.CTkComboBox(
            form, variable=self.b_cat_var, values=["(Chưa có thể loại)"], state="readonly",
            button_color=THEME["primary"], button_hover_color=THEME["primary_hover"], **inp_kw,
        )
        self.b_cat_combo.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(form, text="Số lượng:", **lbl_kw).pack(anchor="w", pady=(2, 2))
        ctk.CTkEntry(form, textvariable=self.b_total_var, **inp_kw).pack(fill="x", pady=(0, 14))

        btn_grid = ctk.CTkFrame(right_card, fg_color="transparent")
        btn_grid.pack(fill="x", pady=(0, 8))
        btn_grid.grid_columnconfigure((0, 1), weight=1)
        for text, variant, cmd, r, c, extra in [
            ("Thêm Mới", "primary", lambda: self._save_book(False), 0, 0, {}),
            ("Cập Nhật", "orange", lambda: self._save_book(True), 0, 1, {}),
            ("Xóa Sách", "danger", self.delete_book, 1, 0, {}),
            ("Làm Mới", "secondary", self.clear_form, 1, 1, {"font": ctk.CTkFont(size=12)}),
        ]:
            make_button(btn_grid, text, cmd, variant=variant, **extra).grid(row=r, column=c, padx=4, pady=4, sticky="ew")

        history_box = ctk.CTkFrame(right_card, fg_color="transparent")
        history_box.pack(fill="both", expand=True, pady=(10, 4))
        ctk.CTkLabel(history_box, text="Lịch Sử Mượn Của Sách Này:", font=ctk.CTkFont(size=12, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", pady=(0, 4))
        hist_box, self.history_tree = build_treeview(history_box, [
            ("member", "Độc Giả", 120, "w"), ("borrow_date", "Ngày Mượn", 80, "center"),
            ("return_date", "Ngày Trả", 80, "center"), ("status", "Trạng Thái", 80, "center"),
        ], height=4)
        hist_box.pack(fill="both", expand=True)

    def _reset_cover(self, text="Chưa có ảnh bìa\n(Chọn sách hoặc bấm Chọn Ảnh)"):
        self._current_ctk_image = None
        if hasattr(self.cover_label, "_label"):
            self.cover_label._label.configure(image="")
        self.cover_label.configure(image=self._empty_ctk_image, text=text)

    def choose_cover_image(self):
        fpath = filedialog.askopenfilename(title="Chọn ảnh bìa sách", filetypes=[("Hình ảnh", "*.png *.jpg *.jpeg *.webp *.gif"), ("Tất cả", "*.*")])
        if fpath:
            self.selected_local_image = fpath
            self.display_cover_image(fpath, is_local=True)

    def remove_cover_image(self):
        self.selected_local_image, self.current_cover_url = None, ""
        self.display_cover_image(None)

    def display_cover_image(self, img_source, is_local=False):
        if not img_source:
            self._reset_cover()
            return
        if not is_local and img_source in self._cover_cache:
            self._current_ctk_image = self._cover_cache[img_source]
            self.cover_label.configure(image=self._current_ctk_image, text="")
            return
        try:
            if is_local:
                pil_img = Image.open(img_source)
            else:
                r = self.app.api.request("GET", img_source if img_source.startswith("/") else f"/{img_source}")
                if r.status_code != 200:
                    self._reset_cover()
                    return
                pil_img = Image.open(io.BytesIO(r.content))
            pil_img.thumbnail((160, 200), Image.Resampling.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(pil_img.width, pil_img.height))
            self._current_ctk_image = ctk_img
            if not is_local:
                self._cover_cache[img_source] = ctk_img
            self.cover_label.configure(image=ctk_img, text="")
        except Exception:
            self._reset_cover("Lỗi hiển thị ảnh bìa")

    def refresh_categories(self):
        cat_ctrl = resolve_ctrl(self.app, "category")
        cats = cat_ctrl.get_category_names() if cat_ctrl else []
        if cats:
            self.b_cat_combo.configure(values=cats)
            if self.b_cat_var.get().strip() not in cats:
                self.b_cat_var.set(cats[0])
        else:
            self.b_cat_combo.configure(values=["(Chưa có thể loại)"])
            self.b_cat_combo.set("(Chưa có thể loại)")
            self.b_cat_var.set("")

    def load_data(self):
        self.refresh_categories()
        ctrl = self._ctrl()
        if not ctrl:
            return
        books = ctrl.get_books(self.b_search_var.get().strip())
        self.books_cache = {r["id"]: r.get("cover_image") for r in books}
        fill_tree(self.tree, [
            (r["id"], r["title"], r["author"], r["category"], r["total"], r["available"], "Có" if r.get("cover_image") else "-")
            for r in books
        ])

    def on_select(self, _):
        v = selected_row(self.tree)
        if not v:
            return
        b_id = int(v[0])
        self.b_id_var.set(str(b_id))
        self.b_title_var.set(v[1])
        self.b_author_var.set(v[2])
        self.b_cat_var.set(str(v[3]))
        self.b_total_var.set(v[4])
        self.selected_local_image = None
        self.current_cover_url = self.books_cache.get(b_id)
        self.display_cover_image(self.current_cover_url)
        self.load_book_history(b_id)

    def load_book_history(self, book_id):
        borrow_ctrl = resolve_ctrl(self.app, "borrow")
        rows = [(h["member_name"], h["borrow_date"], h["return_date"] or "-", h["display_status"]) for h in borrow_ctrl.get_borrows_by_book(book_id)] if borrow_ctrl else []
        fill_tree(self.history_tree, rows)

    def clear_form(self):
        for var, val in [(self.b_id_var, ""), (self.b_title_var, ""), (self.b_author_var, ""), (self.b_total_var, "1")]:
            var.set(val)
        self.selected_local_image = self.current_cover_url = None
        self.display_cover_image(None)
        self.history_tree.delete(*self.history_tree.get_children())
        self.tree.selection_remove(*self.tree.selection())
        self.refresh_categories()

    def _refresh(self):
        self.clear_form()
        self.load_data()
        self.app.refresh_stats()

    def _save_book(self, is_update=False):
        ctrl = self._ctrl()
        b_id = self.b_id_var.get()
        cat_val = self.b_cat_combo.get().strip()
        if not cat_val or cat_val == "(Chưa có thể loại)":
            messagebox.showwarning("Lỗi", "Vui lòng chọn thể loại sách hợp lệ." if is_update else "Vui lòng chọn thể loại sách hợp lệ hoặc thêm thể loại tại mục Thể Loại Sách.")
            return
        cover_url = self.current_cover_url if is_update else None
        if self.selected_local_image:
            ok_up, cover_url, up_msg = ctrl.upload_cover(self.selected_local_image, **({"book_id": b_id} if is_update else {}))
            if not ok_up:
                messagebox.showwarning("Lỗi", f"Tải ảnh bìa thất bại: {up_msg}")
                return
        args = (self.b_title_var.get(), self.b_author_var.get(), cat_val, self.b_total_var.get())
        ok, msg = ctrl.update_book(b_id, *args, cover_image=cover_url) if is_update else ctrl.add_book(*args, cover_image=cover_url)
        if not ok:
            messagebox.showwarning("Lỗi", msg)
            return
        self._refresh()

    def delete_book(self):
        b_id = self.b_id_var.get()
        if not b_id:
            messagebox.showwarning("Lỗi", "Hãy chọn sách cần xóa.")
            return
        if not messagebox.askyesno("Xác nhận", "Xóa sách này khỏi kho?"):
            return
        ok, msg = self._ctrl().delete_book(b_id)
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        self._refresh()
