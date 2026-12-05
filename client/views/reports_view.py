from tkinter import filedialog, messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import make_button, build_treeview


class ReportsView(ctk.CTkScrollableFrame):
    def __init__(self, parent, app, controller=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.controller = controller or getattr(app, "controllers", {}).get("report")
        self.setup_ui()

    def setup_ui(self):
        card_opts = dict(fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(header, text="Báo Cáo & Phân Tích Thống Kê", font=ctk.CTkFont(size=22, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")

        export_box = ctk.CTkFrame(header, fg_color="transparent")
        export_box.pack(side="right")
        make_button(export_box, "📊 Xuất Excel", self.do_export_excel, width=110, fg_color="#10B981", hover_color="#059669").pack(side="left", padx=4)
        make_button(export_box, "📄 Xuất PDF", self.do_export_pdf, variant="danger", width=110).pack(side="left", padx=4)

        cards_grid = ctk.CTkFrame(self, fg_color="transparent")
        cards_grid.pack(fill="x", pady=(0, 16))
        cards_grid.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.kpi_widgets = {}
        kpi_defs = [
            ("books", "Tổng Đầu Sách", THEME["primary"]),
            ("members", "Tổng Bạn Đọc", THEME["accent_cyan"]),
            ("borrows", "Tổng Lượt Mượn", THEME["primary_glow"]),
            ("fines", "Tiền Phạt Thu Về", THEME["accent_orange"]),
        ]
        for idx, (k, title, color) in enumerate(kpi_defs):
            card = ctk.CTkFrame(cards_grid, **card_opts)
            card.grid(row=0, column=idx, padx=6, sticky="ew")
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).pack(anchor="w", padx=16, pady=(16, 4))
            val_lbl = ctk.CTkLabel(card, text="0", font=ctk.CTkFont(size=24, weight="bold"), text_color=color)
            val_lbl.pack(anchor="w", padx=16, pady=(0, 16))
            self.kpi_widgets[k] = val_lbl

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        grid.grid_columnconfigure((0, 1), weight=1)

        tables = [
            ("top_books_tree", "Top Sách Được Mượn Nhiều Nhất", ("title", "count"), ["Tên Sách", "Lượt Mượn"], [280, 80]),
            ("top_cats_tree", "Thể Loại Sách Phổ Biến Nhất", ("cat", "count"), ["Thể Loại", "Tổng Mượn"], [220, 80]),
        ]
        for col_idx, (attr, title, cols, heads, widths) in enumerate(tables):
            card = ctk.CTkFrame(grid, **card_opts)
            card.grid(row=0, column=col_idx, padx=6, sticky="nsew")
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=16, pady=(14, 8))
            box, tree = build_treeview(card, cols, heads, widths, ["w", "center"], height=8)
            box.pack(fill="both", expand=True, padx=14, pady=(0, 14))
            setattr(self, attr, tree)

    def load_data(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("report")
        if not self.controller or (hasattr(self.app, "db") and self.app.db.connection_error):
            return

        data = self.controller.get_report_data()
        kpis = data["kpis"]
        self.kpi_widgets["books"].configure(text=str(kpis["books_count"]))
        self.kpi_widgets["members"].configure(text=str(kpis["members_count"]))
        self.kpi_widgets["borrows"].configure(text=str(kpis["borrows_count"]))
        self.kpi_widgets["fines"].configure(text=f"{kpis['fines_total']:,}đ")

        self.top_books_tree.delete(*self.top_books_tree.get_children())
        for r in data["top_books"]:
            self.top_books_tree.insert("", "end", values=(r["title"], r["cnt"]))

        self.top_cats_tree.delete(*self.top_cats_tree.get_children())
        for r in data["top_categories"]:
            self.top_cats_tree.insert("", "end", values=(r["category"], r["cnt"]))

    def do_export_excel(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("report")
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx", filetypes=[("Excel Files", "*.xlsx")],
            initialfile="LibMaster_BaoCao.xlsx", title="Lưu file Báo Cáo Excel",
        )
        if not path:
            return
        ok, msg = self.controller.export_excel(path, report_type="all")
        if ok:
            messagebox.showinfo("Thành công", f"{msg}\nĐã lưu tại: {path}")
        else:
            messagebox.showerror("Lỗi xuất Excel", msg)

    def do_export_pdf(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("report")
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")],
            initialfile="LibMaster_BaoCao_KhoSach.pdf", title="Lưu file Báo Cáo PDF",
        )
        if not path:
            return
        ok, msg = self.controller.export_pdf(path, report_type="books")
        if ok:
            messagebox.showinfo("Thành công", f"{msg}\nĐã lưu tại: {path}")
        else:
            messagebox.showerror("Lỗi xuất PDF", msg)
