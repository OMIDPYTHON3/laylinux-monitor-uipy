"""Shared building blocks for the native structural layout renderers."""

from __future__ import annotations

import math
from typing import Iterable, List, Optional, Sequence, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QLinearGradient, QPainterPath, QPen

from ..model import DesignData
from .primitives import (
    ALIGN_CENTER, ALIGN_LEFT, ALIGN_RIGHT, Canvas, ascii_bar, lighten, with_alpha,
)


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------
def gpu_model(d: DesignData) -> str:
    return d.gpu.model if d.gpu.present else "N/A"


def cpu_specs(c: Canvas) -> List[Tuple[str, str]]:
    return [("Clock", c.d.cpu.clock), ("Temp", c.d.cpu.temp),
            ("Power", c.d.cpu.power), ("Voltage", c.d.cpu.voltage)]


def gpu_specs(c: Canvas) -> List[Tuple[str, str]]:
    return [("Clock", c.d.gpu.clock), ("Temp", c.d.gpu.temp),
            ("Power", c.d.gpu.power), ("Voltage", c.d.gpu.voltage)]


def metric_info(c: Canvas, key: str, rich: bool = True) -> dict:
    d = c.d
    if key == "cpu":
        lines = [d.cpu.model_short, f"{d.cpu.clock} · {d.cpu.temp}", f"{d.cpu.power} · {d.cpu.voltage}"]
        if not rich:
            lines = [f"{d.cpu.clock} · {d.cpu.temp}"]
        return {"label": "CPU", "value": d.cpu.usage_text, "lines": lines,
                "pct": d.cpu.usage_pct, "accent": "cpu"}
    if key == "gpu":
        lines = [gpu_model(d), f"{d.gpu.clock} · {d.gpu.temp}", f"{d.gpu.power} · {d.gpu.voltage}"]
        if not rich:
            lines = [f"{d.gpu.clock} · {d.gpu.temp}"]
        return {"label": "GPU", "value": d.gpu.usage_text, "lines": lines,
                "pct": d.gpu.usage_pct, "accent": "gpu"}
    if key == "ram":
        return {"label": "RAM", "value": d.ram.used_total,
                "lines": [f"{d.ram.pct_text} · {d.ram.type_freq}"],
                "pct": d.ram.pct_value, "accent": "ram"}
    if key == "swap":
        return {"label": "SWAP", "value": d.swap.used_total,
                "lines": [d.swap.pct_text], "pct": d.swap.pct_value, "accent": "swap"}
    if key == "net":
        return {"label": "NETWORK", "value": f"↑ {d.net.up}",
                "lines": [f"↓ {d.net.down}"], "pct": None, "accent": "net"}
    if key == "disk":
        lines = [f"R {d.disk.read} · W {d.disk.write}"]
        if rich:
            lines = [d.disk.model_short, lines[0]]
        return {"label": "DISK", "value": d.disk.active, "lines": lines,
                "pct": d.disk.active_pct, "accent": "disk"}
    if key == "pwr":
        return {"label": "POWER · PL1", "value": d.power.pl1,
                "lines": [f"PL2 {d.power.pl2}"], "pct": None, "accent": "power"}
    if key == "pl1":
        return {"label": "PL1", "value": d.power.pl1, "lines": [], "pct": None, "accent": "power"}
    if key == "pl2":
        return {"label": "PL2", "value": d.power.pl2, "lines": [], "pct": None, "accent": "power"}
    return {"label": key.upper(), "value": "N/A", "lines": [], "pct": None, "accent": "accent"}


# ---------------------------------------------------------------------------
# Chrome / cards
# ---------------------------------------------------------------------------
def content(c: Canvas, top: float = 54.0, bottom: float = 14.0) -> QRectF:
    return QRectF(c.x + 16, c.y + top, c.w - 32, max(10.0, c.h - top - bottom))


def card_base(c: Canvas, r: QRectF, radius: float = 12.0, fill: str = "surface",
              alpha: float = 0.92, border_alpha: float = 0.9, gradient_to: Optional[str] = None,
              accent: Optional[str] = None, accent_side: str = "top", accent_w: float = 3.0,
              glow: Optional[str] = None) -> None:
    if glow:
        c.card(r, radius, "surface", border=False, alpha=0.0)
    c.card(r, radius, fill, border=True, border_color="border", alpha=alpha,
           border_alpha=border_alpha, gradient_to=gradient_to,
           top_accent=accent if accent_side == "top" else None,
           left_accent=accent if accent_side == "left" else None, accent_w=accent_w)


def corner_brackets_rect(c: Canvas, r: QRectF, color, length: float = 9.0,
                         inset: float = 6.0, width: float = 1.4, alpha: float = 0.8) -> None:
    x0, y0 = r.left() + inset, r.top() + inset
    x1, y1 = r.right() - inset, r.bottom() - inset
    col = c.col(color, alpha)
    for (cx, cy, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        c.line(cx, cy, cx + dx * length, cy, col, width)
        c.line(cx, cy, cx, cy + dy * length, col, width)


def draw_header(c: Canvas, pad: float = 16.0, pill: bool = True, status_size: float = 9.6,
                show_time: bool = True, right_text: Optional[str] = None) -> float:
    cy = c.y + pad + 11.0
    x = c.x + pad
    end = c.status(x, cy, status_size, pill)
    if c.name:
        nm = c.elide(c.name, min(170.0, c.w * 0.28), 9.8, 600)
        c.text_bl(end + 9, cy + 3.4, nm, 9.8, "muted", 600)
    right = right_text if right_text is not None else (c.d.updated_label if show_time else "")
    if right:
        c.text(QRectF(c.x + c.w - pad - 110, cy - 9, 110, 18), right, 9.2,
               "muted", 600, align=ALIGN_RIGHT, alpha=0.85)
    return c.y + pad + 26.0


def centered_header(c: Canvas, pad: float = 16.0, status_size: float = 9.6) -> float:
    cy = c.y + pad + 11.0
    sw = c.status_width(status_size, True, True)
    nm = c.elide(c.name, min(180.0, c.w * 0.3), 9.8, 600) if c.name else ""
    nw = c.text_w(nm, 9.8, 600) if nm else 0.0
    total = sw + ((10 + nw) if nm else 0.0)
    x = c.x + (c.w - total) / 2.0
    c.status(x, cy, status_size, True)
    if nm:
        c.text_bl(x + sw + 10, cy + 3.4, nm, 9.8, "muted", 600)
    c.text(QRectF(c.x + pad, cy - 9, c.w - pad * 2, 18), c.d.updated_label, 9.0,
           "muted", 600, align=ALIGN_CENTER, alpha=0.75)
    return c.y + pad + 26.0


# ---------------------------------------------------------------------------
# Metric cells and bands
# ---------------------------------------------------------------------------
def draw_cell(c: Canvas, rect: QRectF, key: str, *, style: str = "tile", rich: bool = False,
              value_size: float = 12.8, label_size: float = 8.0, sub_size: float = 8.2,
              radius: float = 10.0, align: str = "left", bar: bool = False,
              accent_side: Optional[str] = None, bg_alpha: float = 0.9,
              pad: float = 10.0, mono_label: bool = False, max_lines: int = 2,
              label_override: Optional[str] = None) -> None:
    info = metric_info(c, key, rich=rich)
    r = QRectF(rect)
    if style == "tile":
        c.card(r, radius, "surface", border=True, alpha=bg_alpha, border_alpha=0.85,
               top_accent=info["accent"] if accent_side == "top" else None,
               left_accent=info["accent"] if accent_side == "left" else None,
               accent_w=2.6)
    elif style == "soft":
        c.card(r, radius, "surface", border=True, border_color="border", alpha=0.7,
               border_alpha=0.35, gradient_to="surface2")
        c.line(r.left() + pad, r.top() + 1.2, r.right() - pad, r.top() + 1.2, "#ffffff", 1.0, 0.07)
    elif style == "glass":
        c.card(r, radius, "surface", border=True, border_color="text", alpha=0.34,
               border_alpha=0.16)
        c.line(r.left() + pad, r.top() + 1.2, r.right() - pad, r.top() + 1.2, "text", 1.0, 0.22)
    elif style == "block":
        c.fill_rect(r, c.col("surface", bg_alpha), border="border", border_w=1.0)
    elif style == "outline":
        c.round_rect(r, radius, with_alpha(c.col("surface"), 0.25),
                     with_alpha(c.col(info["accent"]), 0.55), 1.2)
    elif style == "flat":
        pass
    elif style == "wash":
        grad = QLinearGradient(r.left(), r.top(), r.right(), r.bottom())
        grad.setColorAt(0.0, c.col(info["accent"], 0.16))
        grad.setColorAt(1.0, c.col("surface", 0.55))
        path = QPainterPath()
        path.addRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
        c.p.fillPath(path, QBrush(grad))
        c.stroke_rect(r.adjusted(0.5, 0.5, -0.5, -0.5), "border", radius, 1.0, 0.75)

    align_flag = {"left": ALIGN_LEFT, "right": ALIGN_RIGHT, "center": ALIGN_CENTER}[align]
    accent = info["accent"]
    x = r.left() + pad
    y = r.top() + pad * 0.85
    w = r.width() - pad * 2
    label = (label_override or info["label"]).upper()
    c.text(QRectF(x, y, w, label_size + 4), label, label_size, accent, 700,
           mono_label, align_flag, elide=True)
    vy = y + label_size + 1.5
    vh = value_size + 5
    c.draw_value_rect(QRectF(x, vy, w, vh), info["value"], value_size, "text", 680,
                      False, align, elide=True)
    ly = vy + vh + 0.5
    for line in info["lines"][:max_lines]:
        if ly + sub_size + 2 > r.bottom() - (pad * 0.7 + (6 if bar else 0)):
            break
        c.text(QRectF(x, ly, w, sub_size + 3), str(line), sub_size, "muted", 500,
               align=align_flag, elide=True)
        ly += sub_size + 2.2
    if bar and info["pct"] is not None:
        by = r.bottom() - pad * 0.62 - 3.5
        c.bar(QRectF(x, by, w, 3.5), info["pct"], accent, radius=1.75)


def band(c: Canvas, r: QRectF, keys: Sequence[str], *, style: str = "tile",
         gap: float = 7.0, value_size: float = 12.8, label_size: float = 8.0,
         sub_size: float = 8.2, radius: float = 10.0, bar: bool = False,
         rich: bool = False, accent_side: Optional[str] = None, bg_alpha: float = 0.9,
         pad: float = 10.0, max_lines: int = 2) -> None:
    n = len(keys)
    if n == 0:
        return
    cw = (r.width() - gap * (n - 1)) / n
    for i, key in enumerate(keys):
        rr = QRectF(r.left() + i * (cw + gap), r.top(), cw, r.height())
        draw_cell(c, rr, key, style=style, rich=rich, value_size=value_size,
                  label_size=label_size, sub_size=sub_size, radius=radius, bar=bar,
                  accent_side=accent_side, bg_alpha=bg_alpha, pad=pad, max_lines=max_lines)


def flat_band(c: Canvas, r: QRectF, keys: Sequence[str], *, style: str = "flat",
              value_size: float = 12.6, label_size: float = 8.0, sub_size: float = 8.2,
              separators: bool = True, align: str = "left", rich: bool = False,
              pad: float = 4.0) -> None:
    n = len(keys)
    if n == 0:
        return
    cw = r.width() / n
    for i, key in enumerate(keys):
        rr = QRectF(r.left() + i * cw, r.top(), cw - 4, r.height())
        draw_cell(c, rr, key, style=style, rich=rich, value_size=value_size,
                  label_size=label_size, sub_size=sub_size, align=align, pad=pad,
                  max_lines=2)
        if separators and i > 0:
            c.vsep(r.left() + i * cw - 6, r.top() + 4, r.height() - 8, "border", 0.65)


def segmented_bar(c: Canvas, r: QRectF, pct: float, color, segments: int = 24,
                  gap: float = 2.0, alpha: float = 0.3) -> None:
    rr = QRectF(r)
    if rr.width() <= 0 or rr.height() <= 0:
        return
    sw = (rr.width() - gap * (segments - 1)) / segments
    n_on = int(round(max(0.0, min(100.0, float(pct or 0))) / 100.0 * segments))
    for i in range(segments):
        sr = QRectF(rr.left() + i * (sw + gap), rr.top(), sw, rr.height())
        if i < n_on:
            c.round_rect(sr, min(2.0, sw / 3.0), c.col(color, 0.95))
        else:
            c.round_rect(sr, min(2.0, sw / 3.0), c.col("border", alpha))


# ---------------------------------------------------------------------------
# Component blocks
# ---------------------------------------------------------------------------
def hero_block(c: Canvas, r: QRectF, kind: str, *, value_size: float = 38.0,
               radius: float = 12.0, style: str = "tile", specs: bool = True,
               spec_cols: int = 4, label_size: float = 9.4, model_size: float = 10.0,
               bar_h: float = 6.0, big_model: bool = False, sub_specs: bool = True,
               pad: float = 14.0, mono: bool = False, show_value_bar: bool = True,
               value_align: str = "left") -> None:
    """CPU/GPU summary card with usage, model, bar and clock/temp/power/voltage."""
    g = c.d.cpu if kind == "cpu" else c.d.gpu
    accent = "cpu" if kind == "cpu" else "gpu"
    model = g.model if (kind == "cpu" or c.d.gpu.present) else "N/A"
    usage_pct = g.usage_pct
    usage_text = g.usage_text
    fill = "surface"
    if style == "tile":
        card_base(c, r, radius, fill, alpha=0.92)
    elif style == "soft":
        card_base(c, r, radius, fill, alpha=0.85, border_alpha=0.35, gradient_to="surface2")
        c.line(r.left() + pad, r.top() + 1.3, r.right() - pad, r.top() + 1.3, "#ffffff", 1.0, 0.08)
    elif style == "glass":
        card_base(c, r, radius, fill, alpha=0.34, border_alpha=0.16)
        c.line(r.left() + pad, r.top() + 1.3, r.right() - pad, r.top() + 1.3, "text", 1.0, 0.22)
    elif style == "block":
        c.fill_rect(r, c.col("surface", 0.92), border="border")
    elif style == "plain":
        pass
    elif style == "outline":
        c.round_rect(r, radius, with_alpha(c.col("surface"), 0.22),
                     with_alpha(c.col(accent), 0.6), 1.3)
    elif style == "flatline":
        c.hsep(r.left(), r.bottom(), r.width(), "border", 0.7)

    align_flag = {"left": ALIGN_LEFT, "right": ALIGN_RIGHT, "center": ALIGN_CENTER}[value_align]
    x = r.left() + pad
    y = r.top() + pad * 0.85
    w = r.width() - pad * 2
    # tag + model
    tag = kind.upper()
    tag_w = c.text_w(tag, label_size, 750)
    c.text_bl(x, y + label_size, tag, label_size, accent, 750, mono)
    mx = x + tag_w + 8
    m_fit = c.elide(model, max(10.0, w - tag_w - 8), model_size if big_model else model_size - 0.7, 560)
    c.text(QRectF(mx, y - 2, w - tag_w - 8, label_size + 6), m_fit, model_size - 0.7, "muted", 560,
           mono, ALIGN_LEFT, elide=True)
    # value
    vy = y + label_size + 2.0
    if specs:
        spec_h = (label_size + 2 + (model_size + 3)) if sub_specs else 0.0
        value_h = max(value_size + 8, 26.0)
        avail_h = r.bottom() - pad * 0.8 - vy - spec_h - (bar_h + 8 if show_value_bar else 0)
        if avail_h > 12:
            value_h = max(min(value_h, avail_h), 18.0)
    else:
        value_h = max(value_size + 8, 26.0)
    if value_align == "left":
        vw = c.value_width(usage_text, value_size, 700, mono)
        c.draw_value_rect(QRectF(x, vy, min(w, vw + 4), value_h), usage_text, value_size,
                          "text", 700, mono, "left", elide=True)
    else:
        c.draw_value_rect(QRectF(x, vy, w, value_h), usage_text, value_size,
                          "text", 700, mono, value_align, elide=True)
    by = vy + value_h + 3.0
    if show_value_bar:
        c.bar(QRectF(x, by, w, bar_h), usage_pct, accent, radius=bar_h / 2.0)
        by += bar_h + 7.0
    if specs and sub_specs:
        specs_list = cpu_specs(c) if kind == "cpu" else gpu_specs(c)
        cols = spec_cols
        gap = 6.0
        cw = (w - gap * (cols - 1)) / cols
        sy = max(by + 1.0, r.bottom() - pad * 0.8 - (model_size + 3 + label_size + 2))
        # If not enough vertical room, pin specs to the bottom of the card.
        need_h = (model_size + 3 + label_size + 2)
        if sy + need_h > r.bottom() - pad * 0.55:
            sy = r.bottom() - pad * 0.55 - need_h
        for i, (lab, val) in enumerate(specs_list[:cols]):
            sx = x + i * (cw + gap)
            c.text(QRectF(sx, sy, cw, label_size + 3), lab.upper(), max(6.6, label_size - 1.4),
                   "muted", 600, mono, ALIGN_LEFT, elide=True)
            c.draw_value_rect(QRectF(sx, sy + label_size + 1, cw, model_size + 5), val,
                              model_size, "text", 600, mono, "left", elide=True)


def sparkline(c: Canvas, r: QRectF, pct: float, color, seed: int = 1) -> None:
    """Deterministic activity line derived from the current utilisation."""
    rr = QRectF(r)
    p = max(0.0, min(100.0, float(pct or 0.0)))
    n = 28
    pts = []
    for i in range(n):
        t = i / (n - 1)
        wave = math.sin(t * math.pi * (2.2 + (seed % 3) * 0.6) + seed * 1.3) * 0.10
        wave += math.sin(t * math.pi * 6.5 + seed * 0.7) * 0.035
        # End at the actual current utilisation.
        blend = p / 100.0 * (0.55 + 0.45 * t) + (1 - t) * min(1.0, p / 100.0 + 0.18)
        v = max(0.02, min(1.0, blend + wave * (0.4 + p / 160.0)))
        px = rr.left() + t * rr.width()
        py = rr.bottom() - v * rr.height()
        pts.append(QPointF(px, py))
    # baseline
    c.hsep(rr.left(), rr.bottom(), rr.width(), "border", 0.55)
    # area fill
    path = QPainterPath()
    path.moveTo(pts[0])
    for pt in pts[1:]:
        path.lineTo(pt)
    path.lineTo(rr.right(), rr.bottom())
    path.lineTo(rr.left(), rr.bottom())
    path.closeSubpath()
    grad = QLinearGradient(0, rr.top(), 0, rr.bottom())
    grad.setColorAt(0.0, c.col(color, 0.24))
    grad.setColorAt(1.0, c.col(color, 0.0))
    c.p.fillPath(path, QBrush(grad))
    pen = QPen(c.col(color), 1.7)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    c.p.setPen(pen)
    c.p.setBrush(Qt.BrushStyle.NoBrush)
    pth = QPainterPath()
    pth.moveTo(pts[0])
    for pt in pts[1:]:
        pth.lineTo(pt)
    c.p.drawPath(pth)
    c.dot(pts[-1].x(), pts[-1].y(), 2.6, color)


def pill(c: Canvas, r: QRectF, content_fn, accent, radius: Optional[float] = None,
         border_alpha: float = 0.6, fill_alpha: float = 0.10, border_w: float = 1.2) -> None:
    rr = QRectF(r)
    rad = rr.height() / 2.0 if radius is None else radius
    c.round_rect(rr, rad, c.col(accent, fill_alpha), c.col(accent, border_alpha), border_w)
    c.p.save()
    clip = QPainterPath()
    clip.addRoundedRect(rr.adjusted(1, 1, -1, -1), max(0.0, rad - 1), max(0.0, rad - 1))
    c.p.setClipPath(clip, Qt.ClipOperation.IntersectClip)
    content_fn(rr)
    c.p.restore()


def ring_block(c: Canvas, cx: float, cy: float, radius: float, kind: str, *,
               stroke: float = 9.0, center_size: float = 22.0, show_model: bool = True,
               label_size: float = 9.4, model_size: float = 9.6) -> None:
    d = c.d
    accent = "cpu" if kind == "cpu" else "gpu"
    g = d.cpu if kind == "cpu" else d.gpu
    pct = g.usage_pct
    text = g.usage_text
    c.ring(cx, cy, radius, pct, accent, stroke=stroke, center_text=text,
           center_size=center_size, center_color="text", mono=False)
    if show_model:
        tag = kind.upper()
        model = d.cpu.model_short if kind == "cpu" else gpu_model(d)
        tw = c.text_w(tag, label_size, 750)
        mw = c.text_w(model, model_size, 560)
        total = tw + 6 + mw
        maxw = radius * 2 + 40
        if total > maxw:
            model = c.elide(model, max(20.0, maxw - tw - 6), model_size, 560)
            mw = c.text_w(model, model_size, 560)
            total = tw + 6 + mw
        sx = cx - total / 2.0
        by = cy + radius + stroke / 2.0 + model_size + 6
        c.text_bl(sx, by, tag, label_size, accent, 750)
        c.text_bl(sx + tw + 6, by, model, model_size, "muted", 560)


def ascii_row(c: Canvas, x: float, y: float, w: float, tag: str, text: str, pct: float,
              color, *, size: float = 10.2, bar_w: int = 12, right: str = "") -> None:
    """Monospace terminal-style line: TAG text [####----] pct  right."""
    mono = True
    c.text_bl(x, y, tag, size, color, 700, mono)
    tx = x + c.text_w(tag, size, 700, mono) + 10
    bar = ascii_bar(pct, bar_w) if pct is not None else "[" + "-" * bar_w + "]"
    pct_txt = f"{int(round(max(0.0, min(100.0, pct or 0))))}%" if pct is not None else "N/A"
    # Tag + model on left, then bar, then details
    left = f"{text}"
    c.text_bl(tx, y, c.elide(left, max(40.0, w * 0.34), size, 500, mono), size, "text", 500, mono)
    bx = tx + max(40.0, w * 0.34) + 10
    c.text_bl(bx, y, bar, size, color, 600, mono)
    px = bx + c.text_w(bar, size, 600, mono) + 8
    c.text_bl(px, y, pct_txt, size, "text", 700, mono)
    if right:
        c.text(QRectF(px, y - size - 3, max(10.0, x + w - px), size + 8), right, size - 0.6,
               "muted", 500, mono, ALIGN_RIGHT, elide=True)
