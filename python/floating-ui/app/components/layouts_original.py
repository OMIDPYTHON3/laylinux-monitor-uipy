"""Native renderers for the 8 non-inline Original Layouts.

One-Line and Ultra Compact (inline=True) are painted by ``lines.draw_line``.
Every renderer reads only :class:`~app.model.DesignData` and the active palette.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF

from .layouts_common import (
    band, card_base, content, cpu_specs, draw_cell, draw_header, flat_band,
    gpu_model, gpu_specs, hero_block, ascii_row, metric_info,
)
from .primitives import ALIGN_CENTER, ALIGN_LEFT, ALIGN_RIGHT, with_alpha


# ---------------------------------------------------------------------------
# Big Readout — large, readable values
# ---------------------------------------------------------------------------
def big_readout(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    body = QRectF(c.x + 16, top + 4, c.w - 32, c.h - (top - c.y) - 86)
    left = QRectF(body.left(), body.top(), body.width() * 0.49, body.height())
    right = QRectF(body.left() + body.width() * 0.51, body.top(), body.width() * 0.49, body.height())
    c.vsep(body.center().x(), body.top() + 6, body.height() - 12, "border", 0.8)

    # CPU hero
    x, y, w = left.left(), left.top(), left.width()
    c.text_bl(x, y + 12, "CPU", 10.5, "cpu", 800)
    c.text_bl(x + c.text_w("CPU", 10.5, 800) + 8, y + 12, d.cpu.model_short, 10.0, "muted", 560)
    big = min(64.0, max(36.0, left.height() * 0.42))
    c.draw_value_rect(QRectF(x, y + 16, w, big + 12), d.cpu.usage_text, big, "text", 720)
    bar_y = y + 24 + big
    c.bar(QRectF(x, bar_y, w, 7), d.cpu.usage_pct, "cpu", radius=3.5)
    sy = bar_y + 16
    row_h = max(26.0, min(42.0, left.bottom() - sy))
    if left.bottom() - sy > 24:
        gap = 6.0
        cw = (w - gap * 3) / 4.0
        for i, (lab, val) in enumerate(cpu_specs(c)):
            sx = x + i * (cw + gap)
            c.text(QRectF(sx, sy, cw, 12), lab.upper(), 7.8, "muted", 650, elide=True)
            c.draw_value_rect(QRectF(sx, sy + 11, cw, row_h - 11), val, 11.2, "text", 620, elide=True)

    # GPU hero (slightly smaller than CPU)
    gx, gy, gw = right.left(), right.top(), right.width()
    c.text_bl(gx, gy + 12, "GPU", 10.5, "gpu", 800)
    c.text_bl(gx + c.text_w("GPU", 10.5, 800) + 8, gy + 12,
              c.elide(gpu_model(d), gw - 44, 10.0, 560), 10.0, "muted", 560)
    gbig = min(46.0, max(28.0, right.height() * 0.31))
    c.draw_value_rect(QRectF(gx, gy + 16, gw, gbig + 10), d.gpu.usage_text, gbig, "text", 700)
    gbar_y = gy + 22 + gbig
    c.bar(QRectF(gx, gbar_y, gw, 6), d.gpu.usage_pct, "gpu", radius=3)
    gsy = gbar_y + 14
    if right.bottom() - gsy > 22:
        gap = 6.0
        cw = (gw - gap * 3) / 4.0
        for i, (lab, val) in enumerate(gpu_specs(c)):
            sx = gx + i * (cw + gap)
            c.text(QRectF(sx, gsy, cw, 12), lab.upper(), 7.6, "muted", 650, elide=True)
            c.draw_value_rect(QRectF(sx, gsy + 10, cw, 22), val, 10.6, "text", 600, elide=True)

    strip = QRectF(c.x + 16, c.y + c.h - 72, c.w - 32, 56)
    c.card(strip, 10, "surface", border=True, alpha=0.7, border_alpha=0.75)
    flat_band(c, strip.adjusted(10, 7, -10, -7), ("ram", "swap", "net", "disk", "pwr"),
              value_size=12.4, label_size=7.8, sub_size=8.0)


# ---------------------------------------------------------------------------
# Horizontal — CPU and GPU side by side
# ---------------------------------------------------------------------------
def horizontal(c) -> None:
    c.background()
    top = draw_header(c)
    band_h = 60.0
    main_h = c.h - (top - c.y) - band_h - 26.0
    gap = 8.0
    cw = (c.w - 32 - gap) / 2.0
    y = top + 2
    hero_block(c, QRectF(c.x + 16, y, cw, main_h), "cpu", value_size=34, spec_cols=4,
               label_size=9.6, model_size=10.2, bar_h=6.0, radius=12)
    hero_block(c, QRectF(c.x + 16 + cw + gap, y, cw, main_h), "gpu", value_size=34, spec_cols=4,
               label_size=9.6, model_size=10.2, bar_h=6.0, radius=12)
    band(c, QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h),
         ("ram", "swap", "net", "disk", "pwr"), style="tile", gap=6,
         value_size=12.2, label_size=7.7, sub_size=7.9, radius=9, pad=8)


# ---------------------------------------------------------------------------
# Vertical Stack — CPU and GPU stacked
# ---------------------------------------------------------------------------
def vertical_stack(c) -> None:
    c.background()
    top = draw_header(c)
    band_h = 60.0
    avail = c.h - (top - c.y) - band_h - 28.0
    row_h = (avail - 8.0) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(c.x + 16, top + 2 + i * (row_h + 8), c.w - 32, row_h)
        hero_block(c, r, kind, value_size=27, specs=True, spec_cols=4, label_size=8.8,
                   model_size=9.4, bar_h=5.0, radius=11, sub_specs=False, pad=11)
        # Inline spec strip on the right side of the row.
        specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
        w = r.width()
        sx = r.left() + w * 0.56
        sw = (r.right() - 12 - sx) / 4.0
        for j, (lab, val) in enumerate(specs):
            cx = sx + j * sw
            c.text(QRectF(cx, r.top() + 11, sw - 4, 12), lab.upper(), 7.5, "muted", 650, elide=True)
            c.draw_value_rect(QRectF(cx, r.top() + 24, sw - 4, 22), val, 11.4, "text", 620, elide=True)
    band(c, QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h),
         ("ram", "swap", "net", "disk", "pwr"), style="tile", gap=6,
         value_size=12.2, label_size=7.7, sub_size=7.9, radius=9, pad=8)


# ---------------------------------------------------------------------------
# Card Split — separate cards
# ---------------------------------------------------------------------------
def card_split(c) -> None:
    c.background(border=False, radius=c.radius)
    top = draw_header(c)
    band_h = 62.0
    main_h = c.h - (top - c.y) - band_h - 26.0
    gap = 9.0
    cw = (c.w - 32 - gap) / 2.0
    y = top + 2
    for i, kind in enumerate(("cpu", "gpu")):
        r = QRectF(c.x + 16 + i * (cw + gap), y, cw, main_h)
        # Elevated separate visual card.
        c.card(QRectF(r.left(), r.top() + 2, r.width(), r.height()), 13, "bg2",
               border=False, alpha=0.55, border_alpha=0.0)
        hero_block(c, r, kind, value_size=36, spec_cols=4, label_size=9.6, model_size=10.0,
                   bar_h=6.0, radius=13, pad=13)
        accent = "cpu" if kind == "cpu" else "gpu"
        c.line(r.left() + 13, r.top() + r.height() - 4, r.left() + 58, r.top() + r.height() - 4,
               accent, 2.2, 0.85)
    bx = QRectF(c.x + 16, c.y + c.h - 14 - band_h, c.w - 32, band_h)
    band(c, bx, ("ram", "swap", "net", "disk", "pwr"), style="tile", gap=9,
         value_size=12.6, label_size=7.8, sub_size=8.0, radius=11, pad=9, bg_alpha=0.96)


# ---------------------------------------------------------------------------
# Terminal — terminal-inspired appearance
# ---------------------------------------------------------------------------
def terminal(c) -> None:
    c.background(radius=6.0, color="bg", border=True)
    d = c.d
    pad = 14.0
    x = c.x + pad
    y = c.y + 20.0
    w = c.w - pad * 2
    # Minimal prompt header, no application name.
    end = c.status(x, y, 9.2, pill=False, show_sample=True)
    if c.name:
        c.text_bl(end + 8, y + 3.2, c.elide(c.name, 160, 9.4, 600, True), 9.4, "muted", 600, True)
    c.text(QRectF(x + w - 150, y - 9, 150, 18), d.updated_label, 9.0, "muted", 560, True,
           ALIGN_RIGHT, alpha=0.85)
    c.hsep(x, y + 12, w, "border", 0.8)
    line_h = max(22.0, (c.h - 54.0) / 7.0)
    size = max(8.4, min(10.6, line_h * 0.46))
    ty = y + 14 + line_h * 0.72
    bar_w = max(8, min(14, int((w - 380) / 9))) if w > 420 else 8
    rows = [
        ("CPU", d.cpu.model_short, d.cpu.usage_pct, "cpu",
         f"{d.cpu.clock}  {d.cpu.temp}  {d.cpu.power}  {d.cpu.voltage}"),
        ("GPU", gpu_model(d), d.gpu.usage_pct, "gpu",
         f"{d.gpu.clock}  {d.gpu.temp}  {d.gpu.power}  {d.gpu.voltage}"),
        ("RAM", f"{d.ram.used_total}  {d.ram.type_freq}", d.ram.pct_value, "ram",
         f"USED {d.ram.pct_text}"),
        ("SWP", d.swap.used_total, d.swap.pct_value, "swap", f"USED {d.swap.pct_text}"),
        ("NET", f"^ {d.net.up}", None, "net", f"v {d.net.down}"),
        ("DSK", d.disk.model_short, d.disk.active_pct, "disk",
         f"R {d.disk.read}  W {d.disk.write}"),
        ("PWR", f"PL1 {d.power.pl1}", None, "power", f"PL2 {d.power.pl2}"),
    ]
    for i, (tag, text, pct, color, right) in enumerate(rows):
        yy = ty + i * line_h
        c.text_bl(x + 4, yy, "$" if i == 0 else " ", size, "muted", 600, True)
        ascii_row(c, x + 16, yy, w - 16, tag, text, pct, color, size=size, bar_w=bar_w, right=right)
        if i < len(rows) - 1:
            c.hsep(x, yy + line_h * 0.28, w, "border", 0.28)


# ---------------------------------------------------------------------------
# Side Rail — main information plus side rail
# ---------------------------------------------------------------------------
def side_rail(c) -> None:
    c.background()
    top = draw_header(c)
    rail_w = min(176.0, max(132.0, c.w * 0.24))
    main_w = c.w - 32 - rail_w - 9.0
    body_h = c.h - (top - c.y) - 14.0
    y = top + 2
    gap = 8.0
    row_h = (body_h - gap) / 2.0
    hero_block(c, QRectF(c.x + 16, y, main_w, row_h), "cpu", value_size=31, spec_cols=4,
               label_size=9.2, model_size=9.6, bar_h=5.0, radius=11, pad=12)
    hero_block(c, QRectF(c.x + 16, y + row_h + gap, main_w, row_h), "gpu", value_size=31,
               spec_cols=4, label_size=9.2, model_size=9.6, bar_h=5.0, radius=11, pad=12)
    rail = QRectF(c.x + c.w - 16 - rail_w, y, rail_w, body_h)
    c.card(rail, 12, "surface", border=True, alpha=0.9, border_alpha=0.9)
    c.fill_rect(QRectF(rail.left(), rail.top() + 10, 3, rail.height() - 20), c.col("accent2", 0.55))
    keys = ("ram", "swap", "net", "disk", "pwr")
    rh = (rail.height() - 16) / len(keys)
    for i, key in enumerate(keys):
        rr = QRectF(rail.left() + 8, rail.top() + 8 + i * rh, rail.width() - 14, rh)
        draw_cell(c, rr, key, style="flat", rich=False, value_size=12.0, label_size=7.6,
                  sub_size=7.9, pad=3, max_lines=2)
        if i > 0:
            c.hsep(rr.left(), rr.top(), rr.width(), "border", 0.6)


# ---------------------------------------------------------------------------
# Meter Focus — emphasis on utilisation meters
# ---------------------------------------------------------------------------
def meter_focus(c) -> None:
    c.background()
    top = draw_header(c)
    d = c.d
    bottom_h = 86.0
    body_top = top + 2
    body_h = c.h - (top - c.y) - bottom_h - 22.0
    x = c.x + 18
    w = c.w - 36
    rows = [
        ("CPU", d.cpu.model_short, d.cpu.usage_text, d.cpu.usage_pct, "cpu",
         f"{d.cpu.clock} · {d.cpu.temp} · {d.cpu.power} · {d.cpu.voltage}"),
        ("GPU", gpu_model(d), d.gpu.usage_text, d.gpu.usage_pct, "gpu",
         f"{d.gpu.clock} · {d.gpu.temp} · {d.gpu.power} · {d.gpu.voltage}"),
        ("RAM", d.ram.type_freq, d.ram.used_total, d.ram.pct_value, "ram",
         f"used {d.ram.pct_text}"),
        ("SWAP", "swap space", d.swap.used_total, d.swap.pct_value, "swap",
         f"used {d.swap.pct_text}"),
    ]
    rh = (body_h - 6) / len(rows)
    for i, (tag, sub, val, pct, color, detail) in enumerate(rows):
        ry = body_top + i * rh
        bar_h = max(18.0, min(28.0, rh * 0.42))
        # Left label column
        c.text_bl(x, ry + bar_h * 0.62, tag, 10.6, color, 800)
        c.text_bl(x, ry + bar_h * 0.62 + 14, c.elide(sub, 124, 8.8, 500), 8.8, "muted", 500)
        mx = x + 130
        mw = w - 130
        c.bar(QRectF(mx, ry + 4, mw, bar_h), pct, color, radius=bar_h / 2.0)
        # Value text inside/over the bar right edge
        c.draw_value_rect(QRectF(mx, ry + 4, mw - 10, bar_h), val, min(15.0, bar_h * 0.74),
                          "text", 720, align="right", elide=True)
        c.text(QRectF(mx, ry + 4 + bar_h + 2, mw, 14), detail, 8.6, "muted", 500, elide=True)
    # Footer: system metrics in three tiles (network, disk, power) with CPU/GPU PL info included.
    fy = c.y + c.h - 14 - bottom_h + 6
    fh = bottom_h - 2
    fw = (w - 16) / 3.0
    for i, key in enumerate(("net", "disk", "pwr")):
        rr = QRectF(x + i * (fw + 8), fy, fw, fh)
        draw_cell(c, rr, key, style="tile", rich=True, value_size=14.5, label_size=8.2,
                  sub_size=8.4, radius=10, pad=11, max_lines=2, bar=(key in ("disk",)))


# ---------------------------------------------------------------------------
# Flat Minimal — no frame or decoration
# ---------------------------------------------------------------------------
def flat_minimal(c) -> None:
    c.background(border=False, color="bg")
    top = draw_header(c, pad=18, pill=False)
    d = c.d
    x = c.x + 18
    w = c.w - 36
    footer_h = 58.0
    body_top = top + 2
    body_h = c.h - (top - c.y) - footer_h - 22.0
    gap = 24.0
    colw = (w - gap) / 2.0
    for i, kind in enumerate(("cpu", "gpu")):
        g = d.cpu if kind == "cpu" else d.gpu
        accent = "cpu" if kind == "cpu" else "gpu"
        cx = x + i * (colw + gap)
        c.text_bl(cx, body_top + 11, kind.upper(), 9.4, accent, 750)
        model = d.cpu.model_short if kind == "cpu" else gpu_model(d)
        c.text(QRectF(cx + 36, body_top + 1, colw - 36, 18), c.elide(model, colw - 36, 10.2, 540),
               10.2, "muted", 540, align=ALIGN_LEFT)
        big = min(40.0, max(26.0, body_h * 0.34))
        c.draw_value_rect(QRectF(cx, body_top + 16, colw, big + 8), g.usage_text, big, "text", 660)
        by = body_top + 22 + big
        # Thin hairline meter, no card.
        c.line(cx, by + 2, cx + colw, by + 2, "border", 2.0, 0.6)
        c.line(cx, by + 2, cx + colw * max(0.0, min(100.0, g.usage_pct)) / 100.0, by + 2,
               accent, 2.0)
        specs = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
        sw = colw / 4.0
        for j, (lab, val) in enumerate(specs):
            sx = cx + j * sw
            c.text(QRectF(sx, by + 12, sw, 12), lab.upper(), 7.4, "muted", 600, elide=True)
            c.draw_value_rect(QRectF(sx, by + 24, sw - 4, 20), val, 10.8, "text", 600, elide=True)
    fy = c.y + c.h - 14 - footer_h
    c.hsep(x, fy - 4, w, "border", 0.7)
    flat_band(c, QRectF(x, fy + 2, w, footer_h - 4), ("ram", "swap", "net", "disk", "pwr"),
              value_size=12.4, label_size=7.8, sub_size=8.0, separators=False, pad=2)
