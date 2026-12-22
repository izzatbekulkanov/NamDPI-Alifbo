# -*- coding: utf-8 -*-
"""
NamDPI alifbo - Windows 11 Fluent 2.0 Taskbar Dock Panel & Settings UI
Ko'p tillilik (UZ / RU / EN), Dark/Light mavzu, DPI-aware va anti-aliased UI
Namangan davlat pedagogika instituti
Raqamli ta'lim texnologiyalari markazi (NamDPI RTTM)
"""

import ctypes
from ctypes import wintypes
import json
import os
import platform
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox
import webbrowser

from PIL import Image, ImageDraw, ImageTk

from i18n import t, set_language, get_language, LANGUAGES
from updater import UpdateChecker, CURRENT_VERSION

OS_SYSTEM = platform.system()  # 'Windows', 'Darwin', 'Linux'

if OS_SYSTEM == "Windows":
    user32 = ctypes.windll.user32
    SPI_GETWORKAREA = 0x0030
    GWL_EXSTYLE = -20
    WS_EX_NOACTIVATE = 0x08000000
    WS_EX_TOOLWINDOW = 0x00000080
    DWMWA_USE_IMMERSIVE_DARK_MODE = 20
    DWMWA_WINDOW_CORNER_PREFERENCE = 33
    DWMWCP_ROUND = 2

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", wintypes.LONG),
            ("top", wintypes.LONG),
            ("right", wintypes.LONG),
            ("bottom", wintypes.LONG),
        ]

CONFIG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "NamDPI_Alifbo")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
GITHUB_URL = "https://github.com/izzatbekulkanov/NamDPI-Alifbo"

DEFAULT_CONFIG = {
    "mode": "yangi",
    "opacity": 0.96,
    "autostart": True,
    "compact": False,
    "sound_effect": False,
    "pos_offset_x": 0,
    "language": "uz",
    "theme": "dark",
}

THEMES = {
    "dark": {
        "bg": "#141821",
        "surface": "#1C2230",
        "surface_alt": "#232B3B",
        "surface_hover": "#2A3447",
        "border": "#2F3A4F",
        "divider": "#2D3649",
        "text": "#F1F5F9",
        "text_secondary": "#A5B4C8",
        "text_muted": "#6E7F96",
        "accent": "#0EA5E9",
        "accent_hover": "#0284C7",
        "accent_soft": "#162E47",
        "accent_fg": "#FFFFFF",
        "badge_bg": "#131926",
        "badge_fg": "#38BDF8",
        "danger": "#EF4444",
        "danger_hover": "#DC2626",
        "danger_soft": "#3B151A",
        "danger_fg": "#FCA5A5",
        "success": "#10B981",
        "warning": "#F59E0B",
        "toggle_off": "#334155",
        "shadow": "#0B0E14",
        "tooltip_bg": "#0F172A",
        "tooltip_border": "#334155",
        "tooltip_fg": "#F8FAFC",
    },
    "light": {
        "bg": "#F1F4F9",
        "surface": "#FFFFFF",
        "surface_alt": "#E7ECF4",
        "surface_hover": "#DCE4F0",
        "border": "#CBD5E1",
        "divider": "#D3DCE8",
        "text": "#0F172A",
        "text_secondary": "#475569",
        "text_muted": "#64748B",
        "accent": "#0284C7",
        "accent_hover": "#0369A1",
        "accent_soft": "#E0F2FE",
        "accent_fg": "#FFFFFF",
        "badge_bg": "#E2E8F0",
        "badge_fg": "#0369A1",
        "danger": "#DC2626",
        "danger_hover": "#B91C1C",
        "danger_soft": "#FEE2E2",
        "danger_fg": "#991B1B",
        "success": "#059669",
        "warning": "#D97706",
        "toggle_off": "#CBD5E1",
        "shadow": "#CBD5E1",
        "tooltip_bg": "#1E293B",
        "tooltip_border": "#334155",
        "tooltip_fg": "#F8FAFC",
    },
}

MODE_STYLES = {
    "yangi": {"bg": "#0E7490", "hover": "#0891B2", "fg": "#ECFEFF", "dot": "#22D3EE", "symbol": "Ö"},
    "kril":  {"bg": "#B45309", "hover": "#D97706", "fg": "#FFFBEB", "dot": "#FBBF24", "symbol": "Ў"},
    "lotin": {"bg": "#047857", "hover": "#059669", "fg": "#ECFDF5", "dot": "#34D399", "symbol": "Oʻ"},
    "off":   {"bg": "#475569", "hover": "#64748B", "fg": "#F1F5F9", "dot": "#94A3B8", "symbol": "×"},
}


def load_config():
    cfg = DEFAULT_CONFIG.copy()
    try:
        if not os.path.exists(CONFIG_DIR):
            os.makedirs(CONFIG_DIR, exist_ok=True)
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    cfg.update(data)
    except Exception:
        pass
    if cfg.get("theme") not in THEMES:
        cfg["theme"] = "dark"
    return cfg


def save_config(cfg):
    try:
        if not os.path.exists(CONFIG_DIR):
            os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print("Config save error:", e)


def _get_work_area(window):
    if OS_SYSTEM == "Windows":
        try:
            rect = RECT()
            user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
            return rect.left, rect.top, rect.right, rect.bottom
        except Exception:
            pass
    return 0, 0, window.winfo_screenwidth(), window.winfo_screenheight()


def _apply_dwm_style(window, dark=True, rounded=True):
    """Apply Windows 11 native DWM rounded corners and dark/light titlebar."""
    if OS_SYSTEM != "Windows":
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id()
        dwmapi = ctypes.windll.dwmapi
        dark_val = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, ctypes.byref(dark_val), ctypes.sizeof(dark_val)
        )
        if rounded:
            pref = ctypes.c_int(DWMWCP_ROUND)
            dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(pref), ctypes.sizeof(pref)
            )
    except Exception:
        pass


def _make_non_activating(window):
    """Prevent clicking the floating dock from stealing focus from Word/Telegram/Notepad."""
    if OS_SYSTEM != "Windows":
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id()
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ctypes.windll.user32.SetWindowLongW(
            hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
        )
    except Exception:
        pass


def _hex_to_rgba(hex_color, alpha=255):
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


class RoundedAssetCache:
    """Generates and caches 4x supersampled rounded-rectangle PhotoImages."""

    def __init__(self):
        self._cache = {}

    def clear(self):
        self._cache.clear()

    def get_pill(self, width, height, radius, fill, bg, border=None, border_width=1):
        w = max(4, int(width))
        h = max(4, int(height))
        r = max(1, min(int(radius), min(w, h) // 2))
        key = (w, h, r, fill, bg, border, border_width)
        if key in self._cache:
            return self._cache[key]

        ss = 4
        sw, sh, sr = w * ss, h * ss, r * ss
        img = Image.new("RGBA", (sw, sh), _hex_to_rgba(bg, 255))
        draw = ImageDraw.Draw(img)

        bw = max(0, int(border_width * ss)) if border else 0
        box = [bw // 2, bw // 2, sw - 1 - bw // 2, sh - 1 - bw // 2]
        draw.rounded_rectangle(
            box,
            radius=sr,
            fill=_hex_to_rgba(fill, 255),
            outline=_hex_to_rgba(border, 255) if border else None,
            width=bw,
        )
        final = img.resize((w, h), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(final)
        self._cache[key] = photo
        return photo


class FluentTooltip:
    """Lightweight non-focus-stealing tooltip appearing above dock controls."""

    def __init__(self, widget, text_fn, theme_fn, scale_fn):
        self.widget = widget
        self.text_fn = text_fn
        self.theme_fn = theme_fn
        self.scale_fn = scale_fn
        self._after_id = None
        self._win = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self._after_id = self.widget.after(420, self._show)

    def _cancel(self):
        if self._after_id:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _show(self):
        if self._win or not self.widget.winfo_exists():
            return
        text = self.text_fn()
        if not text:
            return
        th = self.theme_fn()
        s = self.scale_fn

        win = tk.Toplevel(self.widget)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=th["tooltip_border"])

        lbl = tk.Label(
            win,
            text=text,
            bg=th["tooltip_bg"],
            fg=th["tooltip_fg"],
            font=("Segoe UI", 8),
            padx=s(8),
            pady=s(4),
        )
        lbl.pack(padx=1, pady=1)

        win.update_idletasks()
        tw = win.winfo_reqwidth()
        th_px = win.winfo_reqheight()
        wx = self.widget.winfo_rootx() + (self.widget.winfo_width() - tw) // 2
        wy = self.widget.winfo_rooty() - th_px - s(8)

        left, top, right, bottom = _get_work_area(self.widget)
        wx = max(left + 6, min(right - tw - 6, wx))
        if wy < top + 6:
            wy = self.widget.winfo_rooty() + self.widget.winfo_height() + s(8)
        win.geometry(f"+{wx}+{wy}")
        _apply_dwm_style(win, dark=True, rounded=True)
        _make_non_activating(win)
        self._win = win

    def _hide(self, _event=None):
        self._cancel()
        if self._win:
            try:
                self._win.destroy()
            except Exception:
                pass
            self._win = None


class PillButton(tk.Canvas):
    """Crisp anti-aliased pill button rendered via 4x supersampled Pillow image."""

    def __init__(self, parent, cache, text="", height=28, radius=9, font=("Segoe UI", 8, "bold"),
                 pad_x=11, bg_outer="#1C2230", fill="#232B3B", fg="#F1F5F9",
                 hover_fill=None, border=None, command=None, cursor="hand2", min_width=0):
        self.cache = cache
        self._text = text
        self._height = int(height)
        self._radius = int(radius)
        self._font = tkfont.Font(family=font[0], size=font[1], weight=font[2] if len(font) > 2 else "normal")
        self._pad_x = int(pad_x)
        self._bg_outer = bg_outer
        self._fill = fill
        self._fg = fg
        self._hover_fill = hover_fill or fill
        self._border = border
        self._command = command
        self._min_width = int(min_width)
        self._hovered = False
        self._enabled = True

        w = self._compute_width()
        super().__init__(
            parent,
            width=w,
            height=self._height,
            bg=bg_outer,
            highlightthickness=0,
            bd=0,
            cursor=cursor,
        )
        self._img_ref = None
        self._draw()

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonRelease-1>", self._on_click)

    def _compute_width(self):
        tw = self._font.measure(self._text)
        return max(self._min_width, tw + self._pad_x * 2)

    def configure_style(self, text=None, fill=None, fg=None, hover_fill=None,
                        bg_outer=None, border=None, enabled=None, cursor=None, min_width=None):
        if text is not None:
            self._text = text
        if fill is not None:
            self._fill = fill
        if fg is not None:
            self._fg = fg
        if hover_fill is not None:
            self._hover_fill = hover_fill
        if bg_outer is not None:
            self._bg_outer = bg_outer
            super().configure(bg=bg_outer)
        if border is not None:
            self._border = None if border == "" else border
        if enabled is not None:
            self._enabled = enabled
        if cursor is not None:
            super().configure(cursor=cursor)
        if min_width is not None:
            self._min_width = int(min_width)

        new_w = self._compute_width()
        if int(self["width"]) != new_w:
            super().configure(width=new_w)
        self._draw()

    def _draw(self):
        self.delete("all")
        w = int(self["width"])
        h = self._height
        fill = self._hover_fill if (self._hovered and self._enabled) else self._fill
        photo = self.cache.get_pill(w, h, self._radius, fill, self._bg_outer, self._border, 1)
        self._img_ref = photo
        self.create_image(0, 0, anchor="nw", image=photo)
        self.create_text(w // 2, h // 2, text=self._text, fill=self._fg, font=self._font)

    def _on_enter(self, _e):
        self._hovered = True
        self._draw()

    def _on_leave(self, _e):
        self._hovered = False
        self._draw()

    def _on_click(self, _e):
        if self._enabled and self._command:
            self._command()


class ToggleSwitch(tk.Canvas):
    """Smooth modern Fluent pill toggle switch."""

    def __init__(self, parent, variable, theme_fn, scale_fn, command=None, bg=None):
        self.variable = variable
        self.theme_fn = theme_fn
        self.s = scale_fn
        self.command = command
        self._bg = bg or theme_fn()["surface"]
        self._cw = self.s(42)
        self._ch = self.s(22)
        super().__init__(
            parent,
            width=self._cw,
            height=self._ch,
            bg=self._bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._draw()
        self.bind("<Button-1>", self._toggle)

    def update_theme(self, bg):
        self._bg = bg
        super().configure(bg=bg)
        self._draw()

    def _toggle(self, _e=None):
        self.variable.set(not bool(self.variable.get()))
        self._draw()
        if self.command:
            self.command()

    def _draw(self):
        self.delete("all")
        th = self.theme_fn()
        on = bool(self.variable.get())
        track_col = th["accent"] if on else th["toggle_off"]
        r = self._ch // 2
        self.create_oval(0, 0, self._ch, self._ch, fill=track_col, outline="")
        self.create_oval(self._cw - self._ch, 0, self._cw, self._ch, fill=track_col, outline="")
        self.create_rectangle(r, 0, self._cw - r, self._ch, fill=track_col, outline="")

        pad = self.s(3)
        knob = self._ch - pad * 2
        kx = (self._cw - pad - knob) if on else pad
        self.create_oval(kx, pad, kx + knob, pad + knob, fill="#FFFFFF", outline="")


class FluentSlider(tk.Canvas):
    """Clean rounded opacity slider replacing legacy tk.Scale."""

    def __init__(self, parent, from_=60, to=100, value=96, width=180, height=24,
                 theme_fn=None, scale_fn=None, command=None, bg=None):
        self.from_ = from_
        self.to = to
        self._value = max(from_, min(to, value))
        self.theme_fn = theme_fn
        self.s = scale_fn
        self.command = command
        self._bg = bg or theme_fn()["surface"]
        self._cw = int(width)
        self._ch = int(height)
        super().__init__(
            parent,
            width=self._cw,
            height=self._ch,
            bg=self._bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._draw()
        self.bind("<Button-1>", self._on_pointer)
        self.bind("<B1-Motion>", self._on_pointer)

    def update_theme(self, bg):
        self._bg = bg
        super().configure(bg=bg)
        self._draw()

    def _on_pointer(self, event):
        pad = self.s(8)
        usable = max(1, self._cw - pad * 2)
        ratio = max(0.0, min(1.0, (event.x - pad) / usable))
        val = int(round(self.from_ + ratio * (self.to - self.from_)))
        if val != self._value:
            self._value = val
            self._draw()
            if self.command:
                self.command(val)

    def _draw(self):
        self.delete("all")
        th = self.theme_fn()
        pad = self.s(8)
        cy = self._ch // 2
        track_h = max(3, self.s(4))
        usable = max(1, self._cw - pad * 2)
        ratio = (self._value - self.from_) / max(1, (self.to - self.from_))
        kx = pad + int(usable * ratio)

        # Inactive track
        self.create_line(pad, cy, self._cw - pad, cy, width=track_h, fill=th["toggle_off"], capstyle="round")
        # Active track
        self.create_line(pad, cy, kx, cy, width=track_h, fill=th["accent"], capstyle="round")
        # Thumb
        tr = self.s(7)
        self.create_oval(kx - tr, cy - tr, kx + tr, cy + tr, fill="#FFFFFF", outline=th["accent"], width=max(1, self.s(2)))


class UpdateCornerDialog(tk.Toplevel):
    """Fluent 2.0 update notification card anchored above the taskbar."""

    def __init__(self, parent_panel, update_info):
        super().__init__(parent_panel.root)
        self.parent_panel = parent_panel
        self.update_info = update_info
        self.updater = parent_panel.updater
        self.s = parent_panel.s
        self.cache = parent_panel.cache

        self.title(t("update_available_title"))
        self.overrideredirect(True)
        self.attributes("-topmost", True)

        self.win_width = self.s(420)
        self.win_height = self.s(280)
        self._position_in_corner()
        self._build_ui()
        _apply_dwm_style(self, dark=(self.parent_panel.theme_name == "dark"), rounded=True)

    def _position_in_corner(self):
        left, top, right, bottom = _get_work_area(self)
        x = max(left + 12, right - self.win_width - self.s(16))
        y = max(top + 12, bottom - self.win_height - self.s(54))
        self.geometry(f"{self.win_width}x{self.win_height}+{x}+{y}")

    def _build_ui(self):
        for widget in self.winfo_children():
            widget.destroy()

        th = self.parent_panel.theme()
        s = self.s
        self.configure(bg=th["border"])

        card = tk.Frame(self, bg=th["bg"], highlightthickness=0, bd=0)
        card.pack(fill="both", expand=True, padx=1, pady=1)

        # Semantic top accent bar
        tk.Frame(card, bg=th["danger"], height=s(3)).pack(fill="x")

        # Header
        hdr = tk.Frame(card, bg=th["surface"], padx=s(16), pady=s(12))
        hdr.pack(fill="x")

        dot = tk.Canvas(hdr, width=s(10), height=s(10), bg=th["surface"], highlightthickness=0, bd=0)
        dot.create_oval(1, 1, s(9), s(9), fill=th["danger"], outline="")
        dot.pack(side="left", padx=(0, s(8)))

        tk.Label(
            hdr,
            text=t("update_available_title").replace("🚀 ", ""),
            fg=th["text"],
            bg=th["surface"],
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left")

        lang_frame = tk.Frame(hdr, bg=th["surface"])
        lang_frame.pack(side="right")
        for l_code, l_label in (("uz", "UZ"), ("ru", "RU"), ("en", "EN")):
            is_act = get_language() == l_code
            btn = PillButton(
                lang_frame, self.cache, text=l_label, height=s(22), radius=s(6),
                font=("Segoe UI", 7, "bold"), pad_x=s(7), bg_outer=th["surface"],
                fill=th["accent"] if is_act else th["surface_alt"],
                hover_fill=th["accent_hover"] if is_act else th["surface_hover"],
                fg=th["accent_fg"] if is_act else th["text_secondary"],
                command=lambda c=l_code: self.on_lang_click(c),
            )
            btn.pack(side="left", padx=s(2))

        # Body
        body = tk.Frame(card, bg=th["bg"], padx=s(16), pady=s(12))
        body.pack(fill="both", expand=True)

        ver_text = t("update_version_label", new_ver=self.update_info.tag_name, cur_ver=CURRENT_VERSION)
        tk.Label(
            body,
            text=ver_text,
            fg=th["badge_fg"],
            bg=th["bg"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(0, s(8)))

        warn_box = tk.Frame(body, bg=th["danger_soft"], padx=s(10), pady=s(8))
        warn_box.pack(fill="x", pady=(0, s(8)))
        tk.Label(
            warn_box,
            text=t("update_paused_warning"),
            fg=th["danger_fg"],
            bg=th["danger_soft"],
            font=("Segoe UI", 8, "bold"),
            wraplength=self.win_width - s(64),
            justify="left",
        ).pack(anchor="w")

        self.status_lbl = tk.Label(
            body,
            text=t("locked_desc"),
            fg=th["text_secondary"],
            bg=th["bg"],
            font=("Segoe UI", 8),
            wraplength=self.win_width - s(38),
            justify="left",
        )
        self.status_lbl.pack(anchor="w", pady=(0, s(8)))

        self.progress_cv = tk.Canvas(
            body, width=self.win_width - s(36), height=s(8),
            bg=th["bg"], highlightthickness=0, bd=0,
        )
        self._progress_pct = 0

        # Footer
        actions = tk.Frame(card, bg=th["surface"], padx=s(16), pady=s(12))
        actions.pack(fill="x", side="bottom")

        self.btn_download = PillButton(
            actions,
            self.cache,
            text=t("update_download_btn").replace("📥 ", ""),
            height=s(34),
            radius=s(8),
            font=("Segoe UI", 9, "bold"),
            pad_x=s(16),
            bg_outer=th["surface"],
            fill=th["success"],
            hover_fill="#059669",
            fg="#FFFFFF",
            min_width=self.win_width - s(36),
            command=self.start_download,
        )
        self.btn_download.pack(fill="x")

    def _draw_progress(self, percent):
        th = self.parent_panel.theme()
        cv = self.progress_cv
        cv.delete("all")
        w = int(cv["width"])
        h = int(cv["height"])
        r = h // 2
        cv.create_line(r, r, w - r, r, width=h, fill=th["surface_alt"], capstyle="round")
        fill_w = int((w - h) * max(0.0, min(1.0, percent / 100.0)))
        if fill_w > 0:
            cv.create_line(r, r, r + fill_w, r, width=h, fill=th["accent"], capstyle="round")

    def on_lang_click(self, lang_code):
        self.parent_panel.change_language(lang_code)
        self._build_ui()

    def start_download(self):
        asset = self.update_info.get_platform_asset()
        if not asset:
            self.status_lbl.configure(text=t("update_error", err="Asset not found"), fg=self.parent_panel.theme()["danger"])
            return

        th = self.parent_panel.theme()
        self.btn_download.configure_style(enabled=False, fill=th["toggle_off"], cursor="arrow")
        self.progress_cv.pack(fill="x", pady=(s(2), s(4)))
        self._draw_progress(0)

        def on_prog(percent, received, total):
            def _ui():
                if not self.winfo_exists():
                    return
                rec_mb = f"{received / (1024 * 1024):.1f} MB"
                tot_mb = f"{total / (1024 * 1024):.1f} MB"
                self.status_lbl.configure(
                    text=t("update_downloading", percent=percent, received=rec_mb, total=tot_mb),
                    fg=self.parent_panel.theme()["badge_fg"],
                )
                self._draw_progress(percent)
            self.after(0, _ui)

        def on_done(dest_path):
            def _ui():
                if not self.winfo_exists():
                    return
                self._draw_progress(100)
                self.status_lbl.configure(text=t("update_launching"), fg=self.parent_panel.theme()["success"])
                self.after(900, lambda: self._launch_and_exit(dest_path))
            self.after(0, _ui)

        def on_err(err_msg):
            def _ui():
                if not self.winfo_exists():
                    return
                cur_th = self.parent_panel.theme()
                self.status_lbl.configure(text=t("update_error", err=err_msg), fg=cur_th["danger"])
                self.btn_download.configure_style(
                    text=t("update_retry"), enabled=True,
                    fill=cur_th["danger"], hover_fill=cur_th["danger_hover"], cursor="hand2"
                )
            self.after(0, _ui)

        self.updater.download_and_install(
            asset=asset, on_progress=on_prog, on_complete=on_done, on_error=on_err
        )

    def _launch_and_exit(self, installer_path):
        try:
            self.updater.launch_installer(installer_path)
        except Exception as e:
            print("Installer launch error:", e)
        if self.parent_panel.on_exit:
            self.parent_panel.on_exit()
        else:
            self.parent_panel.root.destroy()
            sys.exit(0)


class SettingsDialog(tk.Toplevel):
    """Modern Windows 11 Fluent Settings & Alphabet Rules Dialog with live theme/language switching."""

    def __init__(self, parent_panel):
        super().__init__(parent_panel.root)
        self.parent_panel = parent_panel
        self.s = parent_panel.s
        self.cache = parent_panel.cache
        self._icon_img = None

        self.title(t("settings_title"))
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.bind("<Escape>", lambda e: self.destroy())

        self.win_w = self.s(500)
        self.win_h = self.s(540)
        self._build_ui()
        self._place_near_dock()
        _apply_dwm_style(self, dark=(self.parent_panel.theme_name == "dark"), rounded=True)

        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_icon.ico")
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

    def _place_near_dock(self):
        self.update_idletasks()
        w = max(self.win_w, self.winfo_reqwidth())
        h = max(self.win_h, self.winfo_reqheight())
        left, top, right, bottom = _get_work_area(self)

        dock_x = self.parent_panel.root.winfo_x()
        dock_y = self.parent_panel.root.winfo_y()
        x = max(left + 12, min(right - w - 12, dock_x + self.parent_panel.root.winfo_width() - w))
        y = dock_y - h - self.s(12)
        if y < top + 12:
            y = min(bottom - h - 12, max(top + 12, (top + bottom - h) // 2))
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _load_logo(self, size):
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        for candidate in (
            os.path.join(base, "app_icon.png"),
            os.path.join(os.path.dirname(sys.executable), "app_icon.png"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_icon.png"),
        ):
            if os.path.exists(candidate):
                try:
                    im = Image.open(candidate).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
                    self._icon_img = ImageTk.PhotoImage(im)
                    return self._icon_img
                except Exception:
                    pass
        return None

    def _build_ui(self):
        from utils import is_autostart_enabled, set_autostart

        for w in self.winfo_children():
            w.destroy()

        th = self.parent_panel.theme()
        s = self.s
        self.configure(bg=th["bg"])

        outer = tk.Frame(self, bg=th["bg"], padx=s(16), pady=s(12))
        outer.pack(fill="both", expand=True)

        # ---- 1. Header Card ----
        hdr = tk.Frame(outer, bg=th["surface"], padx=s(14), pady=s(10),
                       highlightbackground=th["border"], highlightthickness=1)
        hdr.pack(fill="x", pady=(0, s(10)))

        logo = self._load_logo(s(46))
        if logo:
            tk.Label(hdr, image=logo, bg=th["surface"], bd=0).pack(side="left", padx=(0, s(12)))

        hdr_text = tk.Frame(hdr, bg=th["surface"])
        hdr_text.pack(side="left", fill="x", expand=True)

        title_row = tk.Frame(hdr_text, bg=th["surface"])
        title_row.pack(anchor="w")

        tk.Label(
            title_row,
            text=t("app_title"),
            font=("Segoe UI", 14, "bold"),
            fg=th["text"],
            bg=th["surface"],
        ).pack(side="left")

        ver_badge = PillButton(
            title_row, self.cache, text=f"v{CURRENT_VERSION}", height=s(20), radius=s(10),
            font=("Consolas", 8, "bold"), pad_x=s(8), bg_outer=th["surface"],
            fill=th["accent_soft"], fg=th["badge_fg"], cursor="arrow",
        )
        ver_badge.pack(side="left", padx=(s(8), 0))

        tk.Label(
            hdr_text,
            text=f"{t('org_name')}\n{t('dept_name')}",
            font=("Segoe UI", 8),
            fg=th["text_secondary"],
            bg=th["surface"],
            justify="left",
        ).pack(anchor="w", pady=(s(2), 0))

        # ---- 2. Appearance & System Card ----
        tk.Label(
            outer,
            text=t("section_appearance").upper(),
            font=("Segoe UI", 7, "bold"),
            fg=th["text_muted"],
            bg=th["bg"],
        ).pack(anchor="w", padx=s(4), pady=(0, s(4)))

        opt_card = tk.Frame(outer, bg=th["surface"], padx=s(14), pady=s(8),
                            highlightbackground=th["border"], highlightthickness=1)
        opt_card.pack(fill="x", pady=(0, s(10)))

        # Theme row
        theme_row = tk.Frame(opt_card, bg=th["surface"])
        theme_row.pack(fill="x", pady=(0, s(6)))
        tk.Label(
            theme_row, text=t("theme_label"), bg=th["surface"], fg=th["text"],
            font=("Segoe UI", 9),
        ).pack(side="left")

        theme_btns = tk.Frame(theme_row, bg=th["surface"])
        theme_btns.pack(side="right")
        for t_code, t_key in (("dark", "theme_dark"), ("light", "theme_light")):
            active = self.parent_panel.theme_name == t_code
            btn = PillButton(
                theme_btns, self.cache, text=t(t_key), height=s(26), radius=s(7),
                font=("Segoe UI", 8, "bold"), pad_x=s(12), bg_outer=th["surface"],
                fill=th["accent"] if active else th["surface_alt"],
                hover_fill=th["accent_hover"] if active else th["surface_hover"],
                fg=th["accent_fg"] if active else th["text_secondary"],
                command=lambda c=t_code: self._switch_theme(c),
            )
            btn.pack(side="left", padx=s(2))

        tk.Frame(opt_card, bg=th["divider"], height=1).pack(fill="x", pady=s(2))

        # Language row
        lang_row = tk.Frame(opt_card, bg=th["surface"])
        lang_row.pack(fill="x", pady=s(5))
        tk.Label(
            lang_row, text=t("tray_language"), bg=th["surface"], fg=th["text"],
            font=("Segoe UI", 9),
        ).pack(side="left")

        lang_btns = tk.Frame(lang_row, bg=th["surface"])
        lang_btns.pack(side="right")
        for l_code, l_name in LANGUAGES.items():
            active = get_language() == l_code
            btn = PillButton(
                lang_btns, self.cache, text=l_name, height=s(26), radius=s(7),
                font=("Segoe UI", 8, "bold"), pad_x=s(9), bg_outer=th["surface"],
                fill=th["accent"] if active else th["surface_alt"],
                hover_fill=th["accent_hover"] if active else th["surface_hover"],
                fg=th["accent_fg"] if active else th["text_secondary"],
                command=lambda c=l_code: self._switch_lang(c),
            )
            btn.pack(side="left", padx=s(2))

        tk.Frame(opt_card, bg=th["divider"], height=1).pack(fill="x", pady=s(2))

        # Autostart row
        auto_row = tk.Frame(opt_card, bg=th["surface"])
        auto_row.pack(fill="x", pady=s(5))
        tk.Label(
            auto_row, text=t("autostart_short"), bg=th["surface"], fg=th["text"],
            font=("Segoe UI", 9),
        ).pack(side="left")

        autostart_var = tk.BooleanVar(value=is_autostart_enabled())

        def on_auto_toggle():
            val = bool(autostart_var.get())
            set_autostart(val)
            self.parent_panel.config["autostart"] = val
            save_config(self.parent_panel.config)

        sw = ToggleSwitch(auto_row, autostart_var, self.parent_panel.theme, s, command=on_auto_toggle, bg=th["surface"])
        sw.pack(side="right")

        tk.Frame(opt_card, bg=th["divider"], height=1).pack(fill="x", pady=s(2))

        # Opacity row
        op_row = tk.Frame(opt_card, bg=th["surface"])
        op_row.pack(fill="x", pady=(s(5), s(2)))
        tk.Label(
            op_row, text=t("opacity_label"), bg=th["surface"], fg=th["text"],
            font=("Segoe UI", 9),
        ).pack(side="left")

        cur_op = int(round(self.parent_panel.config.get("opacity", 0.96) * 100))
        op_val_lbl = tk.Label(
            op_row, text=f"{cur_op}%", bg=th["surface"], fg=th["badge_fg"],
            font=("Consolas", 9, "bold"), width=4, anchor="e",
        )
        op_val_lbl.pack(side="right")

        def on_op_change(val):
            alpha = max(0.60, min(1.0, float(val) / 100.0))
            op_val_lbl.configure(text=f"{int(val)}%")
            self.parent_panel.root.attributes("-alpha", alpha)
            self.parent_panel.config["opacity"] = alpha
            save_config(self.parent_panel.config)

        slider = FluentSlider(
            op_row, from_=60, to=100, value=cur_op, width=s(155), height=s(24),
            theme_fn=self.parent_panel.theme, scale_fn=s, command=on_op_change, bg=th["surface"],
        )
        slider.pack(side="right", padx=(0, s(8)))

        # ---- 3. Alphabet Rules Card ----
        tk.Label(
            outer,
            text=t("section_rules").upper(),
            font=("Segoe UI", 7, "bold"),
            fg=th["text_muted"],
            bg=th["bg"],
        ).pack(anchor="w", padx=s(4), pady=(0, s(4)))

        rules_card = tk.Frame(outer, bg=th["surface"], padx=s(14), pady=s(8),
                              highlightbackground=th["border"], highlightthickness=1)
        rules_card.pack(fill="x", pady=(0, s(8)))

        rules_grid = [
            ("sh", "ş", "shabnam → şabnam"),
            ("ch", "ç", "choy → çoy"),
            ("oʻ / o'", "ö", "o'zbek → özbek"),
            ("gʻ / g'", "ğ", "g'alaba → ğalaba"),
            ("Кирилл", "Ш", "shanba → шанба"),
        ]
        for idx, (src, dst, example) in enumerate(rules_grid):
            row = tk.Frame(rules_card, bg=th["surface"])
            row.pack(fill="x", pady=s(2))

            PillButton(
                row, self.cache, text=src, height=s(21), radius=s(5),
                font=("Consolas", 8, "bold"), pad_x=s(7), bg_outer=th["surface"],
                fill=th["surface_alt"], fg=th["text"], min_width=s(64), cursor="arrow",
            ).pack(side="left")

            tk.Label(row, text="→", fg=th["text_muted"], bg=th["surface"],
                     font=("Segoe UI", 9, "bold"), padx=s(6)).pack(side="left")

            PillButton(
                row, self.cache, text=dst, height=s(21), radius=s(5),
                font=("Segoe UI", 9, "bold"), pad_x=s(8), bg_outer=th["surface"],
                fill=th["accent_soft"], fg=th["badge_fg"], min_width=s(34), cursor="arrow",
            ).pack(side="left")

            tk.Label(
                row, text=example, fg=th["text_secondary"], bg=th["surface"],
                font=("Consolas", 8),
            ).pack(side="right")

        # Hotkey hint line
        tk.Label(
            outer,
            text=t("hotkey_hint").replace("💡 ", ""),
            font=("Segoe UI", 8),
            fg=th["text_secondary"],
            bg=th["bg"],
        ).pack(anchor="center", pady=(s(2), s(10)))

        # ---- 4. Utility & Footer Actions ----
        util_row = tk.Frame(outer, bg=th["bg"])
        util_row.pack(fill="x", side="bottom")

        PillButton(
            util_row, self.cache, text=t("check_updates_btn"), height=s(32), radius=s(8),
            font=("Segoe UI", 8, "bold"), pad_x=s(12), bg_outer=th["bg"],
            fill=th["surface_alt"], hover_fill=th["surface_hover"], fg=th["badge_fg"],
            border=th["border"],
            command=lambda: [self.destroy(), self.parent_panel.check_for_updates_manual()],
        ).pack(side="left")

        PillButton(
            util_row, self.cache, text="GitHub", height=s(32), radius=s(8),
            font=("Segoe UI", 8, "bold"), pad_x=s(11), bg_outer=th["bg"],
            fill=th["surface_alt"], hover_fill=th["surface_hover"], fg=th["text_secondary"],
            border=th["border"],
            command=lambda: webbrowser.open(GITHUB_URL),
        ).pack(side="left", padx=(s(6), 0))

        if self.parent_panel.on_exit:
            PillButton(
                util_row, self.cache, text=t("tray_exit"), height=s(32), radius=s(8),
                font=("Segoe UI", 8, "bold"), pad_x=s(12), bg_outer=th["bg"],
                fill=th["danger_soft"], hover_fill=th["danger"], fg=th["danger_fg"],
                command=self.parent_panel.on_exit,
            ).pack(side="right")

        PillButton(
            util_row, self.cache, text=t("close_btn"), height=s(32), radius=s(8),
            font=("Segoe UI", 8, "bold"), pad_x=s(16), bg_outer=th["bg"],
            fill=th["accent"], hover_fill=th["accent_hover"], fg=th["accent_fg"],
            command=self.destroy,
        ).pack(side="right", padx=(0, s(6)))

    def _switch_theme(self, theme_name):
        self.parent_panel.set_theme(theme_name)
        self._build_ui()
        _apply_dwm_style(self, dark=(theme_name == "dark"), rounded=True)

    def _switch_lang(self, lang_code):
        self.parent_panel.change_language(lang_code)
        self.title(t("settings_title"))
        self._build_ui()


class TaskbarStripPanel:
    """Windows 11 Fluent 2.0 Taskbar Dock Panel (non-focus-stealing, DPI-aware, dark/light)."""

    def __init__(self, root, engine, on_mode_changed=None, on_exit=None, on_language_changed=None):
        self.root = root
        self.engine = engine
        self.on_mode_changed = on_mode_changed
        self.on_exit = on_exit
        self.on_language_changed = on_language_changed

        self.config = load_config()
        set_language(self.config.get("language", "uz"))
        self.theme_name = self.config.get("theme", "dark")
        if self.theme_name not in THEMES:
            self.theme_name = "dark"

        self.updater = UpdateChecker(CURRENT_VERSION)
        self.update_corner_dlg = None
        self.settings_dlg = None
        self.main_card = None
        self.is_locked = False
        self.update_info = None
        self.cache = RoundedAssetCache()
        self.tooltips = []

        self.mode_var = tk.StringVar(value=self.config.get("mode", "yangi"))
        self.engine.set_mode(self.mode_var.get())
        self.is_compact = bool(self.config.get("compact", False))

        # Compute display scale factor cleanly
        try:
            dpi = self.root.winfo_fpixels("1i")
            self.dpi_scale = max(1.0, min(2.25, dpi / 96.0))
        except Exception:
            self.dpi_scale = 1.0

        self.panel_height = self.s(42)

        self._setup_window()
        self._build_ui()
        self._bind_context_menu()
        self._apply_window_effects()

    def s(self, px):
        return max(1, int(round(px * self.dpi_scale)))

    def theme(self):
        return THEMES.get(self.theme_name, THEMES["dark"])

    def _apply_window_effects(self):
        _apply_dwm_style(self.root, dark=(self.theme_name == "dark"), rounded=True)
        _make_non_activating(self.root)

    def _get_dock_position(self, width):
        offset_x = int(self.config.get("pos_offset_x", 0))
        left, top, right, bottom = _get_work_area(self.root)

        if OS_SYSTEM == "Windows":
            base_x = right - width - self.s(14)
            y = max(top + 8, bottom - self.panel_height - self.s(8))
        elif OS_SYSTEM == "Darwin":
            base_x = right - width - self.s(20)
            y = max(top + 8, bottom - self.panel_height - self.s(75))
        else:
            base_x = right - width - self.s(16)
            y = max(top + 8, bottom - self.panel_height - self.s(48))

        x = max(left + 8, min(right - width - 8, base_x + offset_x))
        return x, y

    def _setup_window(self):
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", max(0.60, min(1.0, float(self.config.get("opacity", 0.96)))))
        self.root.configure(bg=self.theme()["border"])

    def _fit_and_position(self):
        self.root.update_idletasks()
        req_w = max(self.s(180), self.root.winfo_reqwidth())
        x, y = self._get_dock_position(req_w)
        self.root.geometry(f"{req_w}x{self.panel_height}+{x}+{y}")

    def _build_ui(self):
        # Only destroy the dock container; NEVER destroy child Toplevel dialogs!
        if self.main_card is not None and self.main_card.winfo_exists():
            self.main_card.destroy()
        self.tooltips.clear()
        self.cache.clear()

        th = self.theme()
        s = self.s
        border_col = th["danger"] if self.is_locked else th["border"]
        self.root.configure(bg=border_col)

        # Inner surface container (1px crisp hairline border via root bg)
        self.main_card = tk.Frame(self.root, bg=th["bg"], bd=0, highlightthickness=0)
        self.main_card.pack(fill="both", expand=True, padx=1, pady=1)

        row = tk.Frame(self.main_card, bg=th["bg"], padx=s(6), pady=s(4))
        row.pack(fill="both", expand=True)

        # 1. Drag Grip (dedicated drag handle so brand click never misfires)
        self.grip_cv = tk.Canvas(row, width=s(10), height=s(20), bg=th["bg"],
                                 highlightthickness=0, bd=0, cursor="fleur")
        self.grip_cv.pack(side="left", padx=(s(2), s(4)))
        for gx in (s(2), s(6)):
            for gy in (s(4), s(9), s(14)):
                self.grip_cv.create_oval(gx, gy, gx + s(2), gy + s(2), fill=th["text_muted"], outline="")
        self._bind_drag(self.grip_cv)
        self.tooltips.append(FluentTooltip(self.grip_cv, lambda: t("tip_drag"), self.theme, self.s))

        # 2. Brand badge (status dot + NamDPI)
        self.brand_frame = tk.Frame(row, bg=th["bg"], cursor="hand2")
        self.brand_frame.pack(side="left", padx=(0, s(6)))

        self.dot_cv = tk.Canvas(self.brand_frame, width=s(10), height=s(10), bg=th["bg"],
                                highlightthickness=0, bd=0, cursor="hand2")
        self.dot_cv.pack(side="left", padx=(0, s(5)))

        self.title_lbl = tk.Label(
            self.brand_frame,
            text="NamDPI",
            fg=th["text"],
            bg=th["bg"],
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        )
        self.title_lbl.pack(side="left")

        for bw in (self.brand_frame, self.dot_cv, self.title_lbl):
            bw.bind("<Button-1>", lambda e: self.on_brand_click())
        self.tooltips.append(FluentTooltip(self.brand_frame, lambda: t("tip_brand"), self.theme, self.s))

        # Subtle vertical divider
        tk.Frame(row, bg=th["divider"], width=1, height=s(20)).pack(side="left", padx=(s(2), s(6)))

        # 3. Mode segmented control (full mode)
        self.modes_track = tk.Frame(row, bg=th["surface"], padx=s(3), pady=s(2),
                                    highlightbackground=th["border"], highlightthickness=1)
        self.buttons = {}
        for code in ("yangi", "kril", "lotin", "off"):
            btn = PillButton(
                self.modes_track,
                self.cache,
                text=t(f"mode_{code}"),
                height=s(24),
                radius=s(7),
                font=("Segoe UI", 8, "bold"),
                pad_x=s(9),
                bg_outer=th["surface"],
                fill=th["surface"],
                hover_fill=th["surface_hover"],
                fg=th["text_secondary"],
                command=lambda m=code: self.select_mode(m),
            )
            btn.pack(side="left", padx=s(1))
            self.buttons[code] = btn

        # Compact single-pill mode switcher
        self.compact_badge = PillButton(
            row,
            self.cache,
            text=t(f"mode_{self.mode_var.get()}"),
            height=s(26),
            radius=s(8),
            font=("Segoe UI", 8, "bold"),
            pad_x=s(10),
            bg_outer=th["bg"],
            fill=MODE_STYLES["yangi"]["bg"],
            hover_fill=MODE_STYLES["yangi"]["hover"],
            fg=MODE_STYLES["yangi"]["fg"],
            command=self.cycle_mode,
        )

        if self.is_compact:
            self.compact_badge.pack(side="left", padx=(0, s(4)))
        else:
            self.modes_track.pack(side="left", padx=(0, s(4)))

        # Divider before right utility cluster
        tk.Frame(row, bg=th["divider"], width=1, height=s(20)).pack(side="left", padx=(s(2), s(5)))

        # 4. Right utility controls
        self.ctrl_frame = tk.Frame(row, bg=th["bg"])
        self.ctrl_frame.pack(side="right")

        if not self.is_compact:
            self.lang_badge = PillButton(
                self.ctrl_frame, self.cache, text=get_language().upper(),
                height=s(24), radius=s(6), font=("Segoe UI", 7, "bold"), pad_x=s(7),
                bg_outer=th["bg"], fill=th["surface_alt"], hover_fill=th["surface_hover"],
                fg=th["badge_fg"], border=th["border"], command=self.cycle_language,
            )
            self.lang_badge.pack(side="left", padx=s(2))
            self.tooltips.append(FluentTooltip(self.lang_badge, lambda: t("tip_lang"), self.theme, self.s))

            self.hotkey_badge = PillButton(
                self.ctrl_frame, self.cache, text="F8",
                height=s(24), radius=s(6), font=("Consolas", 7, "bold"), pad_x=s(7),
                bg_outer=th["bg"], fill=th["surface_alt"], hover_fill=th["surface_hover"],
                fg=th["text_secondary"], border=th["border"], command=self.cycle_mode,
            )
            self.hotkey_badge.pack(side="left", padx=s(2))
            self.tooltips.append(FluentTooltip(self.hotkey_badge, lambda: t("tip_hotkey"), self.theme, self.s))

            theme_glyph = "☀" if self.theme_name == "dark" else "☾"
            self.btn_theme = PillButton(
                self.ctrl_frame, self.cache, text=theme_glyph,
                height=s(24), radius=s(6), font=("Segoe UI Symbol", 9), pad_x=s(6),
                bg_outer=th["bg"], fill=th["bg"], hover_fill=th["surface_hover"],
                fg=th["text_secondary"], command=self.toggle_theme,
            )
            self.btn_theme.pack(side="left", padx=s(1))
            self.tooltips.append(FluentTooltip(self.btn_theme, lambda: t("tip_theme"), self.theme, self.s))

            self.btn_settings = PillButton(
                self.ctrl_frame, self.cache, text="⚙",
                height=s(24), radius=s(6), font=("Segoe UI Symbol", 10), pad_x=s(6),
                bg_outer=th["bg"], fill=th["bg"], hover_fill=th["surface_hover"],
                fg=th["text_secondary"], command=self.show_about_dialog,
            )
            self.btn_settings.pack(side="left", padx=s(1))
            self.tooltips.append(FluentTooltip(self.btn_settings, lambda: t("tip_settings"), self.theme, self.s))
        else:
            self.lang_badge = None

        self.btn_compact = PillButton(
            self.ctrl_frame, self.cache, text="»" if self.is_compact else "«",
            height=s(24), radius=s(6), font=("Segoe UI", 9, "bold"), pad_x=s(6),
            bg_outer=th["bg"], fill=th["bg"], hover_fill=th["surface_hover"],
            fg=th["text_secondary"], command=self.toggle_compact,
        )
        self.btn_compact.pack(side="left", padx=s(1))
        self.tooltips.append(FluentTooltip(self.btn_compact, lambda: t("tip_compact"), self.theme, self.s))

        self.btn_min = PillButton(
            self.ctrl_frame, self.cache, text="—",
            height=s(24), radius=s(6), font=("Segoe UI", 8, "bold"), pad_x=s(6),
            bg_outer=th["bg"], fill=th["bg"], hover_fill=th["danger_soft"],
            fg=th["text_secondary"], command=self.hide_to_tray,
        )
        self.btn_min.pack(side="left", padx=(s(1), 0))
        self.tooltips.append(FluentTooltip(self.btn_min, lambda: t("tip_hide"), self.theme, self.s))

        self._update_ui_state()
        self._fit_and_position()
        self._bind_context_recursive(self.main_card)

    def _bind_context_recursive(self, widget):
        widget.bind("<Button-3>", self._show_context_menu, add="+")
        for child in widget.winfo_children():
            self._bind_context_recursive(child)

    def _bind_context_menu(self):
        self.root.bind("<Button-3>", self._show_context_menu, add="+")

    def _show_context_menu(self, event):
        th = self.theme()
        menu = tk.Menu(
            self.root, tearoff=0,
            bg=th["surface"], fg=th["text"],
            activebackground=th["accent"], activeforeground=th["accent_fg"],
            bd=1, relief="solid",
        )
        for code in ("yangi", "kril", "lotin", "off"):
            prefix = "● " if self.mode_var.get() == code else "   "
            menu.add_command(label=f"{prefix}{t(f'mode_{code}')}", command=lambda m=code: self.select_mode(m))
        menu.add_separator()
        menu.add_command(label=t("theme_dark") if self.theme_name == "light" else t("theme_light"),
                         command=self.toggle_theme)
        menu.add_command(label=t("tray_check_update"), command=self.check_for_updates_manual)
        menu.add_command(label=t("tray_settings"), command=self.show_about_dialog)
        menu.add_command(label=t("tip_hide"), command=self.hide_to_tray)
        if self.on_exit:
            menu.add_separator()
            menu.add_command(label=t("tray_exit"), command=self.on_exit)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _bind_drag(self, widget):
        widget.bind("<ButtonPress-1>", self._start_drag)
        widget.bind("<B1-Motion>", self._on_drag)
        widget.bind("<ButtonRelease-1>", self._stop_drag)

    def _start_drag(self, event):
        self._drag_start_x = event.x_root

    def _on_drag(self, event):
        dx = event.x_root - self._drag_start_x
        self._drag_start_x = event.x_root
        left, _, right, _ = _get_work_area(self.root)
        w = self.root.winfo_width()
        new_x = max(left + 6, min(right - w - 6, self.root.winfo_x() + dx))
        self.root.geometry(f"+{new_x}+{self.root.winfo_y()}")

    def _stop_drag(self, _event):
        _, _, right, _ = _get_work_area(self.root)
        base_x = right - self.root.winfo_width() - self.s(14)
        self.config["pos_offset_x"] = self.root.winfo_x() - base_x
        save_config(self.config)

    def on_brand_click(self):
        if self.is_locked:
            self.show_update_dialog()
        else:
            self.show_about_dialog()

    def toggle_compact(self):
        self.is_compact = not self.is_compact
        self.config["compact"] = self.is_compact
        save_config(self.config)
        self._build_ui()
        self._apply_window_effects()

    def toggle_theme(self):
        self.set_theme("light" if self.theme_name == "dark" else "dark")

    def set_theme(self, theme_name):
        if theme_name not in THEMES:
            return
        self.theme_name = theme_name
        self.config["theme"] = theme_name
        save_config(self.config)
        self._build_ui()
        self._apply_window_effects()

    def select_mode(self, mode):
        if self.is_locked:
            self.show_update_dialog()
            return
        self.mode_var.set(mode)
        self.engine.set_mode(mode)
        self.config["mode"] = mode
        save_config(self.config)
        self._update_ui_state()
        if self.on_mode_changed:
            self.on_mode_changed(mode)

    def cycle_mode(self):
        if self.is_locked:
            self.show_update_dialog()
            return
        order = ["yangi", "kril", "lotin", "off"]
        cur = self.mode_var.get()
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "yangi"
        self.select_mode(nxt)

    def cycle_language(self):
        langs = ["uz", "ru", "en"]
        cur = get_language()
        nxt = langs[(langs.index(cur) + 1) % len(langs)]
        self.change_language(nxt)

    def change_language(self, new_lang):
        set_language(new_lang)
        self.config["language"] = new_lang
        save_config(self.config)
        self.refresh_ui_text()
        if self.on_language_changed:
            self.on_language_changed(new_lang)

    def refresh_ui_text(self):
        self._build_ui()
        self._apply_window_effects()

    def _draw_dot(self, color):
        s = self.s
        self.dot_cv.delete("all")
        self.dot_cv.create_oval(s(1), s(1), s(9), s(9), fill=color, outline="")

    def _update_ui_state(self):
        th = self.theme()
        active = self.mode_var.get()

        if self.is_locked:
            self.root.configure(bg=th["danger"])
            self._draw_dot(th["danger"])
            self.title_lbl.configure(text="NamDPI !", fg=th["danger"])
            for btn in self.buttons.values():
                btn.configure_style(
                    fill=th["surface"], hover_fill=th["surface"], fg=th["text_muted"],
                    enabled=False, cursor="arrow",
                )
            self.compact_badge.configure_style(
                text=t("locked_badge"), fill=th["danger"], hover_fill=th["danger_hover"], fg="#FFFFFF"
            )
            return

        self.root.configure(bg=th["border"])
        st = MODE_STYLES.get(active, MODE_STYLES["yangi"])
        self._draw_dot(st["dot"])
        self.title_lbl.configure(text="NamDPI", fg=th["text"])

        for code, btn in self.buttons.items():
            if code == active:
                mst = MODE_STYLES[code]
                btn.configure_style(
                    fill=mst["bg"], hover_fill=mst["hover"], fg=mst["fg"],
                    enabled=True, cursor="hand2",
                )
            else:
                btn.configure_style(
                    fill=th["surface"], hover_fill=th["surface_hover"], fg=th["text_secondary"],
                    enabled=True, cursor="hand2",
                )

        self.compact_badge.configure_style(
            text=t(f"mode_{active}"), fill=st["bg"], hover_fill=st["hover"], fg=st["fg"]
        )

    # =========================================================================
    # YANGILANISH (UPDATE) BOSHQARUVI
    # =========================================================================

    def set_update_required(self, update_info):
        self.is_locked = True
        self.update_info = update_info
        self.engine.lock("update_required")
        self._update_ui_state()
        self.show_update_dialog()

    def show_update_dialog(self):
        if not self.update_info:
            return
        if self.update_corner_dlg and self.update_corner_dlg.winfo_exists():
            self.update_corner_dlg.deiconify()
            self.update_corner_dlg.lift()
            return
        self.update_corner_dlg = UpdateCornerDialog(self, self.update_info)

    def check_for_updates_manual(self):
        def on_found(info):
            self.root.after(0, lambda: self.set_update_required(info))

        def on_none():
            self.root.after(0, lambda: messagebox.showinfo(
                t("app_title"),
                t("update_up_to_date", cur_ver=CURRENT_VERSION),
            ))

        def on_err(err):
            self.root.after(0, lambda: messagebox.showwarning(
                t("app_title"),
                f"{t('update_check_failed')}\n({err})",
            ))

        self.updater.check_in_background(on_found, on_none, on_err)

    def hide_to_tray(self):
        self.root.withdraw()

    def show_window(self):
        self.root.deiconify()
        self.root.attributes("-topmost", True)
        self._apply_window_effects()

    def show_about_dialog(self):
        if self.settings_dlg and self.settings_dlg.winfo_exists():
            self.settings_dlg.deiconify()
            self.settings_dlg.lift()
            self.settings_dlg.focus_force()
            return
        self.settings_dlg = SettingsDialog(self)
