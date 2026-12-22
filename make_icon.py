# -*- coding: utf-8 -*-
"""
NamDPI alifbo - Zamonaviy Fluent Icon Generator (4x Supersampled)
Namangan davlat pedagogika instituti
Raqamli ta'lim texnologiyalari markazi (NamDPI RTTM)
"""

from PIL import Image, ImageDraw
import os


def _make_gradient_bg(size, radius, top_rgb, bottom_rgb):
    """Smooth vertical linear gradient inside a rounded square mask."""
    grad = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = grad.load()
    for y in range(size):
        t = y / max(1, size - 1)
        r = int(top_rgb[0] + (bottom_rgb[0] - top_rgb[0]) * t)
        g = int(top_rgb[1] + (bottom_rgb[1] - top_rgb[1]) * t)
        b = int(top_rgb[2] + (bottom_rgb[2] - top_rgb[2]) * t)
        for x in range(size):
            px[x, y] = (r, g, b, 255)

    mask = Image.new("L", (size, size), 0)
    mdraw = ImageDraw.Draw(mask)
    pad = int(size * 0.04)
    mdraw.rounded_rectangle([pad, pad, size - pad - 1, size - pad - 1], radius=radius, fill=255)

    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out, mask, pad


def render_master_icon(master_size=1024):
    """High-resolution master icon with crisp anti-aliased geometry."""
    radius = int(master_size * 0.23)
    img, _, pad = _make_gradient_bg(
        master_size,
        radius,
        top_rgb=(20, 32, 54),      # Deep Sapphire
        bottom_rgb=(11, 18, 32),   # Obsidian Navy
    )

    overlay = Image.new("RGBA", (master_size, master_size), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    # Subtle radial-like top-left cyan glow
    cx_glow, cy_glow = int(master_size * 0.30), int(master_size * 0.22)
    for step in range(18, 0, -1):
        rad = int(master_size * (0.04 * step))
        alpha = int(4 * (19 - step) / 18)
        odraw.ellipse(
            [cx_glow - rad, cy_glow - rad, cx_glow + rad, cy_glow + rad],
            fill=(34, 211, 238, alpha),
        )

    # Crisp inner glass border
    border_w = int(master_size * 0.022)
    odraw.rounded_rectangle(
        [pad, pad, master_size - pad - 1, master_size - pad - 1],
        radius=radius,
        outline=(56, 189, 248, 175),
        width=border_w,
    )

    # Subtle inner inset highlight
    in_pad = int(master_size * 0.085)
    odraw.rounded_rectangle(
        [in_pad, in_pad, master_size - in_pad - 1, master_size - in_pad - 1],
        radius=int(radius * 0.78),
        outline=(255, 255, 255, 26),
        width=int(master_size * 0.01),
    )

    # Central geometric 'Ö' monogram (symbolizing New Uzbek Latin & Cyrillic bridge)
    cx = master_size // 2
    cy = int(master_size * 0.56)
    ring_r = int(master_size * 0.235)
    stroke = int(master_size * 0.082)

    # Soft shadow under ring
    shadow_off = int(master_size * 0.018)
    odraw.ellipse(
        [cx - ring_r, cy - ring_r + shadow_off, cx + ring_r, cy + ring_r + shadow_off],
        outline=(0, 0, 0, 90),
        width=stroke,
    )

    # Main cyan-sky ring
    odraw.ellipse(
        [cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r],
        outline=(34, 211, 238, 255),
        width=stroke,
    )

    # Crisp inner highlight arc on ring (upper-left)
    odraw.arc(
        [cx - ring_r + stroke // 4, cy - ring_r + stroke // 4,
         cx + ring_r - stroke // 4, cy + ring_r - stroke // 4],
        start=200,
        end=330,
        fill=(224, 242, 254, 150),
        width=max(2, stroke // 5),
    )

    # Two warm gold umlaut dots above 'Ö'
    dot_r = int(master_size * 0.056)
    dot_y = int(master_size * 0.225)
    dot_dx = int(master_size * 0.115)
    for sx in (-dot_dx, dot_dx):
        dx = cx + sx
        odraw.ellipse(
            [dx - dot_r, dot_y - dot_r + shadow_off // 2, dx + dot_r, dot_y + dot_r + shadow_off // 2],
            fill=(0, 0, 0, 85),
        )
        odraw.ellipse(
            [dx - dot_r, dot_y - dot_r, dx + dot_r, dot_y + dot_r],
            fill=(251, 191, 36, 255),
        )
        # Specular shine dot
        hr = max(2, int(dot_r * 0.34))
        odraw.ellipse(
            [dx - int(dot_r * 0.35) - hr, dot_y - int(dot_r * 0.35) - hr,
             dx - int(dot_r * 0.35) + hr, dot_y - int(dot_r * 0.35) + hr],
            fill=(255, 251, 235, 210),
        )

    # Subtle bottom emerald bridge accent bar
    bar_w = int(master_size * 0.21)
    bar_h = int(master_size * 0.038)
    bar_y = int(master_size * 0.85)
    odraw.rounded_rectangle(
        [cx - bar_w, bar_y - bar_h // 2, cx + bar_w, bar_y + bar_h // 2],
        radius=bar_h // 2,
        fill=(52, 211, 153, 235),
    )

    combined = Image.alpha_composite(img, overlay)
    return combined


def create_namdpi_icon(path="app_icon.ico"):
    master = render_master_icon(1024)
    sizes = [256, 128, 64, 48, 32, 16]
    frames = [master.resize((s, s), Image.Resampling.LANCZOS) for s in sizes]
    frames[0].save(path, format="ICO", sizes=[(s, s) for s in sizes], append_images=frames[1:])

    png_path = os.path.splitext(path)[0] + ".png"
    master.resize((512, 512), Image.Resampling.LANCZOS).save(png_path, format="PNG")
    print(f"Modern supersampled icon saved to {path} and {png_path}")


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    create_namdpi_icon(os.path.join(base_dir, "app_icon.ico"))
