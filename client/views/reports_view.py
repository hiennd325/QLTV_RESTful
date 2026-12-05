from tkinter import filedialog, messagebox
import customtkinter as ctk

from client.theme import THEME
from client.widgets import BaseViewMixin, CARD_OPTS, build_header, build_kpi_grid, build_treeview, fill_tree, make_button


class ReportsView(BaseViewMixin, ctk.CTkScrollableFrame):
    _ctrl_key = "report"

    def setup_ui(self):
        header, _ = build_header(self, "Báo Cáo & Phân Tích Thống Kê")

        export_box = ctk.CTkFrame(header, fg_color="transparent")
        export_box.pack(side="right")
        make_button(
            export_box, "📊 Xuất Excel",
            lambda: self._export(".xlsx", ("Excel Files", "*.xlsx"), "LibMaster_BaoCao.xlsx", "Lưu file Báo Cáo Excel", "export_excel", "all", "Lỗi xuất Excel"),
            width=110, fg_color="#10B981", hover_color="#059669",
        ).pack(side="left", padx=4)
        make_button(
            export_box, "📄 Xuất PDF",
            lambda: self._export(".pdf", ("PDF Files", "*.pdf"), "LibMaster_BaoCao_KhoSach.pdf", "Lưu file Báo Cáo PDF", "export_pdf", "books", "Lỗi xuất PDF"),
            variant="danger", width=110,
        ).pack(side="left", padx=4)

        self.kpi_widgets = build_kpi_grid(self, [
            ("books", "Tổng Đầu Sách", THEME["primary"]),
            ("members", "Tổng Bạn Đọc", THEME["accent_cyan"]),
            ("borrows", "Tổng Lượt Mượn", THEME["primary_glow"]),
            ("fines", "Tiền Phạt Thu Về", THEME["accent_orange"]),
        ], card_pady=16, flush_edges=False)

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        grid.grid_columnconfigure((0, 1), weight=1)

        for col_idx, (attr, title, cols) in enumerate([
            ("top_books_tree", "Top Sách Được Mượn Nhiều Nhất", [("title", "Tên Sách", 280, "w"), ("count", "Lượt Mượn", 80, "center")]),
            ("top_cats_tree", "Thể Loại Sách Phổ Biến Nhất", [("cat", "Thể Loại", 220, "w"), ("count", "Tổng Mượn", 80, "center")]),
        ]):
            card = ctk.CTkFrame(grid, **CARD_OPTS)
            card.grid(row=0, column=col_idx, padx=6, sticky="nsew")
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=16, pady=(14, 8))
            box, tree = build_treeview(card, cols, height=8)
            box.pack(fill="both", expand=True, padx=14, pady=(0, 14))
            setattr(self, attr, tree)

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        data = ctrl.get_report_data()
        kpis = data["kpis"]
        for key, val in [("books", kpis["books_count"]), ("members", kpis["members_count"]), ("borrows", kpis["borrows_count"]), ("fines", f"{kpis['fines_total']:,}đ")]:
            self.kpi_widgets[key].configure(text=str(val))

        for tree, rows, col_key in [(self.top_books_tree, data["top_books"], "title"), (self.top_cats_tree, data["top_categories"], "category")]:
            fill_tree(tree, [(r[col_key], r["cnt"]) for r in rows])

    def _export(self, ext, ftype, initial, title, method, report_type, err_title):
        path = filedialog.asksaveasfilename(defaultextension=ext, filetypes=[ftype], initialfile=initial, title=title)
        if not path:
            return
        ok, msg = getattr(self._ctrl(), method)(path, report_type=report_type)
        (messagebox.showinfo if ok else messagebox.showerror)("Thành công" if ok else err_title, f"{msg}\nĐã lưu tại: {path}" if ok else msg)
