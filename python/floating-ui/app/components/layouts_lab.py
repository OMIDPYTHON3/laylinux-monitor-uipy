"""Native renderers for the 34 non-inline Layout Lab entries.

Inline Rail and Ticker Strip (the two inline entries) are painted by
``lines.draw_line``. Each function here has its own structural composition.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QLinearGradient, QPainterPath

from .layouts_common import (
    ascii_row, band, card_base, centered_header, content, corner_brackets_rect,
    cpu_specs, draw_cell, draw_header, flat_band, gpu_model, gpu_specs, hero_block,
    metric_info, pill, ring_block, segmented_bar, sparkline,
)
from .primitives import ALIGN_CENTER, ALIGN_LEFT, ALIGN_RIGHT, with_alpha


# ---------------------------------------------------------------------------
# small local helpers
# ---------------------------------------------------------------------------
def _spec_cols(c, x, y, w, specs, *, label=7.4, val=10.0, gap=5.0, align="left",
               color="text") -> float:
    n = len(specs)
    if n == 0:
        return 0.0
    cw = (w - gap * (n - 1)) / n
    for i, (lab, v) in enumerate(specs):
        sx = x + i * (cw + gap)
        if align == "center":
            c.text(QRectF(sx, y, cw, label + 3), lab.upper(), label, "muted", 650, align=ALIGN_CENTER, elide=True)
            c.draw_value_rect(QRectF(sx, y + label + 1, cw, val + 5), v, val, color, 600, align="center", elide=True)
        else:
            c.text(QRectF(sx, y, cw, label + 3), lab.upper(), label, "muted", 650, elide=True)
            c.draw_value_rect(QRectF(sx, y + label + 1, cw, val + 5), v, val, color, 600, elide=True)
    return label + 1 + val + 5


def _compact_row(c, r, kind, *, style="tile", value_size=26.0, model_size=9.6, label_size=9.0,
                 radius=11.0, pad=11.0, bar_h=5.0, accent_side=None, spec_size=10.4):
    """Full-width component row: tag+model left, usage, sleep bar, specs right."""
    d = c.d
    g = d.cpu if kind == "cpu" else d.gpu
    accent = "cpu" if kind == "cpu" else "gpu"
    model = d.cpu.model_short if kind == "cpu" else gpu_model(d)
    if style == "tile":
        card_base(c, r, radius, "surface", alpha=0.92)
    elif style == "block":
        c.fill_rect(r, c.col("surface", 0.92), border="border")
    elif style == "flatline":
        c.hsep(r.left(), r.bottom(), r.width(), "border", 0.75)
    elif style == "wash":
        card_base(c, r, radius, "surface", alpha=0.9, accent=accent, accent_side="left", accent_w=3.0)
    elif style == "soft":
        card_base(c, r, radius, "surface", alpha=0.85, border_alpha=0.35, gradient_to="surface2")
    x = r.left() + pad
    y = r.top() + pad * 0.8
    tag_w = c.text_w(kind.upper(), label_size, 760)
    c.text_bl(x, y + label_size, kind.upper(), label_size, accent, 760)
    c.text(QRectF(x + tag_w + 7, y - 1, r.width() * 0.24, label_size + 5),
           c.elide(model, r.width() * 0.24, model_size, 560), model_size, "muted", 560, elide=True)
    # usage value
    vw = c.value_width(g.usage_text, value_size, 700)
    vx = x + tag_w + 7
    c.draw_value_rect(QRectF(vx, y + label_size + 1, max(vw + 4, 70), value_size + 7),
                      g.usage_text, value_size, "text", 700)
    # bar anchored bottom-left
    bar_w = max(80.0, r.width() * 0.40 - pad)
    by = r.bottom() - pad * 0.7 - bar_h
    c.bar(QRectF(x, by, bar_w, bar_h), g.usage_pct, accent, radius=bar_h / 2.0)
    # specs to the right
    specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
    sx = r.left() + r.width() * 0.46
    sw = r.right() - pad - sx
    if sw > 80:
        _spec_cols(c, sx, y + 1, sw, specs, label=7.2, val=spec_size, gap=5)


def _big_pair_band(c, r, keys=("ram", "swap", "net", "disk", "pwr"), **kw):
    band(c, r, keys, **kw)


# ===========================================================================
# 1. Hero Split — two large central readouts
# ===========================================================================
def hero_split(c) -> None:
    c.background()
    top = draw_header(c)
    band_h = 54.0
    main_h = c.h - (top - c.y) - band_h - 26.0
    gap = 9.0
    cw = (c.w - 32 - gap) / 2.0
    hero_block(c, QRectF(c.x + 16, top + 2, cw, main_h), "cpu", value_size=46, radius=14,
               label_size=9.6, model_size=10.6, bar_h=7.0, pad=15, style="soft")
    hero_block(c, QRectF(c.x + 16 + cw + gap, top + 2, cw, main_h), "gpu", value_size=46,
               radius=14, label_size=9.6, model_size=10.6, bar_h=7.0, pad=15, style="soft")
    flat_band(c, QRectF(c.x + 18, c.y + c.h - 14 - band_h + 4, c.w - 36, band_h - 8),
              ("ram", "swap", "net", "disk", "pwr"), value_size=12.6, label_size=7.8,
              sub_size=8.1, pad=3)


# ===========================================================================
# 2. Vertical Compact — two compact rows
# ===========================================================================
def vertical_compact(c) -> None:
    c.background()
    top = draw_header(c, pad=12)
    band_h = 52.0
    avail = c.h - (top - c.y) - band_h - 24.0
    row_h = (avail - 6.0) / 2.0
    _compact_row(c, QRectF(c.x + 14, top, c.w - 28, row_h), "cpu", value_size=27, radius=10, pad=10)
    _compact_row(c, QRectF(c.x + 14, top + row_h + 6, c.w - 28, row_h), "gpu", value_size=27, radius=10, pad=10)
    band(c, QRectF(c.x + 14, c.y + c.h - 12 - band_h, c.w - 28, band_h),
         ("ram", "swap", "net", "disk", "pwr"), style="tile", gap=5, value_size=11.6,
         label_size=7.4, sub_size=7.6, radius=8, pad=7)


# ===========================================================================
# 3. Soft Cards — soft elevated cards
# ===========================================================================
def soft_cards(c) -> None:
    c.background(gradient_to="bg2")
    top = draw_header(c)
    band_h = 60.0
    main_h = c.h - (top - c.y) - band_h - 28.0
    gap = 9.0
    cw = (c.w - 32 - gap) / 2.0
    hero_block(c, QRectF(c.x + 16, top + 3, cw, main_h), "cpu", value_size=36, radius=16,
               label_size=9.6, model_size=10.2, bar_h=6.0, pad=14, style="soft")
    hero_block(c, QRectF(c.x + 16 + cw + gap, top + 3, cw, main_h), "gpu", value_size=36,
               radius=16, label_size=9.6, model_size=10.2, bar_h=6.0, pad=14, style="soft")
    band(c, QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h),
         ("ram", "swap", "net", "disk", "pwr"), style="soft", gap=8, value_size=12.6,
         label_size=7.8, sub_size=8.1, radius=14, pad=10, bg_alpha=0.8)


# ===========================================================================
# 4. Dual Gauges — dual circular gauges
# ===========================================================================
def dual_gauges(c) -> None:
    c.background()
    top = draw_header(c)
    band_h = 56.0
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - band_h - 26.0)
    r = max(24.0, min(area.height() * 0.23, area.width() * 0.085, 48.0))
    cy = area.top() + r + 6
    for i, kind in enumerate(("cpu", "gpu")):
        cx = area.left() + area.width() * (0.27 + i * 0.46)
        ring_block(c, cx, cy, r, kind, stroke=max(6.0, r * 0.18), center_size=max(15.0, r * 0.46))
        specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
        sw = min(area.width() * 0.38, 250.0)
        _spec_cols(c, cx - sw / 2.0, area.bottom() - 29, sw, specs, label=7.0, val=9.8, gap=6)
    band(c, QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h),
         ("ram", "swap", "net", "disk", "pwr"), style="tile", gap=6, value_size=12.2,
         label_size=7.7, sub_size=7.9, radius=9, pad=8)


# ===========================================================================
# 5. Accent Rails — colored accent rails
# ===========================================================================
def accent_rails(c) -> None:
    c.background()
    top = draw_header(c)
    band_h = 58.0
    avail = c.h - (top - c.y) - band_h - 26.0
    row_h = (avail - 7.0) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(c.x + 16, top + 2 + i * (row_h + 7), c.w - 32, row_h)
        accent = kind
        card_base(c, r, 10, "surface", alpha=0.9, accent=accent, accent_side="left", accent_w=4.0)
        _compact_row(c, r, kind, style="flat", value_size=25, pad=13)
    # Footer tiles with colored left rails.
    fr = QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h)
    keys = ("ram", "swap", "net", "disk", "pwr")
    gap = 6.0
    cw = (fr.width() - gap * 4) / 5.0
    for i, key in enumerate(keys):
        draw_cell(c, QRectF(fr.left() + i * (cw + gap), fr.top(), cw, fr.height()), key,
                  style="tile", value_size=12.2, label_size=7.7, sub_size=7.9, radius=9,
                  pad=9, accent_side="left")


# ===========================================================================
# 6. Big Number — focus on the primary value
# ===========================================================================
def big_number(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    band_h = 56.0
    body = QRectF(c.x + 16, top + 3, c.w - 32, c.h - (top - c.y) - band_h - 26.0)
    lw = body.width() * 0.54
    left = QRectF(body.left(), body.top(), lw, body.height())
    right = QRectF(body.left() + lw + 14, body.top(), body.width() - lw - 14, body.height())
    # Huge centred primary number.
    c.text_bl(left.left() + 2, left.top() + 12, "CPU", 10.0, "cpu", 800)
    c.text(QRectF(left.left(), left.top() + 12, lw - 4, 14),
           c.elide(d.cpu.model_short, lw - 4, 9.2, 540), 9.2, "muted", 540, align=ALIGN_RIGHT, elide=True)
    big = min(82.0, max(44.0, left.height() * 0.44))
    c.draw_value_rect(QRectF(left.left(), left.top() + 18, lw, big + 14), d.cpu.usage_text,
                      big, "text", 740, align="center")
    by = left.top() + 26 + big
    c.bar(QRectF(left.left() + 20, by, max(10.0, lw - 40), 7), d.cpu.usage_pct, "cpu", radius=3.5)
    _spec_cols(c, left.left() + 2, by + 16, lw - 4, cpu_specs(c), label=7.4, val=10.4, gap=6)
    # Secondary GPU block on the right.
    c.card(right, 12, "surface", border=True, alpha=0.72, border_alpha=0.8)
    gx, gy, gw = right.left() + 13, right.top() + 12, right.width() - 26
    c.text_bl(gx, gy + 10, "GPU", 9.6, "gpu", 780)
    c.text(QRectF(gx + 32, gy - 2, gw - 32, 16), c.elide(gpu_model(d), gw - 32, 9.2, 540),
           9.2, "muted", 540, align=ALIGN_RIGHT, elide=True)
    gsz = min(36.0, max(24.0, right.height() * 0.22))
    c.draw_value_rect(QRectF(gx, gy + 16, gw, gsz + 8), d.gpu.usage_text, gsz, "text", 700)
    gb = gy + 20 + gsz
    c.bar(QRectF(gx, gb, gw, 5), d.gpu.usage_pct, "gpu", radius=2.5)
    gs = gpu_specs(c)
    _spec_cols(c, gx, gb + 12, gw, gs[:2], label=7.2, val=9.8, gap=6)
    _spec_cols(c, gx, gb + 42, gw, gs[2:], label=7.2, val=9.8, gap=6)
    flat_band(c, QRectF(c.x + 18, c.y + c.h - 14 - band_h + 4, c.w - 36, band_h - 8),
              ("ram", "swap", "net", "disk", "pwr"), value_size=12.6, label_size=7.8,
              sub_size=8.0, pad=3)


# ===========================================================================
# 7. Iconless Tiles — compact metric tiles
# ===========================================================================
def iconless_tiles(c) -> None:
    c.background()
    top = draw_header(c)
    area = QRectF(c.x + 14, top + 2, c.w - 28, c.h - (top - c.y) - 14.0)
    cols, rows = 4, 2
    gap = 7.0
    tw = (area.width() - gap * (cols - 1)) / cols
    th = (area.height() - gap * (rows - 1)) / rows
    keys = ("cpu", "gpu", "ram", "swap", "net", "disk", "pl1", "pl2")
    for i, key in enumerate(keys):
        r = QRectF(area.left() + (i % cols) * (tw + gap), area.top() + (i // cols) * (th + gap), tw, th)
        draw_cell(c, r, key, style="tile", rich=True, value_size=18.5, label_size=8.2,
                  sub_size=8.0, radius=11, pad=11, max_lines=3, bar=False)


# ===========================================================================
# 8. Right Readout — value on the right, details on the left
# ===========================================================================
def right_readout(c) -> None:
    c.background()
    top = draw_header(c)
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - 14.0)
    rows = [
        ("CPU", "cpu", "c.d.cpu", "", ""),
        ("GPU", "gpu", "g.d.gpu", "", ""),
        ("RAM", "ram", "", "", ""),
        ("SWAP", "swap", "", "", ""),
        ("NET", "net", "", "", ""),
        ("DISK", "disk", "", "", ""),
        ("PWR", "power", "", "", ""),
    ]
    d = c.d
    row_h = area.height() / 7.0
    for i, (tag, accent, _, _, _) in enumerate(rows):
        y = area.top() + i * row_h
        cy = y + row_h / 2.0
        if i > 0:
            c.hsep(area.left(), y, area.width(), "border", 0.55)
        if accent == "cpu":
            label, sub, value, sub2 = tag, d.cpu.model_short, d.cpu.usage_text, \
                f"{d.cpu.clock} · {d.cpu.temp} · {d.cpu.power} · {d.cpu.voltage}"
        elif accent == "gpu":
            label, sub, value, sub2 = tag, gpu_model(d), d.gpu.usage_text, \
                f"{d.gpu.clock} · {d.gpu.temp} · {d.gpu.power} · {d.gpu.voltage}"
        elif accent == "ram":
            label, sub, value, sub2 = tag, d.ram.type_freq, d.ram.used_total, f"used {d.ram.pct_text}"
        elif accent == "swap":
            label, sub, value, sub2 = tag, "swap space", d.swap.used_total, f"used {d.swap.pct_text}"
        elif accent == "net":
            label, sub, value, sub2 = "NETWORK", "up / down", f"↑ {d.net.up}", f"↓ {d.net.down}"
        elif accent == "disk":
            label, sub, value, sub2 = tag, d.disk.model_short, d.disk.active, \
                f"read {d.disk.read} · write {d.disk.write}"
        else:
            label, sub, value, sub2 = "POWER", f"PL2 {d.power.pl2}", d.power.pl1, "PL1"
        tx = area.left() + 2
        c.text_bl(tx, cy - 2, label, 9.2, accent, 780)
        tw = c.text_w(label, 9.2, 780)
        c.text_bl(tx + tw + 8, cy - 2, c.elide(sub, area.width() * 0.25, 8.8, 560),
                  8.8, "muted", 560)
        c.text(QRectF(tx, cy + 3, area.width() * 0.50, 13),
               c.elide(sub2, area.width() * 0.50, 8.4, 500), 8.4, "muted", 500, elide=True)
        c.draw_value_rect(QRectF(area.right() - area.width() * 0.36, y + 1, area.width() * 0.36, row_h - 2),
                          value, min(17.0, row_h * 0.48), "text", 680, align="right", elide=True)


# ===========================================================================
# 9. Split Columns — simple two-column layout
# ===========================================================================
def split_columns(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - 14.0)
    lw = area.width() * 0.52
    c.vsep(area.left() + lw + 8, area.top() + 2, area.height() - 4, "border", 0.7)
    left = QRectF(area.left(), area.top(), lw, area.height())
    right = QRectF(area.left() + lw + 18, area.top(), area.width() - lw - 18, area.height())
    gap = 8.0
    bh = (left.height() - gap) / 2.0
    hero_block(c, QRectF(left.left(), left.top(), lw, bh), "cpu", value_size=31, radius=11,
               label_size=9.2, model_size=9.8, bar_h=5.5, pad=12, style="soft")
    hero_block(c, QRectF(left.left(), left.top() + bh + gap, lw, bh), "gpu", value_size=31,
               radius=11, label_size=9.2, model_size=9.8, bar_h=5.5, pad=12, style="soft")
    # Right column: RAM, SWAP, NET, DISK, PWR rows with meters.
    rows = [
        ("RAM", d.ram.used_total, f"{d.ram.pct_text} · {d.ram.type_freq}", d.ram.pct_value, "ram"),
        ("SWAP", d.swap.used_total, d.swap.pct_text, d.swap.pct_value, "swap"),
        ("NET", f"↑ {d.net.up}", f"↓ {d.net.down}", None, "net"),
        ("DISK", d.disk.active, f"{d.disk.model_short} · R {d.disk.read} W {d.disk.write}",
         d.disk.active_pct, "disk"),
        ("PWR", d.power.pl1, f"PL2 {d.power.pl2}", None, "power"),
    ]
    rh = right.height() / len(rows)
    for i, (tag, val, sub, pct, accent) in enumerate(rows):
        ry = right.top() + i * rh
        if i > 0:
            c.hsep(right.left(), ry, right.width(), "border", 0.5)
        c.text_bl(right.left(), ry + rh * 0.36, tag, 8.4, accent, 760)
        c.draw_value_rect(QRectF(right.left() + 40, ry + 2, right.width() - 40, rh * 0.56), val,
                          12.8, "text", 650, align="right", elide=True)
        c.text(QRectF(right.left(), ry + rh * 0.56, right.width(), 13), sub, 7.9, "muted", 500, elide=True)
        if pct is not None:
            c.bar(QRectF(right.left(), ry + rh * 0.56 + 14, right.width(), 3.5), pct, accent, radius=1.7)


# ===========================================================================
# 10. Load Bars — prominent utilisation bars
# ===========================================================================
def load_bars(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    foot_h = 84.0
    area_top = top + 2
    area_h = c.h - (top - c.y) - foot_h - 24.0
    rows = [
        ("CPU", d.cpu.model_short, d.cpu.usage_text, d.cpu.usage_pct, "cpu",
         f"{d.cpu.clock} · {d.cpu.temp} · {d.cpu.power} · {d.cpu.voltage}"),
        ("GPU", gpu_model(d), d.gpu.usage_text, d.gpu.usage_pct, "gpu",
         f"{d.gpu.clock} · {d.gpu.temp} · {d.gpu.power} · {d.gpu.voltage}"),
        ("RAM", d.ram.type_freq, d.ram.used_total, d.ram.pct_value, "ram",
         f"used {d.ram.pct_text} of physical memory"),
        ("SWAP", "swap space", d.swap.used_total, d.swap.pct_value, "swap",
         f"used {d.swap.pct_text} of swap"),
    ]
    rh = area_h / 4.0
    x = c.x + 18
    w = c.w - 36
    for i, (tag, model, val, pct, accent, detail) in enumerate(rows):
        y = area_top + i * rh
        c.text_bl(x, y + 15, tag, 10.2, accent, 800)
        c.text(QRectF(x, y + 19, 150, 13), c.elide(model, 150, 8.4, 500), 8.4, "muted", 500, elide=True)
        bx = x + 158
        bw = w - 158
        bar_h = max(13.0, min(18.0, rh * 0.36))
        by = y + 7
        c.bar(QRectF(bx, by, bw, bar_h), pct, accent, radius=bar_h / 2.0)
        c.draw_value_rect(QRectF(bx, by, bw - 8, bar_h), val, min(12.5, bar_h * 0.72),
                          "text", 720, align="right", elide=True)
        c.text(QRectF(bx, by + bar_h + 1, bw, 13), detail, 8.2, "muted", 500, elide=True)
        if i < 3:
            c.hsep(x, y + rh - 2, w, "border", 0.45)
    band(c, QRectF(c.x + 18, c.y + c.h - 14 - foot_h + 2, c.w - 36, foot_h - 2),
         ("net", "disk", "pwr"), style="tile", rich=True, gap=8, value_size=15.5,
         label_size=8.4, sub_size=8.4, radius=11, pad=11, max_lines=2, bar=False)


# ===========================================================================
# 11. Stacked Rows — CPU and GPU in separate rows
# ===========================================================================
def stacked_rows(c) -> None:
    c.background()
    top = draw_header(c)
    band_h = 58.0
    avail = c.h - (top - c.y) - band_h - 26.0
    rh = (avail - 8.0) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(c.x + 16, top + 2 + i * (rh + 8), c.w - 32, rh)
        _compact_row(c, r, kind, style="wash", value_size=33, radius=11, pad=14,
                     bar_h=6.0, model_size=10.2, label_size=9.4, spec_size=10.8)
    band(c, QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h),
         ("ram", "swap", "net", "disk", "pwr"), style="flat", gap=10, value_size=12.4,
         label_size=7.8, sub_size=8.0, radius=9, pad=4)


# ===========================================================================
# 12. Glass Panels — layered panels
# ===========================================================================
def glass_panels(c) -> None:
    c.background(gradient_to="bg2")
    top = draw_header(c)
    band_h = 62.0
    main_h = c.h - (top - c.y) - band_h - 28.0
    gap = 9.0
    cw = (c.w - 32 - gap) / 2.0
    # Back light blobs behind the glass.
    c.glow_ellipse(c.x + c.w * 0.25, top + main_h * 0.5, 150, 90, "cpu", 0.10)
    c.glow_ellipse(c.x + c.w * 0.75, top + main_h * 0.5, 150, 90, "gpu", 0.10)
    hero_block(c, QRectF(c.x + 16, top + 2, cw, main_h), "cpu", value_size=36, radius=14,
               label_size=9.6, model_size=10.2, bar_h=6.0, pad=14, style="glass")
    hero_block(c, QRectF(c.x + 16 + cw + gap, top + 2, cw, main_h), "gpu", value_size=36,
               radius=14, label_size=9.6, model_size=10.2, bar_h=6.0, pad=14, style="glass")
    fr = QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h)
    c.card(fr, 14, "surface", border=True, border_color="text", alpha=0.32, border_alpha=0.16)
    c.line(fr.left() + 14, fr.top() + 1.3, fr.right() - 14, fr.top() + 1.3, "text", 1.0, 0.22)
    flat_band(c, fr.adjusted(10, 6, -10, -6), ("ram", "swap", "net", "disk", "pwr"),
              value_size=12.4, label_size=7.8, sub_size=8.0, separators=False, pad=4)


# ===========================================================================
# 13. Activity Lines — activity line beneath each component
# ===========================================================================
def activity_lines(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    foot_h = 46.0
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - foot_h - 22.0)
    rows = [
        ("CPU", d.cpu.model_short, d.cpu.usage_text, d.cpu.usage_pct, "cpu",
         f"{d.cpu.clock} · {d.cpu.temp} · {d.cpu.power} · {d.cpu.voltage}"),
        ("GPU", gpu_model(d), d.gpu.usage_text, d.gpu.usage_pct, "gpu",
         f"{d.gpu.clock} · {d.gpu.temp} · {d.gpu.power} · {d.gpu.voltage}"),
        ("RAM", d.ram.type_freq, d.ram.used_total, d.ram.pct_value, "ram",
         f"{d.ram.pct_text} used · {d.ram.type_freq}"),
    ]
    rh = area.height() / 3.0
    for i, (tag, model, val, pct, accent, detail) in enumerate(rows):
        y = area.top() + i * rh
        if i > 0:
            c.hsep(area.left(), y, area.width(), "border", 0.5)
        c.text_bl(area.left(), y + 15, tag, 9.4, accent, 780)
        c.text(QRectF(area.left() + 34, y + 3, 160, 14), c.elide(model, 160, 8.6, 540), 8.6,
               "muted", 540, elide=True)
        c.draw_value_rect(QRectF(area.left(), y + 21, 150, 24), val, 18.0, "text", 690, elide=True)
        c.text(QRectF(area.left(), y + 45, 190, 13), detail, 7.8, "muted", 500, elide=True)
        gx = area.left() + 202
        gw = area.width() - 202
        sparkline(c, QRectF(gx, y + 9, gw, rh - 22), pct, accent, seed=i + 1)
    flat_band(c, QRectF(c.x + 18, c.y + c.h - 14 - foot_h + 4, c.w - 36, foot_h - 8),
              ("swap", "net", "disk", "pwr"), value_size=12.2, label_size=7.6, sub_size=7.8, pad=2)


# ===========================================================================
# 14. Oversized — larger utilisation values
# ===========================================================================
def oversized(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    band_h = 54.0
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - band_h - 24.0)
    gap = 18.0
    cw = (area.width() - gap) / 2.0
    big = max(42.0, min(92.0, area.height() * 0.48))
    for i, kind in enumerate(("cpu", "gpu")):
        g = d.cpu if kind == "cpu" else d.gpu
        accent = kind
        model = d.cpu.model_short if kind == "cpu" else gpu_model(d)
        cx = area.left() + i * (cw + gap)
        if i == 1:
            c.vsep(area.center().x(), area.top() + 4, area.height() - 8, "border", 0.7)
        c.text_bl(cx, area.top() + 12, kind.upper(), 10.2, accent, 800)
        c.text(QRectF(cx + 34, area.top() + 1, cw - 34, 15), c.elide(model, cw - 34, 9.2, 540),
               9.2, "muted", 540, align=ALIGN_RIGHT, elide=True)
        c.draw_value_rect(QRectF(cx, area.top() + 16, cw, big + 8), g.usage_text, big,
                          "text", 760, elide=True)
        by = area.top() + 22 + big
        c.bar(QRectF(cx, by, cw, 10), g.usage_pct, accent, radius=5)
        specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
        _spec_cols(c, cx, by + 18, cw, specs, label=7.4, val=10.0, gap=6)
    flat_band(c, QRectF(c.x + 18, c.y + c.h - 14 - band_h + 4, c.w - 36, band_h - 8),
              ("ram", "swap", "net", "disk", "pwr"), value_size=12.4, label_size=7.8,
              sub_size=8.0, pad=3)


# ===========================================================================
# 15. Terminal View — terminal-inspired view
# ===========================================================================
def terminal_view(c) -> None:
    c.background(radius=5.0, border=True)
    d = c.d
    pad = 14.0
    x = c.x + pad
    w = c.w - pad * 2
    cy = c.y + 19.0
    end = c.status(x, cy, 9.0, pill=False, show_sample=True)
    if c.name:
        c.text_bl(end + 8, cy + 3.2, c.elide(c.name, 150, 9.2, 600, True), 9.2, "muted", 600, True)
    c.text(QRectF(x + w - 110, cy - 9, 110, 18), d.updated_label, 8.8, "muted", 560, True,
           ALIGN_RIGHT, alpha=0.8)
    # Terminal chrome rules
    c.hsep(x, cy + 11, w, "accent2", 0.8)
    c.text_bl(x, cy + 24, "─" * 4 + " SYSTEM MONITOR ", 8.2, "accent2", 600, True)
    top = c.y + 46.0
    line_h = max(20.0, (c.h - 58.0) / 7.0)
    size = max(8.2, min(10.6, line_h * 0.46))
    bar_w = max(6, min(12, int((w - 430) / 9))) if w > 520 else 6
    rows = [
        ("CPU", d.cpu.model_short, d.cpu.usage_text, d.cpu.usage_pct, "cpu",
         f"{d.cpu.clock}  {d.cpu.temp}  {d.cpu.power}  {d.cpu.voltage}"),
        ("GPU", gpu_model(d), d.gpu.usage_text, d.gpu.usage_pct, "gpu",
         f"{d.gpu.clock}  {d.gpu.temp}  {d.gpu.power}  {d.gpu.voltage}"),
        ("RAM", f"{d.ram.used_total}  {d.ram.pct_text}", d.ram.pct_text, d.ram.pct_value, "ram",
         d.ram.type_freq),
        ("SWAP", f"{d.swap.used_total}  {d.swap.pct_text}", d.swap.pct_text, d.swap.pct_value, "swap",
         "SWAP SPACE"),
    ]
    cx_model = x + 42
    cx_val = x + w * 0.38
    cx_bar = x + w * 0.47
    cx_rest = x + w * 0.47 + (bar_w + 2) * size * 0.62 + 40
    for i, (tag, model, val, pct, accent, rest) in enumerate(rows):
        yy = top + i * line_h * 0.92 + line_h * 0.60
        c.text_bl(x, yy, tag, size, accent, 700, True)
        c.text(QRectF(cx_model - 4, yy - size - 3, w * 0.34, size + 8),
               c.elide(model, w * 0.34, size - 0.4, 500, True), size - 0.4, "text", 500, True,
               elide=True)
        c.text(QRectF(cx_val, yy - size - 3, w * 0.09, size + 8), val, size, "text", 700, True,
               elide=True)
        bar = "[" + "#" * int(round(max(0.0, min(100.0, pct)) / 100.0 * bar_w)) + "-" * (
            bar_w - int(round(max(0.0, min(100.0, pct)) / 100.0 * bar_w))) + "]"
        c.text_bl(cx_bar, yy, bar, size, accent, 600, True)
        c.text(QRectF(cx_rest, yy - size - 3, max(10.0, x + w - cx_rest), size + 8), rest,
               size - 0.6, "muted", 500, True, ALIGN_RIGHT, elide=True)
    # Bottom lines: network, disk, power
    by = top + line_h * 0.92 * 4 + 6
    c.hsep(x, by - 4, w, "border", 0.6)
    lines = [
        ("NET", f"↑ {d.net.up}   ↓ {d.net.down}", "net"),
        ("DSK", f"{d.disk.model_short}   Active {d.disk.active}   Read {d.disk.read}   Write {d.disk.write}",
         "disk"),
        ("PWR", f"PL1 {d.power.pl1}   PL2 {d.power.pl2}", "power"),
    ]
    rem = max(24.0, c.y + c.h - 12.0 - by)
    rh = rem / 3.0
    sz = max(8.4, min(10.0, rh * 0.48))
    for i, (tag, text, accent) in enumerate(lines):
        yy = by + i * rh + rh * 0.62
        c.text_bl(x, yy, tag, sz, accent, 700, True)
        c.text(QRectF(x + 40, yy - sz - 3, w - 40, sz + 8), text, sz, "text", 500, True, elide=True)


# ===========================================================================
# 16. Four Stats — four compact metrics
# ===========================================================================
def four_stats(c) -> None:
    c.background()
    top = draw_header(c)
    foot_h = 58.0
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - foot_h - 26.0)
    gap = 8.0
    tw = (area.width() - gap) / 2.0
    th = (area.height() - gap) / 2.0
    for i, key in enumerate(("cpu", "gpu", "ram", "net")):
        r = QRectF(area.left() + (i % 2) * (tw + gap), area.top() + (i // 2) * (th + gap), tw, th)
        draw_cell(c, r, key, style="tile", rich=True, value_size=22.0, label_size=8.8,
                  sub_size=8.2, radius=12, pad=12, max_lines=3, bar=False)
        accent = metric_info(c, key)["accent"]
        c.fill_rect(QRectF(r.left() + 12, r.top() + 2, 26, 2.5), c.col(accent, 0.9))
    band(c, QRectF(c.x + 16, c.y + c.h - 14 - foot_h, c.w - 32, foot_h),
         ("swap", "disk", "pwr"), style="tile", rich=True, gap=8, value_size=13.5,
         label_size=7.8, sub_size=8.0, radius=10, pad=10, max_lines=2)


# ===========================================================================
# 17. Top Accent — cards with colored top edges
# ===========================================================================
def top_accent(c) -> None:
    c.background()
    top = draw_header(c)
    band_h = 62.0
    main_h = c.h - (top - c.y) - band_h - 28.0
    gap = 9.0
    cw = (c.w - 32 - gap) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(c.x + 16 + i * (cw + gap), top + 2, cw, main_h)
        card_base(c, r, 11, "surface", alpha=0.92, accent=kind, accent_side="top", accent_w=4.5)
        hero_block(c, r, kind, value_size=37, radius=11, label_size=9.6, model_size=10.2,
                   bar_h=6.0, pad=14, style="plain")
    fr = QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h)
    band(c, fr, ("ram", "swap", "net", "disk", "pwr"), style="tile", gap=6, value_size=12.4,
         label_size=7.8, sub_size=8.0, radius=9, pad=9, accent_side="top")


# ===========================================================================
# 18. Side Metrics — value beside hardware details
# ===========================================================================
def side_metrics(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    band_h = 58.0
    avail = c.h - (top - c.y) - band_h - 26.0
    rh = (avail - 8.0) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(c.x + 16, top + 2 + i * (rh + 8), c.w - 32, rh)
        card_base(c, r, 11, "surface", alpha=0.92)
        accent = kind
        g = d.cpu if kind == "cpu" else d.gpu
        model = d.cpu.model_short if kind == "cpu" else gpu_model(d)
        x = r.left() + 13
        y = r.top() + 11
        tag_w = c.text_w(kind.upper(), 9.2, 780)
        c.text_bl(x, y + 9, kind.upper(), 9.2, accent, 780)
        c.text(QRectF(x + tag_w + 7, y - 2, r.width() * 0.34, 15),
               c.elide(model, r.width() * 0.34, 9.6, 560), 9.6, "muted", 560, elide=True)
        specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
        sw = r.width() * 0.36
        cw = (sw - 6) / 2.0
        for j, (lab, val) in enumerate(specs):
            sx = x + (j % 2) * (cw + 6)
            sy = y + 17 + (j // 2) * 23
            c.text(QRectF(sx, sy, cw, 11), lab.upper(), 6.9, "muted", 650, elide=True)
            c.draw_value_rect(QRectF(sx, sy + 9, cw, 16), val, 9.8, "text", 600, elide=True)
        # right side: value above bar
        rx = r.left() + r.width() * 0.56
        rw = r.right() - 14 - rx
        c.text(QRectF(rx, y, rw, 12), "UTILISATION", 7.0, "muted", 650, align=ALIGN_RIGHT)
        c.draw_value_rect(QRectF(rx, y + 11, rw, 30), g.usage_text, min(27.0, rh * 0.62),
                          "text", 720, align="right", elide=True)
        c.bar(QRectF(rx, r.bottom() - 22, rw, 6), g.usage_pct, accent, radius=3)
    band(c, QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h),
         ("ram", "swap", "net", "disk", "pwr"), style="flat", gap=12, value_size=12.2,
         label_size=7.7, sub_size=7.9, radius=9, pad=4)


# ===========================================================================
# 19. Split Number — separated value and description
# ===========================================================================
def split_number(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - 14.0)
    rows = [
        ("CPU", "cpu", d.cpu.model_short, d.cpu.usage_text, 50.0,
         f"{d.cpu.clock} · {d.cpu.temp} · {d.cpu.power} · {d.cpu.voltage}"),
        ("GPU", "gpu", gpu_model(d), d.gpu.usage_text, 50.0,
         f"{d.gpu.clock} · {d.gpu.temp} · {d.gpu.power} · {d.gpu.voltage}"),
        ("RAM", "ram", d.ram.type_freq, d.ram.used_total, 50.0, f"used {d.ram.pct_text}"),
        ("SWAP", "swap", "swap space", d.swap.used_total, 50.0, f"used {d.swap.pct_text}"),
        ("NET", "net", "up / down", f"↑ {d.net.up}", 50.0, f"↓ {d.net.down}"),
        ("DISK", "disk", d.disk.model_short, d.disk.active, 50.0,
         f"read {d.disk.read} · write {d.disk.write}"),
        ("POWER", "power", "package limits", f"PL1 {d.power.pl1}", 50.0, f"PL2 {d.power.pl2}"),
    ]
    rh = area.height() / len(rows)
    vw = min(170.0, area.width() * 0.25)
    for i, (tag, accent, model, value, _pct, detail) in enumerate(rows):
        y = area.top() + i * rh
        if i > 0:
            c.hsep(area.left(), y, area.width(), "border", 0.5)
        c.draw_value_rect(QRectF(area.left(), y + 1, vw, rh - 2), value,
                          min(19.0, rh * 0.56), "text", 700, elide=True)
        c.vsep(area.left() + vw + 10, y + 7, rh - 14, "border", 0.6)
        dx = area.left() + vw + 22
        dw = area.right() - dx
        c.text_bl(dx, y + rh * 0.42, tag, 8.6, accent, 780)
        tw = c.text_w(tag, 8.6, 780)
        c.text(QRectF(dx + tw + 8, y + rh * 0.42 - 11, max(10.0, dw - tw - 8), 15),
               c.elide(model, max(10.0, dw - tw - 8), 8.8, 540), 8.8, "muted", 540, elide=True)
        c.text(QRectF(dx, y + rh * 0.42 + 4, dw, 13), detail, 8.0, "muted", 500, elide=True)


# ===========================================================================
# 20. Mini Blocks — small metric blocks
# ===========================================================================
def mini_blocks(c) -> None:
    c.background()
    top = draw_header(c)
    area = QRectF(c.x + 14, top + 2, c.w - 28, c.h - (top - c.y) - 14.0)
    keys = ("cpu", "gpu", "ram", "swap", "net", "disk", "pl1", "pl2")
    cols, rows = 4, 2
    gap = 7.0
    tw = (area.width() - gap * (cols - 1)) / cols
    th = (area.height() - gap * (rows - 1)) / rows
    labels = {"pl1": "POWER PL1", "pl2": "POWER PL2"}
    for i, key in enumerate(keys):
        r = QRectF(area.left() + (i % cols) * (tw + gap), area.top() + (i // cols) * (th + gap), tw, th)
        draw_cell(c, r, key, style="tile", rich=True, value_size=16.5, label_size=7.5,
                  sub_size=7.7, radius=9, pad=9, max_lines=3, bar=False, accent_side="left",
                  label_override=labels.get(key))


# ===========================================================================
# 21. Horizontal Rows — one full-width row per component
# ===========================================================================
def horizontal_rows(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    foot_h = 52.0
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - foot_h - 24.0)
    rows = [
        ("CPU", d.cpu.model_short, d.cpu.usage_text, d.cpu.usage_pct, "cpu",
         f"{d.cpu.clock} · {d.cpu.temp} · {d.cpu.power} · {d.cpu.voltage}"),
        ("GPU", gpu_model(d), d.gpu.usage_text, d.gpu.usage_pct, "gpu",
         f"{d.gpu.clock} · {d.gpu.temp} · {d.gpu.power} · {d.gpu.voltage}"),
        ("RAM", d.ram.type_freq, d.ram.used_total, d.ram.pct_value, "ram",
         f"{d.ram.pct_text} used · {d.ram.type_freq}"),
        ("SWAP", "swap space", d.swap.used_total, d.swap.pct_value, "swap",
         f"{d.swap.pct_text} used"),
    ]
    gap = 6.0
    rh = (area.height() - gap * 3) / 4.0
    for i, (tag, model, val, pct, accent, detail) in enumerate(rows):
        y = area.top() + i * (rh + gap)
        r = QRectF(area.left(), y, area.width(), rh)
        c.card(r, 9, "surface", border=True, alpha=0.8, border_alpha=0.75)
        c.fill_rect(QRectF(r.left() + 0.5, r.top() + 6, 3, r.height() - 12), c.col(accent, 0.9))
        c.text_bl(r.left() + 13, y + rh * 0.42, tag, 9.0, accent, 800)
        c.text(QRectF(r.left() + 48, y + rh * 0.42 - 12, r.width() * 0.22, 14),
               c.elide(model, r.width() * 0.22, 8.2, 540), 8.2, "muted", 540, elide=True)
        c.draw_value_rect(QRectF(r.right() - 110, y + 2, 98, rh * 0.5), val,
                          min(14.0, rh * 0.4), "text", 700, align="right", elide=True)
        bx = r.left() + 13
        bw = r.width() - 136
        by = y + rh * 0.46
        segmented_bar(c, QRectF(bx, by, bw, max(4.0, rh * 0.16)), pct, accent,
                      segments=max(12, int(bw / 14)))
        c.text(QRectF(bx, by + max(4.0, rh * 0.16) + 2, bw, 12), detail, 7.7, "muted", 500, elide=True)
    flat_band(c, QRectF(c.x + 18, c.y + c.h - 14 - foot_h + 4, c.w - 36, foot_h - 8),
              ("net", "disk", "pwr"), rich=True, value_size=12.6, label_size=7.8, sub_size=8.0, pad=3)


# ===========================================================================
# 22. Ring Focus — large circular gauges
# ===========================================================================
def ring_focus(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    band_h = 56.0
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - band_h - 26.0)
    r = max(28.0, min(area.height() * 0.30, 54.0))
    cy = area.center().y() - 8
    # CPU ring at the left, details to its right
    cx1 = area.left() + r + 6
    ring_block(c, cx1, cy, r, "cpu", stroke=max(7.0, r * 0.17), center_size=max(17.0, r * 0.46),
               show_model=False)
    dx = cx1 + r + 22
    c.text_bl(dx, cy - 26, "CPU", 10.0, "cpu", 800)
    c.text(QRectF(dx, cy - 23, area.width() * 0.24, 15), c.elide(d.cpu.model_short, area.width() * 0.24, 9.4, 560),
           9.4, "muted", 560, elide=True)
    _spec_cols(c, dx, cy - 4, area.width() * 0.24, cpu_specs(c)[:2], label=7.2, val=10.0, gap=6)
    _spec_cols(c, dx, cy + 24, area.width() * 0.24, cpu_specs(c)[2:], label=7.2, val=10.0, gap=6)
    # GPU ring at the right, details to its left
    cx2 = area.right() - r - 6
    ring_block(c, cx2, cy, r, "gpu", stroke=max(7.0, r * 0.17), center_size=max(17.0, r * 0.46),
               show_model=False)
    gw = area.width() * 0.24
    gx = cx2 - r - 22 - gw
    c.text_bl(gx, cy - 26, "GPU", 10.0, "gpu", 800)
    c.text(QRectF(gx, cy - 23, gw, 15), c.elide(gpu_model(d), gw, 9.4, 560), 9.4, "muted", 560, elide=True)
    _spec_cols(c, gx, cy - 4, gw, gpu_specs(c)[:2], label=7.2, val=10.0, gap=6)
    _spec_cols(c, gx, cy + 24, gw, gpu_specs(c)[2:], label=7.2, val=10.0, gap=6)
    # Center divider
    c.vsep(area.center().x(), area.top() + 18, area.height() - 36, "border", 0.55)
    band(c, QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h),
         ("ram", "swap", "net", "disk", "pwr"), style="tile", gap=6, value_size=12.2,
         label_size=7.7, sub_size=7.9, radius=9, pad=8)


# ===========================================================================
# 23. Memory First — RAM and SWAP first
# ===========================================================================
def memory_first(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    foot_h = 52.0
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - foot_h - 24.0)
    top_h = 86.0
    x, w = area.left(), area.width()
    # RAM and SWAP big meters on top
    for i, (tag, value, pct, accent, sub) in enumerate((
        ("RAM", d.ram.used_total, d.ram.pct_value, "ram", f"{d.ram.pct_text} · {d.ram.type_freq}"),
        ("SWAP", d.swap.used_total, d.swap.pct_value, "swap", f"{d.swap.pct_text} used"),
    )):
        ry = area.top() + i * (top_h / 2.0)
        c.text_bl(x, ry + 15, tag, 9.4, accent, 800)
        bx = x + 58
        bw = w - 58
        c.bar(QRectF(bx, ry + 4, bw, 16), pct, accent, radius=8)
        c.draw_value_rect(QRectF(bx, ry + 4, bw - 10, 16), value, 10.8, "text", 720,
                          align="right", elide=True)
        c.text(QRectF(bx, ry + 23, bw, 13), sub, 8.4, "muted", 500, elide=True)
    # CPU / GPU compact cards underneath
    mid_y = area.top() + top_h + 4
    mid_h = area.bottom() - mid_y
    gap = 9.0
    cw = (w - gap) / 2.0
    hero_block(c, QRectF(x, mid_y, cw, mid_h), "cpu", value_size=29, radius=11, label_size=9.0,
               model_size=9.6, bar_h=5.0, pad=12)
    hero_block(c, QRectF(x + cw + gap, mid_y, cw, mid_h), "gpu", value_size=29, radius=11,
               label_size=9.0, model_size=9.6, bar_h=5.0, pad=12)
    flat_band(c, QRectF(c.x + 18, c.y + c.h - 14 - foot_h + 4, c.w - 36, foot_h - 8),
              ("net", "disk", "pwr"), rich=True, value_size=12.2, label_size=7.6, sub_size=7.8, pad=2)


# ===========================================================================
# 24. Double Cards — paired cards
# ===========================================================================
def double_cards(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    foot_h = 20.0
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - foot_h - 20.0)
    gap = 7.0
    r1 = max(76.0, area.height() * 0.40)
    r2 = max(52.0, area.height() * 0.28)
    r3 = area.height() - r1 - r2 - gap * 2
    cw = (area.width() - gap) / 2.0
    hero_block(c, QRectF(area.left(), area.top(), cw, r1), "cpu", value_size=25, radius=11,
               label_size=8.8, model_size=9.2, bar_h=4.5, pad=11, spec_cols=4)
    hero_block(c, QRectF(area.left() + cw + gap, area.top(), cw, r1), "gpu", value_size=25,
               radius=11, label_size=8.8, model_size=9.2, bar_h=4.5, pad=11, spec_cols=4)
    y2 = area.top() + r1 + gap
    draw_cell(c, QRectF(area.left(), y2, cw, r2), "ram", style="tile", rich=True, value_size=15.5,
              label_size=8.0, sub_size=8.0, radius=10, pad=10, bar=True, max_lines=1)
    draw_cell(c, QRectF(area.left() + cw + gap, y2, cw, r2), "swap", style="tile", rich=True,
              value_size=15.5, label_size=8.0, sub_size=8.0, radius=10, pad=10, bar=True, max_lines=1)
    y3 = y2 + r2 + gap
    draw_cell(c, QRectF(area.left(), y3, cw, r3), "net", style="tile", rich=True, value_size=14.0,
              label_size=8.0, sub_size=8.0, radius=10, pad=10, max_lines=1)
    draw_cell(c, QRectF(area.left() + cw + gap, y3, cw, r3), "disk", style="tile", rich=True,
              value_size=14.0, label_size=8.0, sub_size=7.8, radius=10, pad=9, bar=True, max_lines=2)
    c.text(QRectF(area.left(), area.bottom() + 3, area.width(), foot_h), 
           f"POWER  ·  PL1 {d.power.pl1}  ·  PL2 {d.power.pl2}", 8.8, "muted", 620,
           align=ALIGN_CENTER)


# ===========================================================================
# 25. Centered — centered and symmetrical
# ===========================================================================
def centered(c) -> None:
    c.background()
    centered_header(c)
    d = c.d
    foot_h = 58.0
    area = QRectF(c.x + 16, c.y + 48, c.w - 32, c.h - 48 - foot_h - 24.0)
    gap = 30.0
    cw = (area.width() - gap) / 2.0
    c.vsep(area.center().x(), area.top() + 8, area.height() - 16, "border", 0.7)
    for i, kind in enumerate(("cpu", "gpu")):
        g = d.cpu if kind == "cpu" else d.gpu
        accent = kind
        model = d.cpu.model_short if kind == "cpu" else gpu_model(d)
        cx = area.left() + i * (cw + gap)
        mid = cx + cw / 2.0
        c.text(QRectF(cx, area.top(), cw, 14), kind.upper(), 9.6, accent, 800, align=ALIGN_CENTER)
        c.text(QRectF(cx, area.top() + 15, cw, 15), c.elide(model, cw, 9.6, 560), 9.6, "muted", 560,
               align=ALIGN_CENTER, elide=True)
        big = max(34.0, min(48.0, area.height() * 0.25))
        c.draw_value_rect(QRectF(cx, area.top() + 34, cw, big + 10), g.usage_text, big, "text",
                          710, align="center", elide=True)
        by = area.top() + 42 + big
        bw = min(cw * 0.72, 240.0)
        c.bar(QRectF(mid - bw / 2.0, by, bw, 6), g.usage_pct, accent, radius=3)
        specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
        sw = min(cw, 280.0)
        _spec_cols(c, mid - sw / 2.0, by + 16, sw, specs, label=7.2, val=10.2, gap=6, align="center")
    fr = QRectF(c.x + 18, c.y + c.h - 14 - foot_h + 2, c.w - 36, foot_h - 2)
    c.hsep(fr.left(), fr.top() - 4, fr.width(), "border", 0.6)
    flat_band(c, fr, ("ram", "swap", "net", "disk", "pwr"), value_size=12.2, label_size=7.5,
              sub_size=7.8, separators=False, align="center", pad=2)


# ===========================================================================
# 26. Grid Data — metric grid
# ===========================================================================
def grid_data(c) -> None:
    c.background()
    top = draw_header(c)
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - 14.0)
    keys = (("cpu", "gpu", "ram", "swap"), ("net", "disk", "pl1", "pl2"))
    cols, rows = 4, 2
    cw = area.width() / cols
    rh = area.height() / rows
    c.stroke_rect(area.adjusted(0.5, 0.5, -0.5, -0.5), "border", 6.0, 1.0, 0.85)
    for ri in range(rows):
        for ci in range(cols):
            r = QRectF(area.left() + ci * cw, area.top() + ri * rh, cw, rh)
            draw_cell(c, r, keys[ri][ci], style="flat", rich=True, value_size=17.0,
                      label_size=8.2, sub_size=8.0, pad=12, max_lines=3)
            if ci > 0:
                c.vsep(r.left(), r.top(), r.height(), "border", 0.7)
            if ri > 0 and ci == 0:
                c.hsep(area.left(), r.top(), area.width(), "border", 0.7)
    c.hsep(area.left(), area.top() + rh, area.width(), "border", 0.7)


# ===========================================================================
# 27. Offset — asymmetrical layout
# ===========================================================================
def offset(c) -> None:
    c.background()
    top = draw_header(c)
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - 14.0)
    d = c.d
    bottom_h = max(68.0, min(98.0, area.height() * 0.35))
    top_h = area.height() - bottom_h - 8.0
    lw = area.width() * 0.58
    hero_block(c, QRectF(area.left(), area.top(), lw, top_h), "cpu", value_size=30, radius=12,
               label_size=9.2, model_size=9.8, bar_h=5.5, pad=13)
    gr = QRectF(area.left() + lw + 10, area.top() + min(30.0, top_h * 0.22),
                area.width() - lw - 10, top_h - min(30.0, top_h * 0.22))
    hero_block(c, gr, "gpu", value_size=26, radius=12, label_size=8.8, model_size=9.2,
               bar_h=5.0, pad=12)
    by = area.bottom() - bottom_h
    lw2 = area.width() * 0.34
    half = (lw2 - 6.0) / 2.0
    draw_cell(c, QRectF(area.left(), by, half, bottom_h), "ram", style="tile", rich=True,
              value_size=12.6, label_size=7.5, sub_size=7.6, radius=10, pad=9, bar=True, max_lines=2)
    draw_cell(c, QRectF(area.left() + half + 6, by, half, bottom_h), "swap", style="tile", rich=True,
              value_size=12.6, label_size=7.5, sub_size=7.6, radius=10, pad=9, bar=True, max_lines=1)
    rx = area.left() + lw2 + 8
    rw = area.right() - rx
    gap = 6.0
    cw = (rw - gap * 2) / 3.0
    for i, key in enumerate(("net", "disk", "pwr")):
        draw_cell(c, QRectF(rx + i * (cw + gap), by, cw, bottom_h), key, style="tile", rich=True,
                  value_size=12.2, label_size=7.4, sub_size=7.5, radius=10, pad=8,
                  bar=(key == "disk"), max_lines=2)


# ===========================================================================
# 28. Outline Pills — thin rounded outlines
# ===========================================================================
def outline_pills(c) -> None:
    c.background(radius=18.0)
    top = draw_header(c)
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - 14.0)
    gap = 8.0
    pill_h = (area.height() - gap * 3) * 0.29
    small_h = (area.height() - pill_h * 2 - gap * 3) / 2.0
    # CPU and GPU pills
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(area.left(), area.top() + i * (pill_h + gap), area.width(), pill_h)
        g = c.d.cpu if kind == "cpu" else c.d.gpu
        accent = kind
        model = c.d.cpu.model_short if kind == "cpu" else gpu_model(c.d)

        def body_cpu(rr, kind=kind, g=g, accent=accent, model=model):
            c.fill_rect(QRectF(rr.left(), rr.top() + 10, 3, rr.height() - 20), c.col(accent, 0.9))
            c.text_bl(rr.left() + 16, rr.top() + 17, kind.upper(), 10.0, accent, 800)
            c.text(QRectF(rr.left() + 16, rr.top() + 21, rr.width() * 0.24, 14),
                   c.elide(model, rr.width() * 0.24, 9.2, 540), 9.2, "muted", 540, elide=True)
            c.draw_value_rect(QRectF(rr.right() - 140, rr.top() + 4, 124, 24), g.usage_text, 20.0,
                              "text", 720, align="right")
            specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
            sx = rr.left() + rr.width() * 0.36
            sw = rr.width() * 0.42
            _spec_cols(c, sx, rr.top() + 9, sw, specs, label=6.8, val=9.2, gap=5)
            c.bar(QRectF(rr.left() + 16, rr.bottom() - 9, rr.width() - 32, 3), g.usage_pct,
                  accent, radius=1.5)

        pill(c, r, body_cpu, accent, radius=pill_h / 2.0, border_alpha=0.7, fill_alpha=0.08, border_w=1.3)
    # RAM / SWAP / NET pills and DISK / PWR pills
    y1 = area.top() + (pill_h + gap) * 2
    cw3 = (area.width() - gap * 2) / 3.0
    for i, key in enumerate(("ram", "swap", "net")):
        r = QRectF(area.left() + i * (cw3 + gap), y1, cw3, small_h)
        accent = metric_info(c, key)["accent"]

        def body_small(rr, key=key):
            draw_cell(c, rr.adjusted(6, 4, -6, -4), key, style="flat", rich=True, value_size=12.2,
                      label_size=7.2, sub_size=7.4, pad=8, max_lines=1)

        pill(c, r, body_small, accent, radius=min(18.0, small_h / 2.0), border_alpha=0.6,
             fill_alpha=0.07, border_w=1.2)
    y2 = y1 + small_h + gap
    cw2 = (area.width() - gap) / 2.0
    for i, key in enumerate(("disk", "pwr")):
        r = QRectF(area.left() + i * (cw2 + gap), y2, cw2, small_h)
        accent = metric_info(c, key)["accent"]

        def body_small2(rr, key=key):
            draw_cell(c, rr.adjusted(8, 4, -8, -4), key, style="flat", rich=True, value_size=12.6,
                      label_size=7.3, sub_size=7.4, pad=8, max_lines=2)

        pill(c, r, body_small2, accent, radius=min(18.0, small_h / 2.0), border_alpha=0.6,
             fill_alpha=0.07, border_w=1.2)


# ===========================================================================
# 29. Bold Contrast — high contrast and bold values
# ===========================================================================
def bold_contrast(c) -> None:
    c.background(radius=10.0, border=True)
    top = draw_header(c)
    band_h = 62.0
    main_h = c.h - (top - c.y) - band_h - 28.0
    gap = 9.0
    cw = (c.w - 32 - gap) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(c.x + 16 + i * (cw + gap), top + 2, cw, main_h)
        card_base(c, r, 3, "surface", alpha=0.95, accent=kind, accent_side="top", accent_w=6.0)
        hero_block(c, r, kind, value_size=41, radius=3, label_size=10.0, model_size=10.4,
                   bar_h=10.0, pad=14, style="plain")
        c.stroke_rect(r.adjusted(0.5, 0.5, -0.5, -0.5), kind, 3, 1.6, 0.65)
    fr = QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h)
    keys = ("ram", "swap", "net", "disk", "pwr")
    bg = 6.0
    cwid = (fr.width() - bg * 4) / 5.0
    for i, key in enumerate(keys):
        rr = QRectF(fr.left() + i * (cwid + bg), fr.top(), cwid, fr.height())
        draw_cell(c, rr, key, style="tile", rich=False, value_size=14.2, label_size=8.0,
                  sub_size=8.2, radius=3, pad=10, max_lines=2)
        accent = metric_info(c, key)["accent"]
        c.fill_rect(QRectF(rr.left(), rr.top(), rr.width(), 4), c.col(accent, 0.95))
        c.stroke_rect(rr.adjusted(0.5, 0.5, -0.5, -0.5), "border", 3, 1.0, 0.6)


# ===========================================================================
# 30. Corner Detail — decorative corner details
# ===========================================================================
def corner_detail(c) -> None:
    c.background()
    top = draw_header(c)
    band_h = 62.0
    main_h = c.h - (top - c.y) - band_h - 28.0
    gap = 9.0
    cw = (c.w - 32 - gap) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(c.x + 16 + i * (cw + gap), top + 2, cw, main_h)
        card_base(c, r, 10, "surface", alpha=0.9)
        corner_brackets_rect(c, r, kind, length=15.0, inset=5.0, width=1.6, alpha=0.85)
        hero_block(c, r.adjusted(4, 4, -4, -4), kind, value_size=36, radius=8, label_size=9.6,
                   model_size=10.0, bar_h=6.0, pad=13, style="plain")
    fr = QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h)
    keys = ("ram", "swap", "net", "disk", "pwr")
    bg = 7.0
    cwid = (fr.width() - bg * 4) / 5.0
    for i, key in enumerate(keys):
        rr = QRectF(fr.left() + i * (cwid + bg), fr.top(), cwid, fr.height())
        draw_cell(c, rr, key, style="tile", rich=False, value_size=12.4, label_size=7.7,
                  sub_size=7.9, radius=9, pad=10, max_lines=2)
        accent = metric_info(c, key)["accent"]
        corner_brackets_rect(c, rr, accent, length=6.0, inset=4.0, width=1.2, alpha=0.75)


# ===========================================================================
# 31. Reverse Stack — reversed information order
# ===========================================================================
def reverse_stack(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    area = QRectF(c.x + 16, top + 2, c.w - 32, c.h - (top - c.y) - 14.0)
    band_h = 60.0
    gap = 8.0
    row_h = (area.height() - band_h - gap * 2) / 2.0
    # System metrics first (the "footer" from other layouts).
    fr = QRectF(area.left(), area.top(), area.width(), band_h)
    band(c, fr, ("ram", "swap", "net", "disk", "pwr"), style="tile", gap=6, value_size=12.2,
         label_size=7.6, sub_size=7.8, radius=9, pad=8)
    # GPU above CPU.
    gy = area.top() + band_h + gap
    _compact_row(c, QRectF(area.left(), gy, area.width(), row_h), "gpu", style="tile",
                 value_size=28, radius=11, pad=12, bar_h=5.0)
    cy = gy + row_h + gap
    _compact_row(c, QRectF(area.left(), cy, area.width(), row_h), "cpu", style="tile",
                 value_size=28, radius=11, pad=12, bar_h=5.0)


# ===========================================================================
# 32. Flat Lines — flat rows without cards
# ===========================================================================
def flat_lines(c) -> None:
    c.background(border=False, color="bg")
    top = draw_header(c, pad=18, pill=False)
    d = c.d
    area = QRectF(c.x + 18, top + 2, c.w - 36, c.h - (top - c.y) - 70.0)
    gap = 20.0
    cw = (area.width() - gap) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        g = d.cpu if kind == "cpu" else d.gpu
        accent = kind
        model = d.cpu.model_short if kind == "cpu" else gpu_model(d)
        cx = area.left() + i * (cw + gap)
        mid = cx + cw / 2.0
        c.text_bl(cx, area.top() + 13, kind.upper(), 10.0, accent, 800)
        c.text(QRectF(cx, area.top() + 17, cw, 14), c.elide(model, cw, 9.2, 540), 9.2, "muted", 540, elide=True)
        big = max(30.0, min(44.0, area.height() * 0.34))
        c.draw_value_rect(QRectF(cx, area.top() + 32, cw, big + 8), g.usage_text, big, "text", 680,
                          align="center", elide=True)
        c.line(cx, area.top() + 42 + big, cx + cw, area.top() + 42 + big, "border", 1.0, 0.7)
        c.line(cx, area.top() + 42 + big, cx + cw * max(0.0, min(100.0, g.usage_pct)) / 100.0,
               area.top() + 42 + big, accent, 2.4)
        specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
        _spec_cols(c, cx, area.top() + 50 + big, cw, specs, label=7.2, val=10.0, gap=6)
    fy = area.bottom() + 10
    c.hsep(area.left(), fy, area.width(), "border", 0.6)
    flat_band(c, QRectF(area.left(), fy + 6, area.width(), c.y + c.h - 14 - (fy + 6)),
              ("ram", "swap", "net", "disk", "pwr"), value_size=12.4, label_size=7.6,
              sub_size=7.9, separators=True, pad=4)


# ===========================================================================
# 33. Micro Panel — ultra-compact panel (narrow)
# ===========================================================================
def micro_panel(c) -> None:
    c.background(radius=14.0)
    top = draw_header(c, pad=12, status_size=8.8)
    d = c.d
    area = QRectF(c.x + 12, top + 1, c.w - 24, c.h - (top - c.y) - 11.0)
    x, w = area.left(), area.width()
    block_h = max(52.0, min(74.0, area.height() * 0.255))
    gap = 6.0
    for i, kind in enumerate(("cpu", "gpu")):
        g = d.cpu if kind == "cpu" else d.gpu
        accent = kind
        model = d.cpu.model_short if kind == "cpu" else gpu_model(d)
        r = QRectF(x, area.top() + i * (block_h + gap), w, block_h)
        card_base(c, r, 10, "surface", alpha=0.9)
        c.text_bl(x + 11, r.top() + 16, kind.upper(), 8.8, accent, 800)
        c.text(QRectF(x + 11 + c.text_w(kind.upper(), 8.8, 800) + 6, r.top() + 5,
                      w - 100, 14), c.elide(model, w - 100, 8.4, 540), 8.4, "muted", 540, elide=True)
        c.draw_value_rect(QRectF(r.right() - 90, r.top() + 3, 80, 22), g.usage_text, 16.5, "text", 720,
                          align="right", elide=True)
        c.bar(QRectF(x + 11, r.top() + 24, w - 22, 4.5), g.usage_pct, accent, radius=2.2)
        specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
        _spec_cols(c, x + 11, r.top() + 33, w - 22, specs, label=6.2, val=8.4, gap=4)
    y = area.top() + 2 * block_h + gap * 2 + 2
    rows = [
        ("RAM", d.ram.type_freq, f"{d.ram.used_total}  {d.ram.pct_text}", d.ram.pct_value, "ram"),
        ("SWAP", "swap", f"{d.swap.used_total}  {d.swap.pct_text}", d.swap.pct_value, "swap"),
        ("NET", "up / down", f"↑ {d.net.up}  ↓ {d.net.down}", None, "net"),
        ("DISK", d.disk.model_short, f"{d.disk.active}  R {d.disk.read} W {d.disk.write}",
         d.disk.active_pct, "disk"),
        ("POWER", "PL1 / PL2", f"PL1 {d.power.pl1}  PL2 {d.power.pl2}", None, "power"),
    ]
    avail = area.bottom() - y
    weights = [0.23, 0.19, 0.18, 0.23, 0.17]
    for i, (tag, sub, value, pct, accent) in enumerate(rows):
        rh = avail * weights[i]
        if i > 0:
            c.hsep(x, y, w, "border", 0.5)
        size = max(8.2, min(9.2, rh * 0.34))
        c.text_bl(x, y + 14, tag, size - 0.8, accent, 780)
        c.text(QRectF(x + 46, y + 2, w * 0.34, 14), c.elide(sub, w * 0.34, size - 1.4, 520),
               size - 1.4, "muted", 520, elide=True)
        c.draw_value_rect(QRectF(x, y + 1, w, rh * 0.52), value, size + 1.6, "text", 650,
                          align="right", elide=True)
        if pct is not None:
            c.bar(QRectF(x, y + rh - 11, w, 3.2), pct, accent, radius=1.6)
        y += rh


# ===========================================================================
# 34. Sharp Blocks — sharp-edged blocks
# ===========================================================================
def sharp_blocks(c) -> None:
    c.background(radius=0.0, border=True, color="bg")
    top = draw_header(c, pill=False)
    band_h = 62.0
    main_h = c.h - (top - c.y) - band_h - 28.0
    gap = 6.0
    cw = (c.w - 32 - gap) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(c.x + 16 + i * (cw + gap), top + 2, cw, main_h)
        c.fill_rect(r, c.col("surface", 0.95), border="border")
        c.fill_rect(QRectF(r.left(), r.top(), r.width(), 4), c.col(kind, 0.95))
        hero_block(c, r, kind, value_size=36, radius=0.0, label_size=9.6, model_size=10.0,
                   bar_h=7.0, pad=14, style="plain")
    fr = QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h)
    keys = ("ram", "swap", "net", "disk", "pwr")
    bg = 6.0
    cwid = (fr.width() - bg * 4) / 5.0
    for i, key in enumerate(keys):
        rr = QRectF(fr.left() + i * (cwid + bg), fr.top(), cwid, fr.height())
        draw_cell(c, rr, key, style="block", rich=False, value_size=12.4, label_size=7.7,
                  sub_size=7.9, pad=10, max_lines=2)
        accent = metric_info(c, key)["accent"]
        c.fill_rect(QRectF(rr.left(), rr.top(), 3.5, rr.height()), c.col(accent, 0.95))
