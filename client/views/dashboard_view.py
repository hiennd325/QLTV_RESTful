import customtkinter as ctk

from client.theme import THEME
from client.widgets import BaseViewMixin, CARD_OPTS, PillProgressBar, build_header, build_kpi_grid, build_treeview, fill_tree, make_button


class DashboardView(BaseViewMixin, ctk.CTkScrollableFrame):
    _ctrl_key = "dashboard"

    def setup_ui(self):
        header, _ = build_header(self, "Tổng Quan Hệ Thống")
        make_button(header, "Mượn Sách Nhanh", lambda: self.app.show_page("borrows")).pack(side="right", padx=4)

        self.kpi_widgets = build_kpi_grid(self, [
            ("books", "Tổng Đầu Sách", THEME["primary"]),
            ("total", "Tổng Bản Sách", THEME["accent_cyan"]),
            ("borrowed", "Đang Cho Mượn", THEME["accent_orange"]),
            ("members", "Bạn Đọc Đăng Ký", THEME["primary_glow"]),
        ], card_pady=14, flush_edges=True)

        middle_grid = ctk.CTkFrame(self, fg_color="transparent")
        middle_grid.pack(fill="x", pady=(0, 16))
        middle_grid.grid_columnconfigure(0, weight=3)
        middle_grid.grid_columnconfigure(1, weight=2)

        dist_card = ctk.CTkFrame(middle_grid, **CARD_OPTS)
        dist_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(dist_card, text="Phân Bổ & Trạng Thái Kho Sách", font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=18, pady=(16, 6))

        inner_dist = ctk.CTkFrame(dist_card, fg_color="transparent")
        inner_dist.pack(fill="both", expand=True, padx=20, pady=(4, 16))
        self.pbar_avail, self.pbar_borrow, self.pbar_members = [
            PillProgressBar(inner_dist, label=lbl, percent=pct, color=col)
            for lbl, pct, col in [("Sách Sẵn Có", 0.85, THEME["primary"]), ("Đang Cho Mượn", 0.15, THEME["accent_orange"]), ("Bạn Đọc Hoạt Động", 0.6, THEME["accent_cyan"])]
        ]
        for pb in (self.pbar_avail, self.pbar_borrow, self.pbar_members):
            pb.pack(fill="x", pady=8)

        quick_dock = ctk.CTkFrame(middle_grid, **CARD_OPTS)
        quick_dock.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(quick_dock, text="Phím Tắt Chức Năng", font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=18, pady=(16, 12))

        dock_inner = ctk.CTkFrame(quick_dock, fg_color="transparent")
        dock_inner.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        dock_inner.grid_columnconfigure((0, 1), weight=1)
        for i, (txt, target, var) in enumerate([
            ("Thêm Sách Mới", "books", "primary"),
            ("Quản Lý Bạn Đọc", "members", "secondary"),
            ("Mượn / Trả Sách", "borrows", "secondary"),
            ("Quá Hạn & Phiếu Phạt", "fines", "secondary"),
        ]):
            make_button(dock_inner, txt, lambda t=target: self.app.show_page(t), variant=var, height=42).grid(
                row=i // 2, column=i % 2, padx=5, pady=6, sticky="ew"
            )

        table_card = ctk.CTkFrame(self, **CARD_OPTS)
        table_card.pack(fill="both", expand=True, pady=(0, 10))
        t_head = ctk.CTkFrame(table_card, fg_color="transparent")
        t_head.pack(fill="x", padx=18, pady=(16, 8))
        ctk.CTkLabel(t_head, text="Giao Dịch Mượn Sách Mới Nhất", font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")
        make_button(t_head, "Xem Tất Cả  →", lambda: self.app.show_page("borrows"), variant="secondary", height=28, width=110, font_size=11).pack(side="right")

        box, self.tree = build_treeview(table_card, [
            ("id", "ID", 50, "center"), ("member", "Tên Độc Giả", 180, "w"), ("book", "Tên Sách", 280, "w"),
            ("borrow_date", "Ngày Mượn", 110, "center"), ("due_date", "Hạn Trả", 110, "center"), ("status", "Trạng Thái", 130, "center"),
        ], height=6)
        box.pack(fill="both", expand=True, padx=14, pady=(0, 14))

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        data = ctrl.get_dashboard_data()
        b_total, b_avail, b_borrowed, m_cnt = data["books_total"], data["books_available"], data["books_borrowed"], data["members_count"]

        for k, v in [("books", data["books_count"]), ("total", b_total), ("borrowed", b_borrowed), ("members", m_cnt)]:
            self.kpi_widgets[k].configure(text=f"{v:,}")

        avail_pct, borrow_pct = (b_avail / b_total, b_borrowed / b_total) if b_total > 0 else (1.0, 0.0)
        self.pbar_avail.set_progress(avail_pct, f"{b_avail}/{b_total}")
        self.pbar_borrow.set_progress(borrow_pct, f"{b_borrowed}/{b_total}")
        active_m = data.get("active_members_count", 0)
        pct = (active_m / m_cnt) if m_cnt > 0 else 0.0
        self.pbar_members.set_progress(pct, f"{active_m}/{m_cnt} đang mượn")

        fill_tree(self.tree, [(r["id"], r["member_name"], r["book_title"], r["borrow_date"], r["due_date"], r["display_status"]) for r in data["recent_borrows"]])
