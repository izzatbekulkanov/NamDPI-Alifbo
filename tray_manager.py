# -*- coding: utf-8 -*-
"""
NamDPI alifbo - System Tray menejeri (Fluent 2.0 yuqori aniqlikdagi belgilar)
Namangan davlat pedagogika instituti
Raqamli ta'lim texnologiyalari markazi (NamDPI RTTM)
"""

import threading
from PIL import Image, ImageDraw, ImageFont
import pystray
from pystray import MenuItem as item

from i18n import t, get_language


def create_mode_icon_image(mode, is_locked=False):
    """
    256x256 o'lchamda chizib, 64x64 ga LANCZOS bilan kichraytiradi.
    Windows 11 high-DPI tray panelida tiniq va zamonaviy ko'rinadi.
    """
    canvas_size = 256
    img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    palette = {
        "yangi": ((14, 116, 144, 255), (34, 211, 238, 255), (236, 254, 255, 255), "Ö"),
        "kril":  ((180, 83, 9, 255),   (251, 191, 36, 255), (255, 251, 235, 255), "Ў"),
        "lotin": ((4, 120, 87, 255),   (52, 211, 153, 255), (236, 253, 245, 255), "Oʻ"),
        "off":   ((30, 41, 59, 255),   (100, 116, 139, 255),(203, 213, 225, 255), "×"),
    }

    if is_locked:
        bg_fill = (127, 29, 29, 255)
        border_col = (248, 113, 113, 255)
        fg_col = (254, 242, 242, 255)
        text = "!"
    else:
        bg_fill, border_col, fg_col, text = palette.get(mode, palette["yangi"])

    pad = 10
    radius = 60
    draw.rounded_rectangle(
        [pad, pad, canvas_size - pad - 1, canvas_size - pad - 1],
        radius=radius,
        fill=bg_fill,
        outline=border_col,
        width=12,
    )

    # Top subtle glass sheen
    sheen = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(sheen)
    sdraw.rounded_rectangle(
        [pad + 14, pad + 14, canvas_size - pad - 15, int(canvas_size * 0.46)],
        radius=max(12, radius - 16),
        fill=(255, 255, 255, 28),
    )
    img = Image.alpha_composite(img, sheen)
    draw = ImageDraw.Draw(img)

    font_size = 138 if text in ("Ö", "Ў", "!", "×") else 108
    font = None
    for fn in ("segoeuib.ttf", "segoeui.ttf", "arialbd.ttf", "arial.ttf"):
        try:
            font = ImageFont.truetype(fn, font_size)
            break
        except Exception:
            continue
    if not font:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (canvas_size - tw) // 2 - bbox[0]
    y = (canvas_size - th) // 2 - bbox[1] - 4
    draw.text((x, y), text, font=font, fill=fg_col)

    return img.resize((64, 64), Image.Resampling.LANCZOS)


class TrayManager:
    def __init__(self, panel, engine, on_exit):
        self.panel = panel
        self.engine = engine
        self.on_exit = on_exit
        self.icon = None

    def create_menu(self):
        def set_mode_cb(m):
            return lambda: self.panel.root.after(0, lambda: self.set_mode(m))

        def is_mode(m):
            return lambda itm: self.panel.mode_var.get() == m

        def set_lang_cb(l):
            return lambda: self.panel.root.after(0, lambda: self.panel.change_language(l))

        def is_lang(l):
            return lambda itm: get_language() == l

        def set_theme_cb(th):
            return lambda: self.panel.root.after(0, lambda: self.panel.set_theme(th))

        def is_theme(th):
            return lambda itm: self.panel.theme_name == th

        return pystray.Menu(
            item(t("app_title"), None, enabled=False),
            item(t("tray_toggle"), lambda: self.panel.root.after(0, self.toggle_panel), default=True),
            pystray.Menu.SEPARATOR,
            item(t("tray_mode_yangi"), set_mode_cb("yangi"), checked=is_mode("yangi")),
            item(t("tray_mode_kril"), set_mode_cb("kril"), checked=is_mode("kril")),
            item(t("tray_mode_lotin"), set_mode_cb("lotin"), checked=is_mode("lotin")),
            item(t("tray_mode_off"), set_mode_cb("off"), checked=is_mode("off")),
            pystray.Menu.SEPARATOR,
            item(t("theme_label").rstrip(":"), pystray.Menu(
                item(t("theme_dark"), set_theme_cb("dark"), checked=is_theme("dark")),
                item(t("theme_light"), set_theme_cb("light"), checked=is_theme("light")),
            )),
            item(t("tray_language"), pystray.Menu(
                item("Oʻzbekcha", set_lang_cb("uz"), checked=is_lang("uz")),
                item("Русский", set_lang_cb("ru"), checked=is_lang("ru")),
                item("English", set_lang_cb("en"), checked=is_lang("en")),
            )),
            item(t("tray_check_update"), lambda: self.panel.root.after(0, self.panel.check_for_updates_manual)),
            pystray.Menu.SEPARATOR,
            item(t("tray_settings"), lambda: self.panel.root.after(0, self.panel.show_about_dialog)),
            item(t("tray_exit"), lambda: self.panel.root.after(0, self.exit_app)),
        )

    def set_mode(self, mode):
        self.panel.select_mode(mode)
        self.update_icon(mode)

    def update_menu(self):
        if self.icon:
            try:
                self.icon.menu = self.create_menu()
            except Exception as e:
                print("Tray menu update error:", e)

    def update_icon(self, mode=None):
        if self.icon:
            try:
                cur_mode = mode or self.panel.mode_var.get()
                is_locked = getattr(self.panel, "is_locked", False)
                self.icon.icon = create_mode_icon_image(cur_mode, is_locked=is_locked)
                mode_title = t(f"mode_{cur_mode}")
                if is_locked:
                    self.icon.title = f"NamDPI alifbo - {t('locked_badge')}"
                else:
                    self.icon.title = f"NamDPI alifbo - {mode_title}"
            except Exception as e:
                print("Tray update error:", e)

    def toggle_panel(self):
        if self.panel.root.state() == "withdrawn":
            self.panel.show_window()
        else:
            self.panel.hide_to_tray()

    def run(self):
        cur_mode = self.panel.mode_var.get()
        initial_image = create_mode_icon_image(cur_mode)
        self.icon = pystray.Icon(
            "NamDPI_Alifbo",
            initial_image,
            "NamDPI alifbo (Namangan davlat pedagogika instituti)",
            menu=self.create_menu(),
        )
        self.icon.run()

    def start_in_thread(self):
        thr = threading.Thread(target=self.run, daemon=True)
        thr.start()
        return thr

    def exit_app(self):
        if self.icon:
            self.icon.stop()
        if self.on_exit:
            self.on_exit()
