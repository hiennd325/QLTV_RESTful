from tkinter import messagebox, simpledialog
import customtkinter as ctk

from client.theme import THEME
from client.widgets import BaseViewMixin, CARD_OPTS, INP_KW, build_header, build_table_card, fill_tree, make_button, show_table_dialog


class FinesView(BaseViewMixin, ctk.CTkFrame):
    _ctrl_key = "fine"
    _STATUS_LABELS = {"unpaid": "Chưa thu", "paid": "Đã thu", "cancelled": "Đã hủy"}
    _STATUS_FILTERS = {"Tất cả": None, "Chưa thu": "unpaid", "Đã thu": "paid", "Đã hủy": "cancelled"}

    def setup_ui(self):
        header, self.search_var = build_header(self, "Quá Hạn & Phiếu Phạt", search=("Tìm theo mã phiếu, độc giả, sách...", lambda *_: self.load_data()))

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")
        make_button(actions, "Gửi Mail Mục Chọn", self.do_send_single_reminder, height=38).pack(side="left", padx=4)
        make_button(actions, "Gửi Toàn Bộ Quá Hạn", self.do_send_bulk_reminders, variant="orange", height=38).pack(side="left", padx=4)

        top = ctk.CTkFrame(self, **CARD_OPTS)
        top.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(top, text="Trạng thái:", font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).grid(row=0, column=0, padx=(16, 6), pady=14, sticky="e")
        self.status_menu = ctk.CTkComboBox(
            top, values=list(self._STATUS_FILTERS), width=140,
            button_color=THEME["primary"], button_hover_color=THEME["primary_hover"],
            command=lambda _: self.load_data(), **INP_KW,
        )
        self.status_menu.set("Tất cả")
        self.status_menu.grid(row=0, column=1, padx=(6, 14), pady=14)

        for idx, (text, variant, cmd) in enumerate([
            ("Xác Nhận Nộp", "primary", self.do_confirm),
            ("Hủy Phiếu", "danger", self.do_cancel),
            ("Lịch Sử Nộp", "secondary", self.show_history),
            ("Đồng Bộ Phiếu Cũ", "orange", self.do_backfill),
            ("Làm Mới", "secondary", self.load_data),
        ]):
            make_button(top, text, cmd, variant=variant).grid(row=0, column=idx + 2, padx=6)

        self.summary_banner = ctk.CTkFrame(self, **CARD_OPTS)
        self.summary_banner.pack(fill="x", pady=(0, 16))
        bold13 = ctk.CTkFont(size=13, weight="bold")
        self.summary_unpaid = ctk.CTkLabel(self.summary_banner, text="Chưa thu: 0 phiếu • 0 VND", font=bold13, text_color=THEME["accent_orange"])
        self.summary_unpaid.pack(side="left", padx=(16, 6), pady=12)
        ctk.CTkLabel(self.summary_banner, text="|", font=bold13, text_color=THEME["text_muted"]).pack(side="left")
        self.summary_paid = ctk.CTkLabel(self.summary_banner, text="Đã thu: 0 phiếu • 0 VND", font=bold13, text_color="#16A34A")
        self.summary_paid.pack(side="left", padx=(6, 16), pady=12)

        self._rows = []
        _, self.tree = build_table_card(self, [
            ("id", "Mã Phiếu", 80, "center"), ("member", "Độc Giả", 170, "w"), ("book", "Tên Sách", 220, "w"),
            ("due_date", "Hạn Trả", 100, "center"), ("days", "Ngày Quá Hạn", 110, "center"),
            ("fine", "Tiền Phạt", 120, "center"), ("status", "Trạng Thái", 100, "center"),
            ("paid_at", "Ngày Thu", 150, "center"), ("paid_by", "Người Thu", 130, "w"), ("note", "Ghi Chú", 160, "w"),
        ])
        for tag, col in (("unpaid", THEME["accent_red"]), ("paid", "#16A34A"), ("cancelled", THEME["text_muted"])):
            self.tree.tag_configure(tag, foreground=col)

    def load_data(self):
        if not (ctrl := self._ctrl()):
            return
        rows = ctrl.get_fines(self.search_var.get().strip(), self._STATUS_FILTERS.get(self.status_menu.get())) or []
        self._rows = rows
        status_by_id = {r.get("id"): r.get("status") for r in rows}
        fill_tree(self.tree, [
            (
                r.get("id", ""), r.get("member_name", ""), r.get("book_title", ""), r.get("due_date", ""),
                f"{int(r.get('overdue_days') or 0)} ngày", f"{int(r.get('fine_amount') or 0):,} VND",
                self._STATUS_LABELS.get(r.get("status"), r.get("status") or ""),
                r.get("paid_at") or "—", r.get("paid_by") or "—", r.get("note") or "",
            )
            for r in rows
        ], tags_fn=lambda row: (status_by_id.get(row[0], ""),))

        s = ctrl.get_summary(sync=False) or {}
        self.summary_unpaid.configure(text=f"Chưa thu: {int(s.get('unpaid_count') or 0)} phiếu • {int(s.get('unpaid_amount') or 0):,} VND")
        self.summary_paid.configure(text=f"Đã thu: {int(s.get('paid_count') or 0)} phiếu • {int(s.get('paid_amount') or 0):,} VND")

    def _selected_fine(self, warn_msg=None):
        sel = self.tree.selection()
        if not sel:
            if warn_msg:
                messagebox.showwarning("Chọn mục", warn_msg)
            return None
        idx = self.tree.index(sel[0])
        return self._rows[idx] if 0 <= idx < len(self._rows) else None

    def _selected_unpaid(self, warn_msg, action_verb):
        fine = self._selected_fine(warn_msg)
        if fine and fine.get("status") != "unpaid":
            messagebox.showinfo("Thông báo", f"Chỉ {action_verb} được phiếu ở trạng thái 'Chưa thu'.")
            return None
        return fine

    def _finish(self, ok, msg, refresh_stats=False):
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.load_data()
        if refresh_stats and hasattr(self.app, "refresh_stats"):
            self.app.refresh_stats()

    def do_confirm(self):
        if not (ctrl := self._ctrl()) or not (fine := self._selected_unpaid("Vui lòng chọn phiếu phạt cần xác nhận nộp.", "xác nhận")):
            return
        if not messagebox.askyesno("Xác nhận", f"Xác nhận đã thu {int(fine.get('fine_amount') or 0):,} VND cho độc giả {fine.get('member_name', '')}?"):
            return
        self._finish(*ctrl.confirm_payment(fine["id"]), refresh_stats=True)

    def do_cancel(self):
        if not (ctrl := self._ctrl()) or not (fine := self._selected_unpaid("Vui lòng chọn phiếu phạt cần hủy.", "hủy")):
            return
        note = simpledialog.askstring("Hủy phiếu", "Lý do/ghi chú (không bắt buộc):", parent=self)
        if note is None or not messagebox.askyesno("Xác nhận", f"Hủy phiếu phạt #{fine['id']} của độc giả {fine.get('member_name', '')}?"):
            return
        self._finish(*ctrl.cancel_fine(fine["id"], note.strip() or None))

    def do_send_single_reminder(self):
        if not (ctrl := self._ctrl()) or not (fine := self._selected_unpaid("Vui lòng chọn một phiếu phạt để gửi email nhắc nhở.", "gửi nhắc nhở")):
            return
        recipient = (fine.get("member_email") or "").strip()
        if not recipient:
            messagebox.showwarning("Thiếu email", "Độc giả của phiếu phạt này chưa có địa chỉ email. Vui lòng cập nhật email độc giả trước khi gửi nhắc nhở.")
            return

        def _on_single_done(ok, rec):
            self.after(0, lambda: (messagebox.showinfo if ok else messagebox.showerror)(
                "Thành công" if ok else "Thất bại",
                f"Đã lên lịch gửi email nhắc nhở tới {rec}." if ok else f"Không thể gửi email tới {rec}. Kiểm tra .env.",
            ))

        ctrl.send_single_reminder_async(
            recipient=recipient, name=fine.get("member_name", ""), book_title=fine.get("book_title", ""),
            due_date=fine.get("due_date", ""), fine_str=fine.get("fine_amount"),
            callback=_on_single_done,
        )

    def do_send_bulk_reminders(self):
        if not (ctrl := self._ctrl()):
            return

        def _on_bulk_done(ok_cnt, total):
            def _notify():
                if total < 0:
                    messagebox.showerror("Thất bại", "Không thể gửi yêu cầu nhắc nhở hàng loạt. Kiểm tra kết nối máy chủ hoặc phiên đăng nhập.")
                elif total == 0:
                    messagebox.showinfo("Thông báo", "Không có bạn đọc nào đến hạn hoặc quá hạn hôm nay.")
                else:
                    messagebox.showinfo("Hoàn tất", f"Đã lên lịch gửi email nhắc nhở tới {total} bạn đọc (kiểm tra log server nếu cấu hình SMTP lỗi).")
            self.after(0, _notify)

        ctrl.send_bulk_reminders_async(callback=_on_bulk_done)

    def show_history(self):
        if not (ctrl := self._ctrl()):
            return
        fine = self._selected_fine()
        member_id = fine.get("member_id") if fine else None
        member_name = fine.get("member_name") if fine else None
        title = f"Lịch Sử Nộp Phạt — {member_name}" if member_name else "Lịch Sử Nộp Phạt"
        rows = [
            (h.get("id", ""), h.get("member_name", ""), h.get("book_title", ""), f"{int(h.get('fine_amount') or 0):,} VND", h.get("paid_at") or "—", h.get("paid_by") or "—")
            for h in (ctrl.get_history(member_id=member_id) or [])
        ]
        show_table_dialog(
            self, title,
            [
                ("id", "Mã Phiếu", 80, "center"), ("member", "Độc Giả", 160, "w"), ("book", "Tên Sách", 200, "w"),
                ("fine", "Tiền Phạt", 110, "center"), ("paid_at", "Ngày Thu", 140, "center"), ("paid_by", "Người Thu", 120, "w"),
            ],
            rows, geometry="760x440", empty_msg="Chưa có phiếu phạt nào đã thu.",
        )

    def do_backfill(self):
        if not (ctrl := self._ctrl()):
            return
        if not messagebox.askyesno("Đồng bộ phiếu cũ", "Đồng bộ phiếu phạt cho các lượt mượn quá hạn (kể cả đang mượn)?"):
            return
        self._finish(*ctrl.backfill_fines())
