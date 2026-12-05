from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import BaseViewMixin, build_header, build_table_card, fill_tree, make_button, selected_row


class OverdueView(BaseViewMixin, ctk.CTkFrame):
    _ctrl_key = "overdue"

    def setup_ui(self):
        header, _ = build_header(self, "Cảnh Báo Quá Hạn & Quản Lý Phạt")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")
        make_button(actions, "Gửi Mail Mục Chọn", self.send_single_reminder, height=38).pack(side="left", padx=4)
        make_button(actions, "Gửi Toàn Bộ Quá Hạn", self.send_bulk_reminders, variant="orange", height=38).pack(side="left", padx=4)

        self.overdue_banner = ctk.CTkFrame(
            self, fg_color=THEME["accent_red_subtle"], corner_radius=RADIUS["card_sm"],
            border_color=THEME["accent_red"], border_width=1,
        )
        self.overdue_banner.pack(fill="x", pady=(0, 16))
        self.overdue_summary = ctk.CTkLabel(self.overdue_banner, text="...", font=ctk.CTkFont(size=13, weight="bold"), text_color=THEME["accent_red"])
        self.overdue_summary.pack(padx=16, pady=12)

        _, self.tree = build_table_card(self, [
            ("id", "Mã", 50, "center"), ("member", "Tên Độc Giả", 180, "w"), ("email", "Email", 240, "w"),
            ("book", "Tên Sách", 240, "w"), ("due_date", "Hạn Trả", 100, "center"),
            ("days", "Số Ngày Quá Hạn", 120, "center"), ("fine", "Tiền Phạt Tạm Tính", 140, "center"),
        ])

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        rows, total_fine = ctrl.get_overdue_data()
        fill_tree(self.tree, [
            (r["id"], r["name"], r["email"], r["title"], r["due_date"], f"{r['overdue_days']} ngày", f"{r['fine_amount']:,} VND")
            for r in rows
        ])
        if rows:
            self.overdue_banner.configure(fg_color=THEME["accent_red_subtle"], border_color=THEME["accent_red"])
            self.overdue_summary.configure(text=f"Phát hiện {len(rows)} lượt mượn quá hạn  |  Tổng tiền phạt ước tính: {total_fine:,} VND", text_color=THEME["accent_red"])
        else:
            self.overdue_banner.configure(fg_color=THEME["accent_cyan_subtle"], border_color=THEME["accent_cyan"])
            self.overdue_summary.configure(text="Hiện không có lượt mượn nào bị quá hạn.", text_color=THEME["accent_cyan"])

    def send_single_reminder(self):
        v = selected_row(self.tree, "Vui lòng chọn 1 dòng để gửi email.")
        if not v:
            return
        self._ctrl().send_single_reminder_async(
            recipient=v[2], name=v[1], book_title=v[3], due_date=v[4], fine_str=v[6],
            callback=lambda ok, rec: (messagebox.showinfo if ok else messagebox.showerror)(
                "Thành công" if ok else "Thất bại",
                f"Đã gửi email nhắc nhở tới {rec}." if ok else f"Không thể gửi email tới {rec}. Kiểm tra .env.",
            ),
        )

    def send_bulk_reminders(self):
        self._ctrl().send_bulk_reminders_async(
            callback=lambda ok_cnt, total: messagebox.showinfo(
                "Thông báo" if total == 0 else "Hoàn tất",
                "Không có bạn đọc nào đến hạn hoặc quá hạn hôm nay." if total == 0 else f"Đã gửi nhắc nhở email thành công cho {ok_cnt}/{total} bạn đọc.",
            ),
        )
