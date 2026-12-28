"""Custom QPainter primitives shared by all 67 native layout renderers.

Everything here is pure Python + Qt painting: rounded surfaces, typography
with mixed-size value/unit runs, meters, rings, status pills and helpers.
"""

from __future__ import annotations

import math
import re
from typing import Iterable, List, Optional, Sequence, Tuple, Union

from PySide6.QtCore import QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import (
    QBrush, QColor, QFont, QFontMetricsF, QLinearGradient, QPainter,
    QPainterPath, QPen, QPolygonF, QRadialGradient,
)

from ..model import DesignData

ColorLike = Union[str, QColor]

_UNIT_RE = re.compile(r"^([↑↓]?[\d.,]+(?:/[\d.,]+)?)(\s?.+)$")
ALIGN_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
ALIGN_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
ALIGN_CENTER = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter


def qcolor(value: ColorLike, alpha: Optional[float] = None) -> QColor:
    if isinstance(value, QColor):
        c = QColor(value)
    elif isinstance(value, str):
        c = QColor(value)
        if not c.isValid():
            c = QColor("#888888")
    else:
        c = QColor("#888888")
    if alpha is not None:
        c.setAlpha(int(round(max(0.0, min(1.0, alpha)) * 255)))
    return c


def with_alpha(value: ColorLike, alpha: float) -> QColor:
    return qcolor(value, alpha)


def mix(a: ColorLike, b: ColorLike, t: float) -> QColor:
    ca, cb = qcolor(a), qcolor(b)
    t = max(0.0, min(1.0, t))
    return QColor(
        int(round(ca.red() * (1 - t) + cb.red() * t)),
        int(round(ca.green() * (1 - t) + cb.green() * t)),
        int(round(ca.blue() * (1 - t) + cb.blue() * t)),
        int(round(ca.alpha() * (1 - t) + cb.alpha() * t)),
    )


def lighten(value: ColorLike, amount: float) -> QColor:
    return mix(value, "#ffffff", amount)


def darken(value: ColorLike, amount: float) -> QColor:
    return mix(value, "#000000", amount)


def ascii_bar(pct: float, width: int = 10) -> str:
    try:
        p = max(0.0, min(100.0, float(pct)))
    except (TypeError, ValueError):
        p = 0.0
    n = int(round(p / 100.0 * width))
    return "[" + "#" * n + "-" * (width - n) + "]"


def split_value(text: str) -> Tuple[str, str]:
    s = "" if text is None else str(text)
    if s in ("", "N/A"):
        return s, ""
    m = _UNIT_RE.match(s)
    if not m:
        return s, ""
    return m.group(1), m.group(2)


class Canvas:
    """Drawing context for a single paint pass in a QRectF."""

    def __init__(self, painter: QPainter, rect: QRectF, palette: dict, theme_id: str,
                 theme_manager, data: DesignData, name: str = "", sample: bool = False,
                 thumb: bool = False, scroll_x: float = 0.0, radius: float = 16.0,
                 entry_id: str = "") -> None:
        self.p = painter
        self.rect = QRectF(rect)
        self.x = self.rect.x()
        self.y = self.rect.y()
        self.w = self.rect.width()
        self.h = self.rect.height()
        self.pal = palette
        self.theme_id = theme_id
        self.tm = theme_manager
        self.d = data
        self.name = name or ""
        self.sample = bool(sample)
        self.thumb = bool(thumb)
        self.scroll_x = float(scroll_x or 0.0)
        self.radius = float(radius)
        self.entry_id = entry_id
        self._fm_cache = {}

    # ---- colors & fonts -------------------------------------------------
    def col(self, value: ColorLike, alpha: Optional[float] = None) -> QColor:
        if isinstance(value, str) and value in self.pal:
            return qcolor(self.pal[value], alpha)
        return qcolor(value, alpha)

    def font(self, size: float, weight: int = 500, mono: bool = False) -> QFont:
        return self.tm.font(self.theme_id, size, weight, mono)

    def fm(self, size: float, weight: int = 500, mono: bool = False) -> QFontMetricsF:
        key = (round(size, 2), int(weight), bool(mono))
        cached = self._fm_cache.get(key)
        if cached is None:
            cached = QFontMetricsF(self.font(size, weight, mono))
            self._fm_cache[key] = cached
        return cached

    def text_w(self, text: str, size: float, weight: int = 500, mono: bool = False) -> float:
        return self.fm(size, weight, mono).horizontalAdvance(str(text))

    def elide(self, text: str, max_w: float, size: float, weight: int = 500,
              mono: bool = False) -> str:
        if max_w <= 1:
            return ""
        return self.fm(size, weight, mono).elidedText(str(text), Qt.TextElideMode.ElideRight, int(max_w))

    def _set_pen(self, color: QColor) -> None:
        self.p.setPen(QPen(color))

    # ---- background & shapes -------------------------------------------
    def background(self, radius: Optional[float] = None, color: str = "bg",
                   border: bool = True, gradient_to: Optional[str] = None,
                   glow: Optional[ColorLike] = None, inner_border_alpha: float = 1.0) -> None:
        r = self.radius if radius is None else radius
        rect = QRectF(self.x + 0.5, self.y + 0.5, self.w - 1, self.h - 1)
        path = QPainterPath()
        path.addRoundedRect(rect, r, r)
        if gradient_to:
            grad = QLinearGradient(self.x, self.y, self.x, self.y + self.h)
            grad.setColorAt(0.0, self.col(color))
            grad.setColorAt(1.0, self.col(gradient_to))
            self.p.fillPath(path, QBrush(grad))
        else:
            self.p.fillPath(path, QBrush(self.col(color)))
        if glow is not None:
            pen = QPen(with_alpha(glow, 0.55), 1.6)
            self.p.setPen(pen)
            self.p.setBrush(Qt.BrushStyle.NoBrush)
            inner = QRectF(self.x + 1.4, self.y + 1.4, self.w - 2.8, self.h - 2.8)
            self.p.drawRoundedRect(inner, max(0, r - 1), max(0, r - 1))
        if border:
            pen = QPen(self.col("border", inner_border_alpha * 0.95), 1.0)
            self.p.setPen(pen)
            self.p.setBrush(Qt.BrushStyle.NoBrush)
            self.p.drawRoundedRect(rect, r, r)

    def card(self, rect: QRectF, radius: float = 12.0, fill: str = "surface",
             border: bool = True, border_color: str = "border",
             alpha: Optional[float] = None, border_alpha: float = 0.9,
             gradient_to: Optional[str] = None, top_accent: Optional[ColorLike] = None,
             left_accent: Optional[ColorLike] = None, accent_w: float = 3.0) -> None:
        r = QRectF(rect)
        path = QPainterPath()
        path.addRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
        if gradient_to:
            grad = QLinearGradient(r.left(), r.top(), r.left(), r.bottom())
            grad.setColorAt(0.0, self.col(fill, alpha))
            grad.setColorAt(1.0, self.col(gradient_to, alpha))
            self.p.fillPath(path, QBrush(grad))
        elif alpha is not None:
            self.p.fillPath(path, QBrush(self.col(fill, alpha)))
        else:
            self.p.fillPath(path, QBrush(self.col(fill)))
        if border:
            self.p.setPen(QPen(self.col(border_color, border_alpha), 1.0))
            self.p.setBrush(Qt.BrushStyle.NoBrush)
            self.p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
        if top_accent is not None:
            self.p.save()
            clip = QPainterPath()
            clip.addRoundedRect(r, radius, radius)
            self.p.setClipPath(clip, Qt.ClipOperation.IntersectClip)
            self.p.fillRect(QRectF(r.left(), r.top(), r.width(), accent_w), self.col(top_accent))
            self.p.restore()
        if left_accent is not None:
            self.p.save()
            clip = QPainterPath()
            clip.addRoundedRect(r, radius, radius)
            self.p.setClipPath(clip, Qt.ClipOperation.IntersectClip)
            self.p.fillRect(QRectF(r.left(), r.top(), accent_w, r.height()), self.col(left_accent))
            self.p.restore()

    def round_rect(self, rect: QRectF, radius: float, fill: ColorLike,
                   border: Optional[ColorLike] = None, border_w: float = 1.0) -> None:
        self.p.setPen(QPen(self.col(border), border_w) if border is not None else Qt.PenStyle.NoPen)
        self.p.setBrush(QBrush(self.col(fill)))
        self.p.drawRoundedRect(QRectF(rect), radius, radius)

    def fill_rect(self, rect: QRectF, fill: ColorLike, border: Optional[ColorLike] = None,
             border_w: float = 1.0) -> None:
        self.p.setPen(QPen(self.col(border), border_w) if border is not None else Qt.PenStyle.NoPen)
        self.p.setBrush(QBrush(self.col(fill)))
        self.p.drawRect(QRectF(rect))

    def stroke_rect(self, rect: QRectF, color: ColorLike, radius: float = 0.0,
                    width: float = 1.0, alpha: Optional[float] = None) -> None:
        self.p.setPen(QPen(self.col(color, alpha), width))
        self.p.setBrush(Qt.BrushStyle.NoBrush)
        self.p.drawRoundedRect(QRectF(rect), radius, radius)

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, fill: ColorLike,
                border: Optional[ColorLike] = None, border_w: float = 1.0) -> None:
        self.p.setPen(QPen(self.col(border), border_w) if border is not None else Qt.PenStyle.NoPen)
        self.p.setBrush(QBrush(self.col(fill)))
        self.p.drawEllipse(QPointF(cx, cy), rx, ry)

    def line(self, x1: float, y1: float, x2: float, y2: float, color: ColorLike,
             width: float = 1.0, alpha: Optional[float] = None) -> None:
        pen = QPen(self.col(color, alpha), width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        self.p.setPen(pen)
        self.p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def vsep(self, x: float, y: float, h: float, color: ColorLike = "border", alpha: float = 0.7) -> None:
        self.line(x, y, x, y + h, color, 1.0, alpha)

    def hsep(self, x: float, y: float, w: float, color: ColorLike = "border", alpha: float = 0.7) -> None:
        self.line(x, y, x + w, y, color, 1.0, alpha)

    def dot(self, cx: float, cy: float, r: float, color: ColorLike, alpha: Optional[float] = None) -> None:
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(QBrush(self.col(color, alpha)))
        self.p.drawEllipse(QPointF(cx, cy), r, r)

    def polygon(self, points: Sequence[Tuple[float, float]], fill: ColorLike) -> None:
        poly = QPolygonF([QPointF(x, y) for x, y in points])
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(QBrush(self.col(fill)))
        self.p.drawPolygon(poly)

    def glow_ellipse(self, cx: float, cy: float, rx: float, ry: float, color: ColorLike,
                     strength: float = 0.25) -> None:
        grad = QRadialGradient(QPointF(cx, cy), max(rx, ry))
        grad.setColorAt(0.0, self.col(color, strength))
        grad.setColorAt(1.0, self.col(color, 0.0))
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(QBrush(grad))
        self.p.drawEllipse(QPointF(cx, cy), rx, ry)

    # ---- typography -----------------------------------------------------
    def text(self, rect: QRectF, content: str, size: float = 11.5, color: ColorLike = "text",
             weight: int = 500, mono: bool = False, align=ALIGN_LEFT,
             elide: bool = False, alpha: Optional[float] = None) -> None:
        f = self.font(size, weight, mono)
        self.p.setFont(f)
        self._set_pen(self.col(color, alpha))
        s = str(content if content is not None else "")
        r = QRectF(rect)
        if elide:
            s = self.elide(s, r.width(), size, weight, mono)
        self.p.drawText(r, int(align), s)

    def text_bl(self, x: float, baseline: float, content: str, size: float = 11.5,
                color: ColorLike = "text", weight: int = 500, mono: bool = False,
                alpha: Optional[float] = None) -> float:
        f = self.font(size, weight, mono)
        self.p.setFont(f)
        self._set_pen(self.col(color, alpha))
        s = str(content if content is not None else "")
        self.p.drawText(QPointF(x, baseline), s)
        return self.fm(size, weight, mono).horizontalAdvance(s)

    def draw_text_c(self, x: float, y: float, w: float, h: float, content: str,
                    size: float = 11.5, color: ColorLike = "text", weight: int = 500,
                    mono: bool = False, elide: bool = False) -> None:
        self.text(QRectF(x, y, w, h), content, size, color, weight, mono, ALIGN_LEFT, elide)

    def draw_text_r(self, x: float, y: float, w: float, h: float, content: str,
                    size: float = 11.5, color: ColorLike = "text", weight: int = 500,
                    mono: bool = False, elide: bool = False) -> None:
        self.text(QRectF(x, y, w, h), content, size, color, weight, mono, ALIGN_RIGHT, elide)

    def draw_text_center(self, x: float, y: float, w: float, h: float, content: str,
                         size: float = 11.5, color: ColorLike = "text", weight: int = 500,
                         mono: bool = False, elide: bool = False) -> None:
        self.text(QRectF(x, y, w, h), content, size, color, weight, mono, ALIGN_CENTER, elide)

    # ---- value runs (number + smaller unit) -----------------------------
    def value_width(self, content: str, size: float, weight: int = 650,
                    mono: bool = False, unit_scale: float = 0.68) -> float:
        val, unit = split_value(content)
        total = self.text_w(val, size, weight, mono)
        if unit:
            total += self.text_w(unit, size * unit_scale, max(450, weight - 150), mono)
        return total

    def draw_value(self, x: float, baseline: float, content: str, size: float = 12.0,
                   color: ColorLike = "text", weight: int = 650, mono: bool = False,
                   unit_scale: float = 0.68, align: str = "left",
                   unit_alpha: float = 0.68) -> float:
        """Draw ``50%`` / ``3.8 GHz`` with a smaller unit on one baseline."""
        val, unit = split_value(str(content))
        base = self.col(color)
        val_font = self.font(size, weight, mono)
        fm_val = self.fm(size, weight, mono)
        unit_size = size * unit_scale
        unit_weight = max(450, weight - 150)
        fm_unit = self.fm(unit_size, unit_weight, mono)
        val_w = fm_val.horizontalAdvance(val)
        unit_w = fm_unit.horizontalAdvance(unit) if unit else 0.0
        total = val_w + unit_w
        start = x
        if align == "right":
            start = x - total
        elif align == "center":
            start = x - total / 2.0
        self.p.setFont(val_font)
        self._set_pen(base)
        self.p.drawText(QPointF(start, baseline), val)
        if unit:
            self.p.setFont(self.font(unit_size, unit_weight, mono))
            self._set_pen(with_alpha(base, base.alphaF() * unit_alpha))
            self.p.drawText(QPointF(start + val_w, baseline), unit)
        return total

    def draw_value_rect(self, rect: QRectF, content: str, size: float = 12.0,
                        color: ColorLike = "text", weight: int = 650, mono: bool = False,
                        align: str = "left", unit_scale: float = 0.68,
                        elide: bool = False) -> float:
        r = QRectF(rect)
        total = self.value_width(str(content), size, weight, mono, unit_scale)
        if elide and total > r.width() and r.width() > 2:
            # Fall back to elided single-font text when severely constrained.
            s = self.elide(str(content), r.width(), size, weight, mono)
            self.text(r, s, size, color, weight, mono,
                      {"left": ALIGN_LEFT, "right": ALIGN_RIGHT, "center": ALIGN_CENTER}[align])
            return r.width()
        fmv = self.fm(size, weight, mono)
        unit_size = size * unit_scale
        fmu = self.fm(unit_size, max(450, weight - 150), mono)
        asc = max(fmv.ascent(), fmu.ascent())
        desc = max(fmv.descent(), fmu.descent())
        baseline = r.center().y() + (asc - desc) / 2.0
        if align == "right":
            x = r.right()
        elif align == "center":
            x = r.center().x()
        else:
            x = r.left()
        return self.draw_value(x, baseline, str(content), size, color, weight, mono,
                               unit_scale, align)

    # ---- specs / labels -------------------------------------------------
    def spec(self, x: float, y: float, w: float, label: str, value: str,
             label_size: float = 8.6, value_size: float = 12.0, value_color: ColorLike = "text",
             label_color: ColorLike = "muted", align: str = "left",
             mono: bool = False) -> float:
        """Two-line label/value block. Returns its height."""
        align_flag = {"left": ALIGN_LEFT, "right": ALIGN_RIGHT, "center": ALIGN_CENTER}[align]
        self.text(QRectF(x, y, w, label_size + 4), str(label).upper(), label_size,
                  label_color, 600, mono, align_flag, elide=True)
        vy = y + label_size + 3
        self.draw_value_rect(QRectF(x, vy, w, value_size + 6), str(value), value_size,
                             value_color, 620, mono, align, elide=True)
        return label_size + 3 + value_size + 6

    def spec_row(self, x: float, y: float, w: float, items: Sequence[Tuple[str, str]],
                 label_size: float = 8.4, value_size: float = 11.5,
                 align: str = "left") -> None:
        if not items:
            return
        cw = w / len(items)
        for i, (label, val) in enumerate(items):
            self.spec(x + i * cw, y, cw - 4, label, val, label_size, value_size, align=align)

    def kpi(self, x: float, y: float, w: float, h: float, label: str, value: str,
            sub: str = "", accent: ColorLike = "accent", align: str = "left",
            value_size: float = 18.0, label_size: float = 8.6, bar_pct: Optional[float] = None,
            mono: bool = False) -> None:
        align_flag = {"left": ALIGN_LEFT, "right": ALIGN_RIGHT, "center": ALIGN_CENTER}[align]
        self.text(QRectF(x, y, w, label_size + 4), label.upper(), label_size, accent, 650,
                  mono, align_flag, elide=True)
        vy = y + label_size + 2
        self.draw_value_rect(QRectF(x, vy, w, value_size + 7), value, value_size, "text",
                             680, mono, align, elide=True)
        if sub:
            sy = vy + value_size + 8
            self.text(QRectF(x, sy, w, 14), sub, 8.8, "muted", 500, mono, align_flag, elide=True)
            sy += 14
        else:
            sy = vy + value_size + 8
        if bar_pct is not None and sy + 5 <= y + h:
            self.bar(QRectF(x, y + h - 5, w, 4), bar_pct, accent, radius=2)

    # ---- meters & graphs ------------------------------------------------
    def bar(self, rect: QRectF, pct: float, color: ColorLike, track: Optional[ColorLike] = None,
            radius: Optional[float] = None) -> None:
        r = QRectF(rect)
        if r.width() <= 0 or r.height() <= 0:
            return
        rad = r.height() / 2.0 if radius is None else radius
        try:
            p = max(0.0, min(100.0, float(pct)))
        except (TypeError, ValueError):
            p = 0.0
        track_col = self.col(track, 0.22) if track is None or isinstance(track, str) else track
        if track is None:
            track_col = self.col("border", 0.45)
        self.round_rect(r, rad, track_col)
        fw = r.width() * p / 100.0
        if fw > 0.5:
            fw = max(fw, min(r.height(), r.width()))
            self.round_rect(QRectF(r.left(), r.top(), fw, r.height()), rad, self.col(color))

    def ring(self, cx: float, cy: float, radius: float, pct: float, color: ColorLike,
             stroke: float = 8.0, track: bool = True, start_deg: float = 90.0,
             center_text: Optional[str] = None, center_size: float = 18.0,
             center_color: ColorLike = "text", mono: bool = False,
             cap_round: bool = True) -> None:
        rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)
        if track:
            pen = QPen(self.col("border", 0.45), stroke)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap if cap_round else Qt.PenCapStyle.FlatCap)
            self.p.setPen(pen)
            self.p.setBrush(Qt.BrushStyle.NoBrush)
            self.p.drawArc(rect, int(start_deg * 16), int(-360 * 16))
        try:
            p = max(0.0, min(100.0, float(pct)))
        except (TypeError, ValueError):
            p = 0.0
        if p > 0.05:
            pen = QPen(self.col(color), stroke)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap if cap_round else Qt.PenCapStyle.FlatCap)
            self.p.setPen(pen)
            self.p.setBrush(Qt.BrushStyle.NoBrush)
            self.p.drawArc(rect, int(start_deg * 16), int(-360.0 * p / 100.0 * 16))
        if center_text:
            self.draw_value_rect(
                QRectF(cx - radius + stroke, cy - radius * 0.55, radius * 2 - stroke * 2, radius * 1.1),
                center_text, center_size, center_color, 700, mono, "center", elide=True,
            )

    def level_line(self, rect: QRectF, pct: float, color: ColorLike, baseline: bool = True) -> None:
        r = QRectF(rect)
        if baseline:
            self.hsep(r.left(), r.bottom() - 1, r.width(), "border", 0.6)
        try:
            p = max(0.0, min(100.0, float(pct)))
        except (TypeError, ValueError):
            p = 0.0
        y = r.top() + 3 + (1.0 - p / 100.0) * max(1.0, r.height() - 8)
        self.line(r.left(), y, r.right() - 4, y, color, 2.2)
        self.dot(r.right() - 3.5, y, 3.0, color)

    # ---- status & headers ----------------------------------------------
    def status_color(self) -> QColor:
        return self.col("good") if self.d.online else self.col("#ff7a6b")

    def status(self, x: float, cy: float, size: float = 9.6, pill: bool = True,
               show_sample: bool = True, dot_only: bool = False,
               label_override: Optional[str] = None) -> float:
        """Draw ONLINE/OFFLINE status. Returns total width consumed."""
        label = label_override or self.d.status
        col = self.status_color()
        fsize = size
        weight = 750
        tw = self.text_w(label, fsize, weight)
        dot_r = max(2.4, fsize * 0.30)
        if dot_only:
            if pill:
                self.dot(x + dot_r + 2, cy, dot_r, col)
                return dot_r * 2 + 4
            self.dot(x + dot_r, cy, dot_r, col)
            return dot_r * 2
        if pill:
            pad_x = max(7.0, fsize * 0.72)
            h = fsize + 11.0
            w = pad_x * 2 + dot_r * 2 + 6 + tw
            r = QRectF(x, cy - h / 2.0, w, h)
            self.round_rect(r, h / 2.0, with_alpha(col, 0.13), with_alpha(col, 0.34), 1.0)
            self.dot(x + pad_x + dot_r, cy, dot_r, col)
            self.text_bl(x + pad_x + dot_r * 2 + 6, cy + fsize * 0.35, label, fsize,
                         col, weight)
            x += w
        else:
            self.dot(x + dot_r, cy, dot_r, col)
            w = dot_r * 2 + 5 + tw
            self.text_bl(x + dot_r * 2 + 5, cy + fsize * 0.35, label, fsize, col, weight)
            x += w
        if show_sample and self.sample:
            x += 6
            tag = "SAMPLE"
            tsz = max(7.2, fsize * 0.72)
            tw2 = self.text_w(tag, tsz, 700)
            pad = 5.0
            h2 = tsz + 7.0
            r2 = QRectF(x, cy - h2 / 2.0, tw2 + pad * 2, h2)
            self.round_rect(r2, h2 / 2.0, self.col("surface2", 0.85),
                            self.col("border", 0.9), 1.0)
            self.text(QRectF(x, cy - h2 / 2.0, tw2 + pad * 2, h2), tag, tsz,
                      "muted", 700, align=ALIGN_CENTER)
            x += r2.width()
        return x

    def status_width(self, size: float = 9.6, pill: bool = True, show_sample: bool = True) -> float:
        label = self.d.status
        tw = self.text_w(label, size, 750)
        dot_r = max(2.4, size * 0.30)
        if pill:
            w = max(7.0, size * 0.72) * 2 + dot_r * 2 + 6 + tw
        else:
            w = dot_r * 2 + 5 + tw
        if show_sample and self.sample:
            tag = "SAMPLE"
            tsz = max(7.2, size * 0.72)
            w += 6 + self.text_w(tag, tsz, 700) + 10.0
        return w

    def name_tag(self, x: float, cy: float, size: float = 9.4, max_w: Optional[float] = None) -> float:
        if not self.name:
            return 0.0
        nm = self.name if max_w is None else self.elide(self.name, max_w, size, 600)
        w = self.text_w(nm, size, 600)
        self.text_bl(x, cy + size * 0.35, nm, size, "muted", 600)
        return w

    def header(self, cy: Optional[float] = None, pad: float = 16.0, right_text: Optional[str] = None,
               show_time: bool = True, status_size: float = 9.6, pill: bool = True,
               name_max_w: float = 180.0) -> float:
        """Standard widget header: status + optional custom name, right-aligned time."""
        cy = self.y + (pad + 11 if cy is None else cy)
        x = self.x + pad
        end_x = self.status(self.x + pad, cy, status_size, pill)
        if self.name:
            nx = end_x + (10 if pill else 8)
            nm = self.elide(self.name, min(name_max_w, self.w * 0.3), 9.8, 600)
            nw = self.text_w(nm, 9.8, 600)
            self.text_bl(nx, cy + 3.4, nm, 9.8, "muted", 600)
            end_x = nx + nw
        right = right_text if right_text is not None else (self.d.updated_label if show_time else "")
        if right:
            self.text(QRectF(self.x + self.w - pad - 110, cy - 9, 110, 18), right, 9.2,
                      "muted", 600, align=ALIGN_RIGHT, alpha=0.85)
        return cy - self.y + 14

    def corner_brackets(self, color: ColorLike = "accent", length: float = 12.0,
                        inset: float = 8.0, width: float = 1.5) -> None:
        x0, y0 = self.x + inset, self.y + inset
        x1, y1 = self.x + self.w - inset, self.y + self.h - inset
        c = self.col(color, 0.8)
        for (cx, cy, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            self.line(cx, cy, cx + dx * length, cy, c, width)
            self.line(cx, cy, cx, cy + dy * length, c, width)
