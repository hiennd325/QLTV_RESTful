from tkinter import messagebox, simpledialog
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import BaseViewMixin, CARD_OPTS, INP_KW, build_header, build_table_card, build_treeview, fill_tree, make_button, selected_row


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
        lbl_kw = {"font": ctk.CTkFont(size=12), "text_color": THEME["text_secondary"]}

        ctk.CTkLabel(top, text="Trạng thái:", **lbl_kw).grid(row=0, column=0, padx=(16, 6), pady=14, sticky="e")
        self.status_menu = ctk.CTkComboBox(
            top, values=list(self._STATUS_FILTERS), width=140,
            button_color=THEME["primary"], button_hover_color=THEME["primary_hover"],
            command=lambda _: self.load_data(), **INP_KW,
        )
        self.status_menu.set("Tất cả")
        self.status_menu.grid(row=0, column=1, padx=6, pady=14)
        make_button(top, "Lọc", self.load_data, variant="cyan", width=70).grid(row=0, column=2, padx=(4, 14))

        for idx, (text, variant, cmd) in enumerate([
            ("Xác Nhận Nộp", "primary", self.do_confirm),
            ("Hủy Phiếu", "danger", self.do_cancel),
            ("Lịch Sử Nộp", "secondary", self.show_history),
            ("Đồng Bộ Phiếu Cũ", "orange", self.do_backfill),
            ("Làm Mới", "secondary", self.load_data),
        ]):
            make_button(top, text, cmd, variant=variant).grid(row=0, column=idx + 3, padx=6)

        self.summary_banner = ctk.CTkFrame(self, **CARD_OPTS)
        self.summary_banner.pack(fill="x", pady=(0, 16))
        self.summary_unpaid = ctk.CTkLabel(
            self.summary_banner, text="Chưa thu: 0 phiếu • 0 VND",
            font=ctk.CTkFont(size=13, weight="bold"), text_color=THEME["accent_orange"],
        )
        self.summary_unpaid.pack(side="left", padx=(16, 6), pady=12)
        ctk.CTkLabel(
            self.summary_banner, text="|", font=ctk.CTkFont(size=13, weight="bold"),
            text_color=THEME["text_muted"],
        ).pack(side="left")
        self.summary_paid = ctk.CTkLabel(
            self.summary_banner, text="Đã thu: 0 phiếu • 0 VND",
            font=ctk.CTkFont(size=13, weight="bold"), text_color="#16A34A",
        )
        self.summary_paid.pack(side="left", padx=(6, 16), pady=12)

        self._rows = []
        _, self.tree = build_table_card(self, [
            ("id", "Mã Phiếu", 80, "center"), ("member", "Độc Giả", 170, "w"), ("book", "Tên Sách", 220, "w"),
            ("due_date", "Hạn Trả", 100, "center"), ("days", "Ngày Quá Hạn", 110, "center"),
            ("fine", "Tiền Phạt", 120, "center"),
            ("status", "Trạng Thái", 100, "center"), ("paid_at", "Ngày Thu", 150, "center"),
            ("paid_by", "Người Thu", 130, "w"), ("note", "Ghi Chú", 160, "w"),
        ])
        self.tree.tag_configure("unpaid", foreground=THEME["accent_red"])
        self.tree.tag_configure("paid", foreground="#16A34A")
        self.tree.tag_configure("cancelled", foreground=THEME["text_muted"])

    def _status_value(self):
        return self._STATUS_FILTERS.get(self.status_menu.get())

    def load_data(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        rows = ctrl.get_fines(self.search_var.get().strip(), self._status_value()) or []
        self._rows = rows

        status_by_id = {r.get("id"): r.get("status") for r in rows}
        fill_tree(self.tree, [
            (
                r.get("id", ""),
                r.get("member_name", ""),
                r.get("book_title", ""),
                r.get("due_date", ""),
                f"{int(r.get('overdue_days') or 0)} ngày",
                f"{int(r.get('fine_amount') or 0):,} VND",
                self._STATUS_LABELS.get(r.get("status"), r.get("status") or ""),
                r.get("paid_at") or "—",
                r.get("paid_by") or "—",
                r.get("note") or "",
            )
            for r in rows
        ], tags_fn=lambda row: (status_by_id.get(row[0], ""),))

        summary = ctrl.get_summary() or {}
        self.summary_unpaid.configure(text=f"Chưa thu: {int(summary.get('unpaid_count', 0) or 0)} phiếu • {int(summary.get('unpaid_amount', 0) or 0):,} VND")
        self.summary_paid.configure(text=f"Đã thu: {int(summary.get('paid_count', 0) or 0)} phiếu • {int(summary.get('paid_amount', 0) or 0):,} VND")

    def _selected_fine(self, warn_msg="Vui lòng chọn một phiếu phạt."):
        if not selected_row(self.tree, warn_msg):
            return None
        sel = self.tree.selection()
        if not sel:
            return None
        idx = self.tree.index(sel[0])
        return self._rows[idx] if 0 <= idx < len(self._rows) else None

    def do_confirm(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        fine = self._selected_fine("Vui lòng chọn phiếu phạt cần xác nhận nộp.")
        if not fine:
            return
        if fine.get("status") != "unpaid":
            messagebox.showinfo("Thông báo", "Chỉ xác nhận được phiếu ở trạng thái 'Chưa thu'.")
            return
        amount = int(fine.get("fine_amount") or 0)
        if not messagebox.askyesno("Xác nhận", f"Xác nhận đã thu {amount:,} VND cho độc giả {fine.get('member_name', '')}?"):
            return
        ok, msg = ctrl.confirm_payment(fine["id"])
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.load_data()
        try:
            self.app.refresh_stats()
        except Exception:
            pass

    def do_cancel(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        fine = self._selected_fine("Vui lòng chọn phiếu phạt cần hủy.")
        if not fine:
            return
        if fine.get("status") != "unpaid":
            messagebox.showinfo("Thông báo", "Chỉ hủy được phiếu ở trạng thái 'Chưa thu'.")
            return
        note = simpledialog.askstring("Hủy phiếu", "Lý do/ghi chú (không bắt buộc):", parent=self)
        if note is None:
            return
        if not messagebox.askyesno("Xác nhận", f"Hủy phiếu phạt #{fine['id']} của độc giả {fine.get('member_name', '')}?"):
            return
        ok, msg = ctrl.cancel_fine(fine["id"], note.strip() or None)
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.load_data()

    def do_send_single_reminder(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        fine = self._selected_fine("Vui lòng chọn một phiếu phạt để gửi email nhắc nhở.")
        if not fine:
            return
        recipient = (fine.get("member_email") or "").strip()
        if not recipient:
            messagebox.showwarning("Thiếu email", "Độc giả của phiếu phạt này chưa có địa chỉ email. Vui lòng cập nhật email độc giả trước khi gửi nhắc nhở.")
            return
        ctrl.send_single_reminder_async(
            recipient=recipient, name=fine.get("member_name", ""), book_title=fine.get("book_title", ""),
            due_date=fine.get("due_date", ""), fine_str=fine.get("fine_amount"),
            callback=lambda ok, rec: (messagebox.showinfo if ok else messagebox.showerror)(
                "Thành công" if ok else "Thất bại",
                f"Đã gửi email nhắc nhở tới {rec}." if ok else f"Không thể gửi email tới {rec}. Kiểm tra .env.",
            ),
        )

    def do_send_bulk_reminders(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        ctrl.send_bulk_reminders_async(
            callback=lambda ok_cnt, total: messagebox.showinfo(
                "Thông báo" if total == 0 else "Hoàn tất",
                "Không có bạn đọc nào đến hạn hoặc quá hạn hôm nay." if total == 0 else f"Đã gửi nhắc nhở email thành công cho {ok_cnt}/{total} bạn đọc.",
            ),
        )

    def show_history(self):
        ctrl = self._ctrl()
        if not ctrl:
            return

        fine = None
        sel = self.tree.selection()
        if sel:
            idx = self.tree.index(sel[0])
            if 0 <= idx < len(self._rows):
                fine = self._rows[idx]
        member_id = fine.get("member_id") if fine else None
        member_name = fine.get("member_name") if fine else None

        title = "Lịch Sử Nộp Phạt"
        if member_name:
            title += f" — {member_name}"

        rows = ctrl.get_history(member_id=member_id) or []

        win = ctk.CTkToplevel(self)
        win.title(title)
        win.geometry("760x440")
        win.grab_set()
        ctk.CTkLabel(win, text=title, font=ctk.CTkFont(size=16, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=16, pady=12)

        tbl_f = ctk.CTkFrame(win, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"])
        tbl_f.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        if rows:
            tree_box, tree = build_treeview(tbl_f, [
                ("id", "Mã Phiếu", 80, "center"), ("member", "Độc Giả", 160, "w"), ("book", "Tên Sách", 200, "w"),
                ("fine", "Tiền Phạt", 110, "center"), ("paid_at", "Ngày Thu", 140, "center"),
                ("paid_by", "Người Thu", 120, "w"),
            ])
            tree_box.pack(fill="both", expand=True, padx=10, pady=10)
            fill_tree(tree, [
                (
                    h.get("id", ""),
                    h.get("member_name", ""),
                    h.get("book_title", ""),
                    f"{int(h.get('fine_amount') or 0):,} VND",
                    h.get("paid_at") or "—",
                    h.get("paid_by") or "—",
                )
                for h in rows
            ])
        else:
            ctk.CTkLabel(
                tbl_f, text="Chưa có phiếu phạt nào đã thu.",
                font=ctk.CTkFont(size=13), text_color=THEME["text_muted"],
            ).pack(expand=True)

    def do_backfill(self):
        ctrl = self._ctrl()
        if not ctrl:
            return
        if not messagebox.askyesno("Đồng bộ phiếu cũ", "Đồng bộ phiếu phạt cho các lượt mượn quá hạn (kể cả đang mượn)?"):
            return
        ok, msg = ctrl.backfill_fines()
        if not ok:
            messagebox.showerror("Lỗi", msg)
            return
        messagebox.showinfo("Thành công", msg)
        self.load_data()
