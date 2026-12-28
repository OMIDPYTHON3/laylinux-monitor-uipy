"""Native QPainter surface used inside the floating window."""

from __future__ import annotations

import time
from typing import Optional

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from .layout_manager import DesignEntry
from .model import DesignData, offline_data

_INLINE_MIN_W = 140
_MAX_H = 16777215


class WidgetSurface(QWidget):
    """Paints the active design and handles ticker scrolling / window gestures.

    The surface itself never talks to the backend; it only receives already
    mapped :class:`DesignData` from the controller on the GUI thread.  Its
    size hint and minimum size hint are measured from the rendered content so
    single-line layouts stay one compact row and panel layouts fit their
    content without oversized fixed placeholders.
    """

    dragStarted = Signal(QPoint)
    dragMoved = Signal(QPoint)
    dragFinished = Signal()
    resizeMoved = Signal(QPoint, Qt.Edges)
    hoverChanged = Signal(bool)
    contextMenuRequested = Signal(QPoint)
    doubleClicked = Signal()
    preferredSizeChanged = Signal(QSize, QSize)

    EDGE = 8

    def __init__(self, renderer, layout_manager, parent=None) -> None:
        super().__init__(parent)
        self.renderer = renderer
        self.lm = layout_manager
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(_INLINE_MIN_W)
        self.setMinimumHeight(24)

        self.entry: DesignEntry = layout_manager.layout(layout_manager.default_layout)
        self.layout_entry: DesignEntry = self.entry
        self.palette_id: str = layout_manager.default_theme
        self.data: DesignData = offline_data()
        self.custom_name: str = ""
        self.sample: bool = False
        self.scroll_x: float = 0.0
        self.content_w: float = 0.0
        self.max_scroll: float = 0.0
        self._natural = QSize(900, 44)

        self._hover = False
        self._press_pos: Optional[QPoint] = None
        self._press_global: Optional[QPoint] = None
        self._drag_mode: Optional[str] = None  # "move" | "scroll" | "resize"
        self._resize_edges: Qt.Edges = Qt.Edge(0)
        self._scroll_drag_start_x: float = 0.0
        self._scroll_pause_until: float = 0.0

        self._auto_timer = QTimer(self)
        self._auto_timer.setInterval(40)
        self._auto_timer.timeout.connect(self._tick_scroll)

    # ---- state ----------------------------------------------------------
    def set_design(self, entry: DesignEntry, palette_id: str,
                   layout_entry: Optional[DesignEntry] = None) -> None:
        self.entry = entry
        self.palette_id = palette_id
        if entry.kind == "theme":
            self.layout_entry = layout_entry or self.lm.layout(self.lm.default_layout)
        else:
            self.layout_entry = layout_entry if (layout_entry is not None and layout_entry.kind != "theme") else entry
        self.scroll_x = 0.0
        self._refresh_sizing()
        self.update()

    def set_data(self, data: DesignData, sample: Optional[bool] = None) -> None:
        changed = data != self.data
        sample_changed = sample is not None and bool(sample) != self.sample
        if not changed and not sample_changed:
            return
        self.data = data
        if sample is not None:
            self.sample = bool(sample)
        self._update_scroll_metrics()
        self.update()

    def set_custom_name(self, name: str) -> None:
        if name != self.custom_name:
            self.custom_name = name
            self._refresh_sizing()
            self.update()

    def set_render_style(self, font_size: int = 100, spacing: int = 100,
                         padding: int = 100) -> None:
        self.renderer.set_style(font_size, spacing, padding)
        self._refresh_sizing()
        self.update()

    @property
    def is_inline(self) -> bool:
        return bool(self.layout_entry.inline)

    def status_label(self) -> str:
        """Status text as rendered: preview data is always clearly DEMO."""
        return "DEMO" if self.sample else self.data.status

    # ---- content-based sizing -------------------------------------------
    def natural_size(self) -> QSize:
        try:
            w, h = self.renderer.natural_size(
                self.layout_entry, self.palette_id, self.data,
                name=self.custom_name, sample=self.sample,
                layout_entry=self.layout_entry,
            )
            return QSize(int(w), int(h))
        except Exception:
            return QSize(900, 44 if self.is_inline else 320)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        nat = self._natural
        if self.is_inline:
            return QSize(_INLINE_MIN_W, nat.height())
        return QSize(min(300, nat.width()), nat.height())

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self._natural)

    def _refresh_sizing(self) -> None:
        prev = QSize(self._natural)
        prev_min = self.minimumSizeHint()
        self._natural = self.natural_size()
        if self.is_inline:
            # Single-line layouts are exactly one compact row tall.
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.setMinimumWidth(_INLINE_MIN_W)
            self.setMinimumHeight(self._natural.height())
            self.setMaximumHeight(self._natural.height())
        else:
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            self.setMinimumWidth(min(300, self._natural.width()))
            self.setMinimumHeight(self._natural.height())
            self.setMaximumHeight(_MAX_H)
        self.updateGeometry()
        self._update_scroll_metrics()
        if self._natural != prev or self.minimumSizeHint() != prev_min:
            self.preferredSizeChanged.emit(QSize(self._natural), self.minimumSizeHint())

    # ---- horizontal ticker scrolling ------------------------------------
    def _update_scroll_metrics(self) -> None:
        if self.is_inline and self.width() > 10:
            try:
                cw = self.renderer.content_width(
                    self.layout_entry, self.data, width=float(self.width()), height=float(self.height()),
                    name=self.custom_name, sample=self.sample,
                    layout_entry=self.layout_entry, palette_id=self.palette_id,
                )
            except Exception:
                cw = float(self.width())
            self.content_w = cw
            self.max_scroll = max(0.0, cw - float(self.width()))
            if self.max_scroll > 1.0:
                if not self._auto_timer.isActive():
                    self._auto_timer.start()
            else:
                self.scroll_x = 0.0
                self.max_scroll = 0.0
                if self._auto_timer.isActive():
                    self._auto_timer.stop()
        else:
            self.content_w = float(self.width())
            self.max_scroll = 0.0
            self.scroll_x = 0.0
            if self._auto_timer.isActive():
                self._auto_timer.stop()

    def _tick_scroll(self) -> None:
        if self.max_scroll <= 0.0 or self._hover or self._drag_mode == "scroll":
            return
        if time.monotonic() < self._scroll_pause_until:
            return
        wrap = max(1.0, self.content_w)
        self.scroll_x = (self.scroll_x + 1.3) % wrap
        self.update()

    def scroll_by(self, delta: float) -> None:
        if self.max_scroll <= 0.0:
            return
        self.scroll_x = max(0.0, min(self.max_scroll, self.scroll_x + delta))
        self._scroll_pause_until = time.monotonic() + 3.0
        self.update()

    def reset_scroll(self) -> None:
        self.scroll_x = 0.0
        self.update()

    # ---- Qt events ------------------------------------------------------
    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._update_scroll_metrics()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 0))
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        target = QRectF(0, 0, self.width(), self.height())
        self.renderer.paint(
            painter, target, self.entry, self.palette_id, self.data,
            name=self.custom_name, sample=self.sample, thumb=False,
            scroll_x=self.scroll_x, layout_entry=self.layout_entry, radius=14.0,
        )
        # Thin scroll indicator for overflowing single-line tickers.
        if self.max_scroll > 0.0 and self._hover:
            track = QRectF(16, self.height() - 5.0, self.width() - 32, 2.5)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 28))
            painter.drawRoundedRect(track, 1.25, 1.25)
            denom = max(1.0, self.content_w)
            frac = min(1.0, self.width() / denom)
            tw = max(18.0, track.width() * frac)
            pos = 0.0 if self.max_scroll <= 0 else min(1.0, self.scroll_x / self.max_scroll)
            painter.setBrush(QColor(255, 255, 255, 110))
            painter.drawRoundedRect(QRectF(track.left() + (track.width() - tw) * pos, track.top(), tw, track.height()), 1.25, 1.25)
        painter.end()

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.hoverChanged.emit(True)
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.hoverChanged.emit(False)
        self._drag_mode = None
        self.update()
        super().leaveEvent(event)

    def _edges_at(self, pos: QPoint) -> Qt.Edges:
        e = Qt.Edge(0)
        if pos.x() <= self.EDGE:
            e |= Qt.Edge.LeftEdge
        elif pos.x() >= self.width() - self.EDGE:
            e |= Qt.Edge.RightEdge
        if pos.y() <= self.EDGE:
            e |= Qt.Edge.TopEdge
        elif pos.y() >= self.height() - self.EDGE:
            e |= Qt.Edge.BottomEdge
        return e

    @staticmethod
    def _cursor_for(edges: Qt.Edges):
        left = bool(edges & Qt.Edge.LeftEdge)
        right = bool(edges & Qt.Edge.RightEdge)
        top = bool(edges & Qt.Edge.TopEdge)
        bottom = bool(edges & Qt.Edge.BottomEdge)
        if (left and top) or (right and bottom):
            return Qt.CursorShape.SizeFDiagCursor
        if (right and top) or (left and bottom):
            return Qt.CursorShape.SizeBDiagCursor
        if left or right:
            return Qt.CursorShape.SizeHorCursor
        if top or bottom:
            return Qt.CursorShape.SizeVerCursor
        return Qt.CursorShape.ArrowCursor

    def mousePressEvent(self, event) -> None:  # noqa: N802
        # Right-button drag moves the window from anywhere on the surface,
        # including the tiny single-line tickers where resize/scroll zones
        # leave little room. A simple click never opens management UI.
        if event.button() == Qt.MouseButton.RightButton:
            gp = event.globalPosition().toPoint()
            pos = event.position().toPoint()
            self._press_pos = pos
            self._press_global = gp
            self._drag_mode = "move"
            self.dragStarted.emit(gp)
            event.accept()
            return
        if event.button() != Qt.MouseButton.LeftButton:
            event.ignore()
            return
        pos = event.position().toPoint()
        gp = event.globalPosition().toPoint()
        self._press_pos = pos
        self._press_global = gp
        edges = self._edges_at(pos)
        if edges:
            self._drag_mode = "resize"
            self._resize_edges = edges
        elif self.max_scroll > 0.0 and (event.modifiers() & Qt.KeyboardModifier.ShiftModifier or (self.max_scroll > 0.0 and pos.y() >= self.height() - 14)):
            self._drag_mode = "scroll"
            self._scroll_drag_start_x = self.scroll_x
        else:
            self._drag_mode = "move"
            self.dragStarted.emit(gp)
        event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        gp = event.globalPosition().toPoint()
        if self._drag_mode == "resize":
            self.resizeMoved.emit(gp, self._resize_edges)
        elif self._drag_mode == "scroll" and self._press_global is not None:
            dx = gp.x() - self._press_global.x()
            self.scroll_x = max(0.0, min(self.max_scroll, self._scroll_drag_start_x - dx))
            self._scroll_pause_until = time.monotonic() + 3.0
            self.update()
        elif self._drag_mode == "move":
            self.dragMoved.emit(gp)
        else:
            pos = event.position().toPoint()
            edges = self._edges_at(pos)
            if self.max_scroll > 0.0 and (pos.y() >= self.height() - 14 or (event.modifiers() & Qt.KeyboardModifier.ShiftModifier)):
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.setCursor(self._cursor_for(edges))
        event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        mode = self._drag_mode
        self._drag_mode = None
        self._press_global = None
        if mode == "move":
            self.dragFinished.emit()
        elif mode == "resize":
            self.resizeMoved.emit(event.globalPosition().toPoint(), self._resize_edges)
            self.dragFinished.emit()
        elif mode == "scroll":
            self.dragFinished.emit()
        event.accept()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and not self._edges_at(event.position().toPoint()):
            self.doubleClicked.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        if self.max_scroll > 0.0:
            dy = event.angleDelta().y()
            dx = event.angleDelta().x()
            delta = dx if abs(dx) > abs(dy) else dy
            self.scroll_by(-float(delta))
            event.accept()
            return
        event.ignore()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self._natural)
