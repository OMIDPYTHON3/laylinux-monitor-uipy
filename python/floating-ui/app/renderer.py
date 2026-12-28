"""QPainter renderer dispatch for every theme and all 67 structural layouts."""

from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

from PySide6.QtCore import QRectF, QSizeF, Qt
from PySide6.QtGui import QImage, QPainter

from .components import layouts_lab, layouts_original, lines
from .components.primitives import Canvas
from .layout_manager import DesignEntry, LayoutManager
from .model import DesignData
from .theme_manager import ThemeManager

# Explicit registry: every structural layout id → native paint function.
LAYOUT_FUNCTIONS: Dict[str, Callable] = {
    # Original Layouts (inline entries handled by lines.draw_line)
    "big-readout": layouts_original.big_readout,
    "horizontal": layouts_original.horizontal,
    "vertical-stack": layouts_original.vertical_stack,
    "card-split": layouts_original.card_split,
    "terminal": layouts_original.terminal,
    "side-rail": layouts_original.side_rail,
    "meter-focus": layouts_original.meter_focus,
    "flat-minimal": layouts_original.flat_minimal,
    # Layout Lab
    "hero-split": layouts_lab.hero_split,
    "vertical-compact": layouts_lab.vertical_compact,
    "soft-cards": layouts_lab.soft_cards,
    "dual-gauges": layouts_lab.dual_gauges,
    "accent-rails": layouts_lab.accent_rails,
    "big-number": layouts_lab.big_number,
    "iconless-tiles": layouts_lab.iconless_tiles,
    "right-readout": layouts_lab.right_readout,
    "split-columns": layouts_lab.split_columns,
    "load-bars": layouts_lab.load_bars,
    "stacked-rows": layouts_lab.stacked_rows,
    "glass-panels": layouts_lab.glass_panels,
    "activity-lines": layouts_lab.activity_lines,
    "oversized": layouts_lab.oversized,
    "terminal-view": layouts_lab.terminal_view,
    "four-stats": layouts_lab.four_stats,
    "top-accent": layouts_lab.top_accent,
    "side-metrics": layouts_lab.side_metrics,
    "split-number": layouts_lab.split_number,
    "mini-blocks": layouts_lab.mini_blocks,
    "horizontal-rows": layouts_lab.horizontal_rows,
    "ring-focus": layouts_lab.ring_focus,
    "memory-first": layouts_lab.memory_first,
    "double-cards": layouts_lab.double_cards,
    "centered": layouts_lab.centered,
    "grid-data": layouts_lab.grid_data,
    "offset": layouts_lab.offset,
    "outline-pills": layouts_lab.outline_pills,
    "bold-contrast": layouts_lab.bold_contrast,
    "corner-detail": layouts_lab.corner_detail,
    "reverse-stack": layouts_lab.reverse_stack,
    "flat-lines": layouts_lab.flat_lines,
    "micro-panel": layouts_lab.micro_panel,
    "sharp-blocks": layouts_lab.sharp_blocks,
}


class DesignRenderer:
    """Stateless paint dispatcher shared by the floating widget and gallery."""

    def __init__(self, theme_manager: ThemeManager, layout_manager: LayoutManager) -> None:
        self.tm = theme_manager
        self.lm = layout_manager
        self.layouts = dict(LAYOUT_FUNCTIONS)

    # ---- validation -----------------------------------------------------
    def validate(self) -> Tuple[int, int]:
        missing = []
        for e in self.lm.layout_entries:
            if e.inline:
                continue
            if e.render not in self.layouts:
                missing.append(e.id)
        if missing:
            raise RuntimeError(f"missing layout paint functions: {missing}")
        return len(self.layouts), sum(1 for e in self.lm.layout_entries if e.inline)

    # ---- helpers --------------------------------------------------------
    @staticmethod
    def _line_args(entry: DesignEntry) -> Tuple[Optional[str], str]:
        if entry.kind == "ticker":
            return entry.variant or "classic", "ticker"
        # Original Layouts and Layout Lab inline styles are keyed by their id.
        return entry.id, "inline"

    def resolve(self, entry: DesignEntry, layout_entry: Optional[DesignEntry] = None
                ) -> Tuple[DesignEntry, str]:
        """Return (structural layout entry, palette id) for the selected entry."""
        if entry.kind == "theme":
            base = layout_entry or self.lm.layout(self.lm.default_layout)
            if base.kind == "theme":
                base = self.lm.layout(self.lm.default_layout)
            return base, entry.id
        return (layout_entry if (layout_entry is not None and layout_entry.kind != "theme") else entry), entry.id

    def paint(self, painter: QPainter, target: QRectF, entry: DesignEntry, palette_id: str,
              data: DesignData, *, name: str = "", sample: bool = False, thumb: bool = False,
              scroll_x: float = 0.0, layout_entry: Optional[DesignEntry] = None,
              logical_size: Optional[Tuple[float, float]] = None, radius: float = 14.0) -> None:
        """Paint a design entry into ``target``.

        For gallery cards pass ``logical_size`` (the design's natural size) so
        native coordinates are scaled to the thumbnail. For the live floating
        widget omit it and the design paints at real widget size.
        """
        if entry.kind == "theme":
            palette_id = entry.id
            layout = layout_entry or self.lm.layout(self.lm.default_layout)
            if layout.kind == "theme":
                layout = self.lm.layout(self.lm.default_layout)
        else:
            layout = layout_entry or entry

        palette = self.tm.palette(palette_id)
        t = QRectF(target)
        painter.save()
        painter.setRenderHints(QPainter.RenderHint.Antialiasing |
                               QPainter.RenderHint.TextAntialiasing |
                               QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setClipRect(t)

        lw, lh = (logical_size if logical_size else (t.width(), t.height()))
        lw = max(1.0, float(lw))
        lh = max(1.0, float(lh))
        scale = min(t.width() / lw, t.height() / lh)
        ox = t.x() + (t.width() - lw * scale) / 2.0
        oy = t.y() + (t.height() - lh * scale) / 2.0
        painter.translate(ox, oy)
        painter.scale(scale, scale)

        canvas = Canvas(painter, QRectF(0, 0, lw, lh), palette, palette_id, self.tm, data,
                        name=name, sample=sample, thumb=thumb, scroll_x=scroll_x,
                        radius=radius, entry_id=layout.id)
        try:
            if layout.inline:
                variant, family = self._line_args(layout)
                lines.draw_line(canvas, variant, family)
            else:
                fn = self.layouts.get(layout.render)
                if fn is None:
                    # Should be impossible after validate(); fail soft in release.
                    canvas.background()
                    canvas.text(QRectF(16, 16, lw - 32, lh - 32), f"Missing renderer: {layout.id}",
                                12, "text")
                else:
                    fn(canvas)
        finally:
            painter.restore()

    def content_width(self, entry: DesignEntry, data: DesignData, *, width: float = 920.0,
                      height: float = 72.0, name: str = "", sample: bool = False) -> float:
        """Total natural width of an inline design at the given viewport size."""
        layout = entry
        palette_id = entry.id
        if entry.kind == "theme":
            layout = self.lm.layout(self.lm.default_layout)
            palette_id = entry.id
        if not layout.inline:
            return float(width)
        img = QImage(1, 1, QImage.Format.Format_ARGB32)
        p = QPainter(img)
        try:
            canvas = Canvas(p, QRectF(0, 0, width, height), self.tm.palette(palette_id), palette_id,
                            self.tm, data, name=name, sample=sample, thumb=False, scroll_x=0.0,
                            radius=14.0, entry_id=layout.id)
            variant, family = self._line_args(layout)
            return float(lines.line_content_width(canvas, variant, family))
        finally:
            p.end()

    @staticmethod
    def paint_icon(painter: QPainter, size: int) -> None:
        """Native-generated app icon (no external assets required)."""
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPen
        s = float(size)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing |
                               QPainter.RenderHint.TextAntialiasing, True)
        grad = QLinearGradient(0, 0, s, s)
        grad.setColorAt(0.0, QColor("#111722"))
        grad.setColorAt(1.0, QColor("#07090d"))
        painter.setPen(QPen(QColor("#2a3445"), max(1.0, s * 0.025)))
        painter.setBrush(QBrush(grad))
        r = s * 0.22
        painter.drawRoundedRect(QRectF(s * 0.05, s * 0.05, s * 0.9, s * 0.9), r, r)
        # Three meter bars (CPU, GPU, RAM).
        colors = ["#8fb4ff", "#b79cff", "#58d6c5"]
        fracs = [0.55, 0.82, 0.68]
        bx = s * 0.20
        bw = s * 0.60
        by = s * 0.30
        bh = s * 0.085
        for i, (col, fr) in enumerate(zip(colors, fracs)):
            yy = by + i * s * 0.155
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#232b39"))
            painter.drawRoundedRect(QRectF(bx, yy, bw, bh), bh / 2, bh / 2)
            painter.setBrush(QColor(col))
            painter.drawRoundedRect(QRectF(bx, yy, bw * fr, bh), bh / 2, bh / 2)
        # Status dot
        painter.setBrush(QColor("#4ade9a"))
        painter.drawEllipse(QPointF(s * 0.30, s * 0.78), s * 0.045, s * 0.045)
        # Tiny pulse line
        pen = QPen(QColor("#dfe4ee"), max(1.6, s * 0.055))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        pts = [(0.42, 0.78), (0.52, 0.78), (0.57, 0.69), (0.63, 0.85), (0.69, 0.74), (0.78, 0.74)]
        from PySide6.QtGui import QPainterPath
        path = QPainterPath()
        path.moveTo(s * pts[0][0], s * pts[0][1])
        for px, py in pts[1:]:
            path.lineTo(s * px, s * py)
        painter.drawPath(path)
