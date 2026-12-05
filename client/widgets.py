"""
Custom Canvas Widgets & UI Helpers
"""
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from client.theme import THEME, RADIUS


_BUTTON_VARIANTS = {
    "primary": (THEME["primary"], THEME["primary_hover"], THEME["text_white"]),
    "secondary": (THEME["btn_secondary"], THEME["btn_secondary_hover"], THEME["btn_secondary_text"]),
    "danger": (THEME["accent_red"], THEME["accent_red_hover"], THEME["text_white"]),
    "cyan": (THEME["accent_cyan"], THEME["accent_cyan_hover"], THEME["text_white"]),
    "orange": (THEME["accent_orange"], THEME["accent_orange_hover"], THEME["text_white"]),
    "ghost": ("transparent", THEME["card_inner"], THEME["text_secondary"]),
}


def make_button(
    parent,
    text,
    command=None,
    variant="primary",
    height=36,
    width=None,
    corner_radius=RADIUS["pill"],
    font_size=12,
    **kwargs,
) -> ctk.CTkButton:
    fg, hover, txt = _BUTTON_VARIANTS.get(variant, _BUTTON_VARIANTS["primary"])
    opts = {
        "text": text,
        "command": command,
        "height": height,
        "corner_radius": corner_radius,
        "fg_color": fg,
        "hover_color": hover,
        "text_color": txt,
        "font": ctk.CTkFont(size=font_size, weight="bold"),
    }
    if width is not None:
        opts["width"] = width
    opts.update(kwargs)
    return ctk.CTkButton(parent, **opts)


def build_treeview(
    parent,
    columns,
    headings=None,
    widths=None,
    anchors=None,
    show="headings",
    selectmode="browse",
    height=12,
    **kwargs,
) -> tuple[ctk.CTkFrame, ttk.Treeview]:
    container = ctk.CTkFrame(parent, fg_color="transparent")
    tree = ttk.Treeview(container, columns=columns, show=show, selectmode=selectmode, height=height, **kwargs)
    vsb = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    vsb.pack(side="right", fill="y")
    tree.pack(side="left", fill="both", expand=True)

    for i, col in enumerate(columns):
        title = headings.get(col, col) if isinstance(headings, dict) else (headings[i] if headings and i < len(headings) else col)
        anchor = anchors.get(col, "w") if isinstance(anchors, dict) else (anchors[i] if anchors and i < len(anchors) else "w")
        col_kw = {"anchor": anchor}
        if isinstance(widths, dict) and col in widths:
            col_kw["width"] = widths[col]
        elif isinstance(widths, (list, tuple)) and i < len(widths):
            col_kw["width"] = widths[i]
        tree.heading(col, text=title, anchor=anchor)
        tree.column(col, **col_kw)

    return container, tree


def _card_frame(parent, **kwargs):
    return ctk.CTkFrame(
        parent,
        fg_color=THEME["card_bg"],
        corner_radius=RADIUS["card"],
        border_color=THEME["card_border"],
        border_width=1,
        **kwargs,
    )


class WavyChartWidget(ctk.CTkFrame):
    """Card hiển thị đồ thị đường cong màu tím sóng lượn."""

    def __init__(self, parent, title="Xu Hướng Hoạt Động Thư Viện", **kwargs):
        super().__init__(parent, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1, **kwargs)
        self.months = ["Jan", "Feb", "Mar", "Apr", "May"]
        self.values = [35, 68, 48, 92, 75]

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(16, 6))
        ctk.CTkLabel(header, text=title, font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")

        self.canvas_h = 130
        self.canvas = tk.Canvas(self, height=self.canvas_h, bg=THEME["card_bg"], highlightthickness=0, bd=0)
        self.canvas.pack(fill="x", padx=12, pady=(0, 4))
        self.canvas.bind("<Configure>", self._on_resize)

        self.stat_card = ctk.CTkFrame(self, fg_color=THEME["card_inner"], corner_radius=RADIUS["card_sm"], border_color=THEME["card_border"], border_width=1)
        self.stat_card.pack(fill="x", padx=16, pady=(4, 16))

        info_box = ctk.CTkFrame(self.stat_card, fg_color="transparent")
        info_box.pack(side="left", padx=14, pady=10)
        ctk.CTkLabel(info_box, text="Hôm nay / Tuần này", font=ctk.CTkFont(size=11), text_color=THEME["text_muted"]).pack(anchor="w")
        self.stat_val_lbl = ctk.CTkLabel(info_box, text="62,970", font=ctk.CTkFont(size=20, weight="bold"), text_color=THEME["text_primary"])
        self.stat_val_lbl.pack(anchor="w")

        badge_box = ctk.CTkFrame(self.stat_card, fg_color="transparent")
        badge_box.pack(side="right", padx=14, pady=10)
        self.trend_pill = ctk.CTkFrame(badge_box, fg_color=THEME["primary_subtle"], corner_radius=12)
        self.trend_pill.pack()
        self.trend_lbl = ctk.CTkLabel(self.trend_pill, text="+5.3%  ↑", font=ctk.CTkFont(size=11, weight="bold"), text_color=THEME["primary_glow"])
        self.trend_lbl.pack(padx=10, pady=4)

    def set_data(self, stat_label="Lượt tương tác", stat_val="1,420", trend="+12.4%  ↑"):
        self.stat_val_lbl.configure(text=stat_val)
        self.trend_lbl.configure(text=trend)

    def _on_resize(self, event):
        self.draw_wave(event.width, event.height)

    def draw_wave(self, w, h):
        self.canvas.delete("all")
        if w < 50:
            return
        pad_x, pad_top, pad_bottom = 24, 20, 30
        usable_w, usable_h = w - pad_x * 2, h - pad_top - pad_bottom
        n = len(self.values)
        step_x = usable_w / (n - 1)

        pts = []
        for i, val in enumerate(self.values):
            pts.extend([pad_x + i * step_x, pad_top + usable_h - (val / 100.0 * usable_h)])

        poly_pts = [pts[0], h - pad_bottom] + pts + [pts[-2], h - pad_bottom]
        self.canvas.create_polygon(poly_pts, fill="#F3EEFF", outline="", smooth=True)
        self.canvas.create_line(pts, fill=THEME["primary"], width=3, smooth=True)

        lx, ly = pts[-2], pts[-1]
        self.canvas.create_oval(lx - 7, ly - 7, lx + 7, ly + 7, fill="#DDD6FE", outline="")
        self.canvas.create_oval(lx - 3.5, ly - 3.5, lx + 3.5, ly + 3.5, fill=THEME["primary"], outline="")

        for i, m in enumerate(self.months):
            x = pad_x + i * step_x
            color = THEME["text_primary"] if i == n - 1 else THEME["text_muted"]
            font_spec = ("Segoe UI", 9, "bold") if i == n - 1 else ("Segoe UI", 9)
            self.canvas.create_text(x, h - 12, text=m, fill=color, font=font_spec)


class DonutChartWidget(ctk.CTkFrame):
    """Card biểu đồ vành khăn (Donut Ring) 3 màu + số lượng ở tâm."""

    def __init__(self, parent, title="Phân Bổ Thư Viện", center_text="6k", center_sub="Tổng sách", **kwargs):
        super().__init__(parent, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1, **kwargs)
        self.center_text = center_text
        self.center_sub = center_sub

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(16, 6))
        ctk.CTkLabel(header, text=title, font=ctk.CTkFont(size=14, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")

        self.canvas_size = 140
        self.canvas = tk.Canvas(self, width=self.canvas_size, height=self.canvas_size, bg=THEME["card_bg"], highlightthickness=0, bd=0)
        self.canvas.pack(pady=10)
        self.draw_donut()

    def update_center(self, main_txt, sub_txt="Tổng sách"):
        self.center_text = main_txt
        self.center_sub = sub_txt
        self.draw_donut()

    def draw_donut(self):
        self.canvas.delete("all")
        cx = cy = self.canvas_size / 2
        r_out, r_in = 60, 42
        for start, extent, color in ((30, 200, THEME["primary"]), (230, 75, THEME["accent_orange"]), (305, 85, THEME["accent_cyan"])):
            self.canvas.create_arc(cx - r_out, cy - r_out, cx + r_out, cy + r_out, start=start, extent=extent, outline="", fill=color)
        self.canvas.create_oval(cx - r_in, cy - r_in, cx + r_in, cy + r_in, fill=THEME["card_bg"], outline="")
        self.canvas.create_text(cx, cy - 6, text=self.center_text, fill=THEME["text_primary"], font=("Segoe UI", 16, "bold"))
        self.canvas.create_text(cx, cy + 14, text=self.center_sub, fill=THEME["text_muted"], font=("Segoe UI", 8))


class PillProgressBar(ctk.CTkFrame):
    """Thanh tiến trình bo tròn mềm mại."""

    def __init__(self, parent, label="Mục", percent=0.7, color=THEME["primary"], **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.color = color
        self.percent = max(0.0, min(1.0, percent))

        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.pack(fill="x", pady=(0, 4))
        self.lbl = ctk.CTkLabel(top_row, text=label, font=ctk.CTkFont(size=11), text_color=THEME["text_secondary"])
        self.lbl.pack(side="left")
        self.val_lbl = ctk.CTkLabel(top_row, text=f"{int(self.percent * 100)}%", font=ctk.CTkFont(size=11, weight="bold"), text_color=color)
        self.val_lbl.pack(side="right")

        self.bar_bg = ctk.CTkFrame(self, height=10, fg_color=THEME["card_inner"], corner_radius=5)
        self.bar_bg.pack(fill="x")
        self.fill_bar = ctk.CTkFrame(self.bar_bg, height=10, fg_color=color, corner_radius=5)
        self.fill_bar.place(relx=0, rely=0, relwidth=self.percent, relheight=1.0)

    def set_progress(self, percent, text_info=None):
        self.percent = max(0.0, min(1.0, percent))
        self.fill_bar.place_configure(relwidth=self.percent)
        self.val_lbl.configure(text=text_info or f"{int(self.percent * 100)}%")


class MiniBarWidget(ctk.CTkFrame):
    """Widget mini bar chart màu tím bo tròn dạng viên thuốc kèm nút Transaction."""

    def __init__(self, parent, title="Giao Dịch Gần Đây", on_click=None, **kwargs):
        super().__init__(parent, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"], border_color=THEME["card_border"], border_width=1, **kwargs)
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=12)

        self.canvas = tk.Canvas(inner, width=90, height=40, bg=THEME["card_bg"], highlightthickness=0, bd=0)
        self.canvas.pack(side="left")
        self.draw_bars()

        ctk.CTkButton(
            inner,
            text=title,
            command=on_click,
            height=32,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=THEME["card_inner"],
            hover_color=THEME["btn_secondary_hover"],
            text_color=THEME["text_secondary"],
            corner_radius=RADIUS["pill"],
        ).pack(side="right", padx=(8, 0))

    def draw_bars(self):
        bar_w, spacing = 8, 7
        for i, val in enumerate((0.45, 0.7, 0.9, 0.6, 0.85)):
            x = 8 + i * (bar_w + spacing)
            y = 38 - 36 * val
            self.canvas.create_rectangle(x, y, x + bar_w, 38, fill=THEME["primary"], outline="")
