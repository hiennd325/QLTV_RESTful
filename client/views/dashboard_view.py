import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import PillProgressBar, make_button, build_treeview


class DashboardView(ctk.CTkScrollableFrame):
    def __init__(self, parent, app, controller=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.controller = controller or getattr(app, "controllers", {}).get("dashboard")
        self.setup_ui()

    def setup_ui(self):
        card_opts = dict(fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(header, text="Tổng Quan Hệ Thống", font=ctk.CTkFont(size=22, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")
        make_button(header, "Mượn Sách Nhanh", lambda: self.app.show_page("borrows")).pack(side="right", padx=4)

        kpi_grid = ctk.CTkFrame(self, fg_color="transparent")
        kpi_grid.pack(fill="x", pady=(0, 16))
        kpi_grid.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.kpi_widgets = {}
        kpi_defs = [
            ("books", "Tổng Đầu Sách", THEME["primary"]),
            ("total", "Tổng Bản Sách", THEME["accent_cyan"]),
            ("borrowed", "Đang Cho Mượn", THEME["accent_orange"]),
            ("members", "Bạn Đọc Đăng Ký", THEME["primary_glow"]),
        ]
        for idx, (k, title, color) in enumerate(kpi_defs):
            card = ctk.CTkFrame(kpi_grid, **card_opts)
            padx = (0, 6) if idx == 0 else ((6, 0) if idx == 3 else 6)
            card.grid(row=0, column=idx, padx=padx, sticky="ew")
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).pack(anchor="w", padx=16, pady=(14, 4))
            val_lbl = ctk.CTkLabel(card, text="0", font=ctk.CTkFont(size=24, weight="bold"), text_color=color)
            val_lbl.pack(anchor="w", padx=16, pady=(0, 14))
            self.kpi_widgets[k] = val_lbl

        middle_grid = ctk.CTkFrame(self, fg_color="transparent")
        middle_grid.pack(fill="x", pady=(0, 16))
        middle_grid.grid_columnconfigure(0, weight=3)
        middle_grid.grid_columnconfigure(1, weight=2)

        dist_card = ctk.CTkFrame(middle_grid, **card_opts)
        dist_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(dist_card, text="Phân Bổ & Trạng Thái Kho Sách", font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=18, pady=(16, 6))

        inner_dist = ctk.CTkFrame(dist_card, fg_color="transparent")
        inner_dist.pack(fill="both", expand=True, padx=20, pady=(4, 16))
        self.pbar_avail = PillProgressBar(inner_dist, label="Sách Sẵn Có", percent=0.85, color=THEME["primary"])
        self.pbar_borrow = PillProgressBar(inner_dist, label="Đang Cho Mượn", percent=0.15, color=THEME["accent_orange"])
        self.pbar_members = PillProgressBar(inner_dist, label="Bạn Đọc Hoạt Động", percent=0.6, color=THEME["accent_cyan"])
        for pb in (self.pbar_avail, self.pbar_borrow, self.pbar_members):
            pb.pack(fill="x", pady=8)

        quick_dock = ctk.CTkFrame(middle_grid, **card_opts)
        quick_dock.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(quick_dock, text="Phím Tắt Chức Năng", font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=18, pady=(16, 12))

        dock_inner = ctk.CTkFrame(quick_dock, fg_color="transparent")
        dock_inner.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        dock_inner.grid_columnconfigure((0, 1), weight=1)

        dock_actions = [
            ("Thêm Sách Mới", "books", "primary"),
            ("Quản Lý Bạn Đọc", "members", "secondary"),
            ("Mượn / Trả Sách", "borrows", "secondary"),
            ("Kiểm Tra Quá Hạn", "overdue", "secondary"),
        ]
        for i, (txt, target, var) in enumerate(dock_actions):
            make_button(dock_inner, txt, lambda t=target: self.app.show_page(t), variant=var, height=42).grid(
                row=i // 2, column=i % 2, padx=5, pady=6, sticky="ew"
            )

        table_card = ctk.CTkFrame(self, **card_opts)
        table_card.pack(fill="both", expand=True, pady=(0, 10))
        t_head = ctk.CTkFrame(table_card, fg_color="transparent")
        t_head.pack(fill="x", padx=18, pady=(16, 8))
        ctk.CTkLabel(t_head, text="Giao Dịch Mượn Sách Mới Nhất", font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")
        make_button(t_head, "Xem Tất Cả  →", lambda: self.app.show_page("borrows"), variant="secondary", height=28, width=110, font_size=11).pack(side="right")

        box, self.tree = build_treeview(
            table_card,
            ("id", "member", "book", "borrow_date", "due_date", "status"),
            ["ID", "Tên Độc Giả", "Tên Sách", "Ngày Mượn", "Hạn Trả", "Trạng Thái"],
            [50, 180, 280, 110, 110, 130],
            ["center", "w", "w", "center", "center", "center"],
            height=6,
        )
        box.pack(fill="both", expand=True, padx=14, pady=(0, 14))

    def load_data(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("dashboard")
        if not self.controller or (hasattr(self.app, "db") and self.app.db.connection_error):
            return

        data = self.controller.get_dashboard_data()
        b_total, b_avail, b_borrowed, m_cnt = data["books_total"], data["books_available"], data["books_borrowed"], data["members_count"]

        self.kpi_widgets["books"].configure(text=f"{data['books_count']:,}")
        self.kpi_widgets["total"].configure(text=f"{b_total:,}")
        self.kpi_widgets["borrowed"].configure(text=f"{b_borrowed:,}")
        self.kpi_widgets["members"].configure(text=f"{m_cnt:,}")

        avail_pct, borrow_pct = (b_avail / b_total, b_borrowed / b_total) if b_total > 0 else (1.0, 0.0)
        self.pbar_avail.set_progress(avail_pct, f"{b_avail}/{b_total}")
        self.pbar_borrow.set_progress(borrow_pct, f"{b_borrowed}/{b_total}")
        self.pbar_members.set_progress(min(1.0, m_cnt / 50.0 if m_cnt else 0.1), f"{m_cnt} bạn đọc")

        self.tree.delete(*self.tree.get_children())
        for r in data["recent_borrows"]:
            self.tree.insert("", "end", values=(r["id"], r["member_name"], r["book_title"], r["borrow_date"], r["due_date"], r["display_status"]))
