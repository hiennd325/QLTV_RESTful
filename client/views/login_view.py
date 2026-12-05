import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import BaseViewMixin, CARD_OPTS, INP_KW, make_button


class LoginView(BaseViewMixin, ctk.CTkFrame):
    _ctrl_key = "user"

    def setup_ui(self):
        card = ctk.CTkFrame(self, **CARD_OPTS, width=420, height=400)
        card.pack_propagate(False)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tag_box = ctk.CTkFrame(card, fg_color=THEME["primary_subtle"], corner_radius=RADIUS["pill"])
        tag_box.pack(pady=(32, 8))
        ctk.CTkLabel(tag_box, text="LIBMASTER SECURE ACCESS", font=ctk.CTkFont(size=10, weight="bold"), text_color=THEME["primary_glow"]).pack(padx=14, pady=4)
        ctk.CTkLabel(card, text="Đăng Nhập Hệ Thống", font=ctk.CTkFont(size=24, weight="bold"), text_color=THEME["text_primary"]).pack(pady=(0, 6))

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=36, pady=(0, 32))

        self.username_var, self.password_var = tk.StringVar(), tk.StringVar()
        entry_opts, entries = {**INP_KW, "height": 40}, []
        for lbl, var, ph, pady, kw in [
            ("Tên đăng nhập:", self.username_var, "Nhập tên đăng nhập...", (0, 14), {}),
            ("Mật khẩu:", self.password_var, "Nhập mật khẩu...", (0, 20), {"show": "*"}),
        ]:
            ctk.CTkLabel(form, text=lbl, font=ctk.CTkFont(size=12, weight="bold"), text_color=THEME["text_secondary"]).pack(anchor="w", pady=(0, 4))
            e = ctk.CTkEntry(form, textvariable=var, placeholder_text=ph, **entry_opts, **kw)
            e.pack(fill="x", pady=pady)
            entries.append(e)
        self.username_entry, self.password_entry = entries
        self.username_entry.bind("<Return>", lambda _: self.password_entry.focus())
        self.password_entry.bind("<Return>", lambda _: self.do_login())

        make_button(form, "Đăng Nhập Ngay", self.do_login, height=44, font_size=14).pack(fill="x")

    def do_login(self):
        user, msg = self._ctrl().login(self.username_var.get(), self.password_var.get())
        if not user:
            messagebox.showerror("Đăng nhập thất bại", msg)
            return
        self.password_var.set("")
        self.app.on_login_success(user)

    def load_data(self):
        self.username_var.set("")
        self.password_var.set("")
        self.username_entry.focus()
