from tkinter import messagebox, ttk
import customtkinter as ctk
from client.theme import THEME, RADIUS

CARD_OPTS = {"fg_color": THEME["card_bg"], "corner_radius": RADIUS["card"], "border_color": THEME["card_border"], "border_width": 1}
INP_KW = {"height": 36, "fg_color": THEME["input_bg"], "border_color": THEME["input_border"], "border_width": 1, "corner_radius": RADIUS["input"], "text_color": THEME["text_primary"]}

_BUTTON_VARIANTS = {
    "primary": (THEME["primary"], THEME["primary_hover"], THEME["text_white"]),
    "secondary": (THEME["btn_secondary"], THEME["btn_secondary_hover"], THEME["btn_secondary_text"]),
    "danger": (THEME["accent_red"], THEME["accent_red_hover"], THEME["text_white"]),
    "cyan": (THEME["accent_cyan"], THEME["accent_cyan_hover"], THEME["text_white"]),
    "orange": (THEME["accent_orange"], THEME["accent_orange_hover"], THEME["text_white"]),
}


def resolve_ctrl(app, attr):
    return getattr(app, "controllers", {}).get(attr)


class BaseViewMixin:
    _ctrl_key = None

    def __init__(self, parent, app, controller=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.controller = controller or (resolve_ctrl(app, self._ctrl_key) if self._ctrl_key else None)
        self.setup_ui()

    def _ctrl(self):
        return self.controller or (resolve_ctrl(self.app, self._ctrl_key) if self._ctrl_key else None)


def make_button(parent, text, command=None, variant="primary", height=36, width=None, corner_radius=RADIUS["pill"], font_size=12, **kwargs) -> ctk.CTkButton:
    fg, hover, txt = _BUTTON_VARIANTS.get(variant, _BUTTON_VARIANTS["primary"])
    opts = {"text": text, "command": command, "height": height, "corner_radius": corner_radius, "fg_color": fg, "hover_color": hover, "text_color": txt, "font": ctk.CTkFont(size=font_size, weight="bold")}
    if width is not None:
        opts["width"] = width
    opts.update(kwargs)
    return ctk.CTkButton(parent, **opts)


def build_search_bar(parent, var, placeholder, on_search, on_all) -> ctk.CTkFrame:
    box = ctk.CTkFrame(parent, fg_color="transparent")
    box.pack(side="right")
    entry = ctk.CTkEntry(box, placeholder_text=placeholder, textvariable=var, width=260, placeholder_text_color=THEME["text_muted"], **{**INP_KW, "height": 38, "corner_radius": RADIUS["pill"]})
    entry.pack(side="left", padx=6)
    entry.bind("<Return>", lambda _: on_search())
    make_button(box, "Tìm Kiếm", on_search, width=85, height=38).pack(side="left", padx=3)
    make_button(box, "Tất Cả", on_all, variant="secondary", width=70, height=38, font=ctk.CTkFont(size=12)).pack(side="left", padx=3)
    return box


def build_header(parent, title, pady=16, search=None) -> tuple[ctk.CTkFrame, ctk.StringVar | None]:
    header = ctk.CTkFrame(parent, fg_color="transparent")
    header.pack(fill="x", pady=(0, pady))
    ctk.CTkLabel(header, text=title, font=ctk.CTkFont(size=24, weight="bold"), text_color=THEME["text_primary"]).pack(side="left")
    if not search:
        return header, None
    placeholder, on_load = search
    var = ctk.StringVar()
    build_search_bar(header, var, placeholder, lambda: on_load(var.get()), lambda: (var.set(""), on_load()))
    return header, var


def build_treeview(parent, cols, show="headings", selectmode="browse", height=12, **kwargs) -> tuple[ctk.CTkFrame, ttk.Treeview]:
    container = ctk.CTkFrame(parent, fg_color="transparent")
    tree = ttk.Treeview(container, columns=[c[0] for c in cols], show=show, selectmode=selectmode, height=height, **kwargs)
    vsb = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    vsb.pack(side="right", fill="y")
    tree.pack(side="left", fill="both", expand=True)
    for col, title, width, anchor in cols:
        tree.heading(col, text=title, anchor=anchor)
        tree.column(col, width=width, anchor=anchor)
    return container, tree


def build_table_card(parent, cols, pady=0, **kw) -> tuple[ctk.CTkFrame, ttk.Treeview]:
    card = ctk.CTkFrame(parent, **CARD_OPTS)
    card.pack(fill="both", expand=True, pady=pady)
    container, tree = build_treeview(card, cols, **kw)
    container.pack(fill="both", expand=True, padx=14, pady=14)
    return card, tree


def show_table_dialog(parent, title, cols, rows, geometry="720x420", header=None, empty_msg=None):
    win = ctk.CTkToplevel(parent)
    win.title(title)
    win.geometry(geometry)
    win.grab_set()
    ctk.CTkLabel(win, text=header or title, font=ctk.CTkFont(size=16, weight="bold"), text_color=THEME["text_primary"]).pack(anchor="w", padx=16, pady=12)
    box = ctk.CTkFrame(win, fg_color=THEME["card_bg"], corner_radius=RADIUS["card"])
    box.pack(fill="both", expand=True, padx=16, pady=(0, 16))
    if not rows and empty_msg:
        ctk.CTkLabel(box, text=empty_msg, font=ctk.CTkFont(size=13), text_color=THEME["text_muted"]).pack(expand=True)
        return win
    tree_box, tree = build_treeview(box, cols)
    tree_box.pack(fill="both", expand=True, padx=10, pady=10)
    fill_tree(tree, rows)
    return win


def fill_tree(tree, rows, tags_fn=None):
    tree.delete(*tree.get_children())
    for row in rows:
        tree.insert("", "end", values=row, **({"tags": tags_fn(row)} if tags_fn else {}))


def selected_row(tree, warn_msg=None):
    sel = tree.selection()
    if sel:
        return tree.item(sel[0])["values"]
    if warn_msg:
        messagebox.showwarning("Chọn mục", warn_msg)
    return None


def build_kpi_grid(parent, specs, card_pady=14, flush_edges=False) -> dict[str, ctk.CTkLabel]:
    grid = ctk.CTkFrame(parent, fg_color="transparent")
    grid.pack(fill="x", pady=(0, 16))
    labels, last = {}, len(specs) - 1
    for i, (key, title, color, *rest) in enumerate(specs):
        grid.grid_columnconfigure(i, weight=1, uniform="kpi")
        padx = ((0, 8) if i == 0 else (8, 0) if i == last else (8, 8)) if flush_edges else 6
        card = ctk.CTkFrame(grid, **CARD_OPTS)
        card.grid(row=0, column=i, padx=padx, sticky="ew")
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=12), text_color=THEME["text_secondary"]).pack(anchor="w", padx=16, pady=(card_pady, 4))
        val = ctk.CTkLabel(card, text=rest[0] if rest else "0", font=ctk.CTkFont(size=26, weight="bold"), text_color=color)
        val.pack(anchor="w", padx=16, pady=(0, card_pady))
        labels[key] = val
    return labels


class PillProgressBar(ctk.CTkFrame):
    def __init__(self, parent, label="Mục", percent=0.7, color=THEME["primary"], **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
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
