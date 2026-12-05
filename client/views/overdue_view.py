from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import make_button, build_treeview


class OverdueView(ctk.CTkFrame):
    def __init__(self, parent, app, controller=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.controller = controller or getattr(app, "controllers", {}).get("overdue")
        self.setup_ui()

    def setup_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(header, text="Cảnh Báo Quá Hạn & Quản Lý Phạt", font=ctk.CTkFont(size=22, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")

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

        tbl_card = ctk.CTkFrame(
            self, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"],
            border_color=THEME["card_border"], border_width=1,
        )
        tbl_card.pack(fill="both", expand=True)

        box, self.tree = build_treeview(
            tbl_card,
            ("id", "member", "email", "book", "due_date", "days", "fine"),
            ["Mã", "Tên Độc Giả", "Email", "Tên Sách", "Hạn Trả", "Số Ngày Quá Hạn", "Tiền Phạt Tạm Tính"],
            [50, 180, 240, 240, 100, 120, 140],
            ["center", "w", "w", "w", "center", "center", "center"],
        )
        box.pack(fill="both", expand=True, padx=14, pady=14)

    def load_data(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("overdue")
        if not self.controller or (hasattr(self.app, "db") and self.app.db.connection_error):
            return

        self.tree.delete(*self.tree.get_children())
        rows, total_fine = self.controller.get_overdue_data()
        for r in rows:
            self.tree.insert("", "end", values=(
                r["id"], r["name"], r["email"], r["title"],
                r["due_date"], f"{r['overdue_days']} ngày", f"{r['fine_amount']:,} VND",
            ))

        if rows:
            self.overdue_banner.configure(fg_color=THEME["accent_red_subtle"], border_color=THEME["accent_red"])
            self.overdue_summary.configure(
                text=f"Phát hiện {len(rows)} lượt mượn quá hạn  |  Tổng tiền phạt ước tính: {total_fine:,} VND",
                text_color=THEME["accent_red"],
            )
        else:
            self.overdue_banner.configure(fg_color=THEME["accent_cyan_subtle"], border_color=THEME["accent_cyan"])
            self.overdue_summary.configure(text="Hiện không có lượt mượn nào bị quá hạn.", text_color=THEME["accent_cyan"])

    def send_single_reminder(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Chọn mục", "Vui lòng chọn 1 dòng để gửi email.")
            return
        v = self.tree.item(sel[0])["values"]
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("overdue")

        def callback(ok, recipient):
            if ok:
                messagebox.showinfo("Thành công", f"Đã gửi email nhắc nhở tới {recipient}.")
            else:
                messagebox.showerror("Thất bại", f"Không thể gửi email tới {recipient}. Kiểm tra .env.")

        self.controller.send_single_reminder_async(
            recipient=v[2], name=v[1], book_title=v[3], due_date=v[4], fine_str=v[6], callback=callback
        )

    def send_bulk_reminders(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("overdue")

        def callback(success, total):
            if total == 0:
                messagebox.showinfo("Thông báo", "Không có bạn đọc nào đến hạn hoặc quá hạn hôm nay.")
            else:
                messagebox.showinfo("Hoàn tất", f"Đã gửi nhắc nhở email thành công cho {success}/{total} bạn đọc.")

        self.controller.send_bulk_reminders_async(callback=callback)
