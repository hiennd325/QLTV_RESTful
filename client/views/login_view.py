import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from client.theme import THEME, RADIUS
from client.widgets import make_button


class LoginView(ctk.CTkFrame):
    def __init__(self, parent, app, controller=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.controller = controller or getattr(app, "controllers", {}).get("user")
        self.setup_ui()

    def setup_ui(self):
        card = ctk.CTkFrame(
            self, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"],
            border_color=THEME["card_border"], border_width=1, width=420, height=400,
        )
        card.pack_propagate(False)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tag_box = ctk.CTkFrame(card, fg_color=THEME["primary_subtle"], corner_radius=RADIUS["pill"])
        tag_box.pack(pady=(32, 8))
        ctk.CTkLabel(tag_box, text="LIBMASTER SECURE ACCESS", font=ctk.CTkFont(size=10, weight="bold"), text_color=THEME["primary_glow"]).pack(padx=14, pady=4)
        ctk.CTkLabel(card, text="Đăng Nhập Hệ Thống", font=ctk.CTkFont(size=24, weight="bold"), text_color=THEME["text_primary"]).pack(pady=(0, 6))

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=36, pady=(0, 32))

        self.username_var, self.password_var = tk.StringVar(), tk.StringVar()
        entry_opts = dict(
            height=40, fg_color=THEME["input_bg"], border_color=THEME["input_border"],
            border_width=1, corner_radius=RADIUS["input"], text_color=THEME["text_primary"],
        )

        ctk.CTkLabel(form, text="Tên đăng nhập:", font=ctk.CTkFont(size=12, weight="bold"), text_color=THEME["text_secondary"]).pack(anchor="w", pady=(0, 4))
        self.username_entry = ctk.CTkEntry(form, textvariable=self.username_var, placeholder_text="Nhập tên đăng nhập...", **entry_opts)
        self.username_entry.pack(fill="x", pady=(0, 14))
        self.username_entry.bind("<Return>", lambda _: self.password_entry.focus())

        ctk.CTkLabel(form, text="Mật khẩu:", font=ctk.CTkFont(size=12, weight="bold"), text_color=THEME["text_secondary"]).pack(anchor="w", pady=(0, 4))
        self.password_entry = ctk.CTkEntry(form, textvariable=self.password_var, show="*", placeholder_text="Nhập mật khẩu...", **entry_opts)
        self.password_entry.pack(fill="x", pady=(0, 20))
        self.password_entry.bind("<Return>", lambda _: self.do_login())

        make_button(form, "Đăng Nhập Ngay", self.do_login, height=44, font_size=14).pack(fill="x")

    def do_login(self):
        self.controller = self.controller or getattr(self.app, "controllers", {}).get("user")
        user, msg = self.controller.login(self.username_var.get(), self.password_var.get())
        if not user:
            messagebox.showerror("Đăng nhập thất bại", msg)
            return
        self.password_var.set("")
        if hasattr(self.app, "on_login_success"):
            self.app.on_login_success(user)

    def load_data(self):
        self.username_var.set("")
        self.password_var.set("")
        self.username_entry.focus()
