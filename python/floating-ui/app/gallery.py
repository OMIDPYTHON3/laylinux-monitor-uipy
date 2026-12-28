"""Native PySide6 design gallery: search, filters, previews, names, favorites."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtCore import QPointF
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel, QLayout, QLayoutItem, QLineEdit,
    QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSplitter, QVBoxLayout, QWidget,
)

from .layout_manager import FAMILY_LABELS, DesignEntry, LayoutManager
from .model import DesignData, demo_data, offline_data

CARD_W = 236
CARD_H = 176
THUMB_W = 220
THUMB_H = 106


# ---------------------------------------------------------------------------
# Flow layout for responsive card grid
# ---------------------------------------------------------------------------
class FlowLayout(QLayout):
    def __init__(self, parent=None, h_spacing: int = 8, v_spacing: int = 8) -> None:
        super().__init__(parent)
        self._items: List[QLayoutItem] = []
        self._h = h_spacing
        self._v = v_spacing
        self.setContentsMargins(2, 2, 2, 2)

    def addItem(self, item: QLayoutItem) -> None:  # noqa: N802
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> Optional[QLayoutItem]:  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int) -> Optional[QLayoutItem]:  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            w = item.widget()
            if w is not None and w.isHidden():
                continue
            size = size.expandedTo(item.sizeHint())
        m = self.contentsMargins()
        size += QSize(m.left() + m.right(), m.top() + m.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        m = self.contentsMargins()
        eff = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y = eff.x(), eff.y()
        line_h = 0
        for item in self._items:
            w = item.widget()
            if w is not None and w.isHidden():
                continue
            sz = item.sizeHint()
            next_x = x + sz.width() + self._h
            if next_x - self._h > eff.right() + 1 and line_h > 0:
                x = eff.x()
                y += line_h + self._v
                line_h = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), sz))
            x += sz.width() + self._h
            line_h = max(line_h, sz.height())
        return y + line_h - rect.y() + m.bottom()


# ---------------------------------------------------------------------------
# Card
# ---------------------------------------------------------------------------
class DesignCard(QWidget):
    clicked = Signal(str)
    doubleClicked = Signal(str)
    favoriteToggled = Signal(str)

    def __init__(self, entry: DesignEntry, parent=None) -> None:
        super().__init__(parent)
        self.entry = entry
        self.setFixedSize(CARD_W, CARD_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._display_name = entry.name
        self._original_name = entry.name
        self._renamed = False
        self._favorite = False
        self._selected = False   # currently previewed
        self._active = False     # currently applied
        self._hover = False
        self._pixmap: Optional[QPixmap] = None

    # ---- state ----------------------------------------------------------
    def set_card_state(self, display_name: str, original_name: str, renamed: bool,
                       favorite: bool, selected: bool, active: bool) -> None:
        self._display_name = display_name
        self._original_name = original_name
        self._renamed = renamed
        self._favorite = favorite
        self._selected = selected
        self._active = active
        self.update()

    def set_pixmap(self, pixmap: Optional[QPixmap]) -> None:
        self._pixmap = pixmap
        self.update()

    def _star_rect(self) -> QRectF:
        return QRectF(CARD_W - 34, 8, 24, 24)

    def _hit_star(self, pos) -> bool:
        return self._star_rect().contains(float(pos.x()), float(pos.y()))

    # ---- events ---------------------------------------------------------
    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            if self._hit_star(event.position()):
                self.favoriteToggled.emit(self.entry.id)
                event.accept()
                return
            self.clicked.emit(self.entry.id)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and not self._hit_star(event.position()):
            self.doubleClicked.emit(self.entry.id)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    # ---- painting -------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing |
                         QPainter.RenderHint.SmoothPixmapTransform, True)
        r = QRectF(0.5, 0.5, CARD_W - 1, CARD_H - 1)
        path = QPainterPath()
        path.addRoundedRect(r, 12, 12)
        bg = QColor("#171b24") if (self._hover or self._selected) else QColor("#11141b")
        p.fillPath(path, QBrush(bg))
        if self._active:
            pen = QPen(QColor("#7fb0ff"), 2.0)
        elif self._selected:
            pen = QPen(QColor(160, 190, 240, 150), 1.4)
        elif self._hover or self.hasFocus():
            pen = QPen(QColor("#465269"), 1.3)
        else:
            pen = QPen(QColor("#242a36"), 1.0)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(r, 12, 12)

        # Thumbnail well
        tr = QRectF(8, 8, THUMB_W, THUMB_H)
        tpath = QPainterPath()
        tpath.addRoundedRect(tr, 8, 8)
        p.fillPath(tpath, QBrush(QColor("#090b0f")))
        p.save()
        p.setClipPath(tpath, Qt.ClipOperation.IntersectClip)
        if self._pixmap is not None and not self._pixmap.isNull():
            p.drawPixmap(tr.toRect(), self._pixmap)
        else:
            p.setPen(QColor("#4a5263"))
            p.drawText(tr, int(Qt.AlignmentFlag.AlignCenter), "No preview")
        p.restore()
        p.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(tr, 8, 8)

        # Text
        x = 10.0
        name_rect = QRectF(x, 119, CARD_W - 20, 20)
        f_name = self.font()
        f_name.setPixelSize(12)
        f_name.setWeight(QFont.Weight.DemiBold)
        p.setFont(f_name)
        p.setPen(QColor("#eef2f8") if (self._hover or self._selected) else QColor("#dfe5ee"))
        fm = QFontMetricsF(f_name)
        p.drawText(name_rect, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                   fm.elidedText(self._display_name, Qt.TextElideMode.ElideRight, int(name_rect.width())))
        meta = self.entry.family_label
        if self._renamed:
            meta += f" · {self._original_name}"
        meta_rect = QRectF(x, 140, CARD_W - 20, 16)
        f_meta = self.font()
        f_meta.setPixelSize(9)
        p.setFont(f_meta)
        p.setPen(QColor("#7f899c"))
        fmm = QFontMetricsF(f_meta)
        p.drawText(meta_rect, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                   fmm.elidedText(meta, Qt.TextElideMode.ElideRight, int(meta_rect.width())))
        # Kind chip
        chip = {"theme": "THEME", "ticker": "TICKER", "layout": "LAYOUT"}.get(self.entry.kind, "LAYOUT")
        chip_rect = QRectF(x, 157, 48, 13)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 16))
        p.drawRoundedRect(chip_rect, 6.5, 6.5)
        f_chip = self.font()
        f_chip.setPixelSize(7)
        f_chip.setWeight(QFont.Weight.Bold)
        p.setFont(f_chip)
        p.setPen(QColor("#9aa6ba"))
        p.drawText(chip_rect, int(Qt.AlignmentFlag.AlignCenter), chip)
        if self._renamed:
            dot_rect = QRectF(x + 54, 158, 34, 11)
            p.setPen(QColor("#f3c969"))
            p.setFont(f_chip)
            p.drawText(dot_rect, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), "RENAMED")
        if self.entry.palette_id:
            pr = QRectF(CARD_W - 74, 157, 64, 13)
            p.setPen(QColor("#8fa6cf"))
            f_pal = self.font()
            f_pal.setPixelSize(7)
            f_pal.setWeight(QFont.Weight.DemiBold)
            p.setFont(f_pal)
            p.drawText(pr, int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter), "OWN PALETTE")

        # Active check badge (selected indicator)
        if self._active:
            badge = QRectF(8, 8, 22, 22)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#7fb0ff"))
            p.drawEllipse(badge)
            pen = QPen(QColor("#0a0e16"), 2.2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.drawLine(int(badge.left() + 6), int(badge.center().y()), int(badge.left() + 9.5), int(badge.center().y() + 3.5))
            p.drawLine(int(badge.left() + 9.5), int(badge.center().y() + 3.5), int(badge.right() - 6), int(badge.center().y() - 4))
        elif self._selected:
            badge = QRectF(10, 10, 18, 18)
            p.setPen(QPen(QColor(185, 205, 240, 210), 1.3))
            p.setBrush(QColor(16, 20, 28, 190))
            p.drawEllipse(badge)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(185, 205, 240, 230))
            p.drawEllipse(badge.center(), 3.0, 3.0)

        # Favorite star
        sr = self._star_rect()
        p.setPen(QPen(QColor(255, 255, 255, 50), 1.0))
        p.setBrush(QColor(14, 17, 24, 205))
        p.drawEllipse(sr)
        star = self._star_polygon(sr.center(), 6.4, 2.7)
        p.setPen(QPen(QColor("#ffd166") if self._favorite else QColor("#aab4c6"), 1.1))
        p.setBrush(QColor("#ffd166") if self._favorite else Qt.BrushStyle.NoBrush)
        p.drawPolygon(star)
        p.end()

    @staticmethod
    def _star_polygon(center, outer: float, inner: float) -> QPolygonF:
        import math
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = outer if i % 2 == 0 else inner
            pts.append(QPointF(center.x() + math.cos(ang) * rad, center.y() + math.sin(ang) * rad))
        return QPolygonF(pts)


def QFontWeight(w: int):
    return QFont.Weight(w)

# ---------------------------------------------------------------------------
# Large preview pane
# ---------------------------------------------------------------------------
class PreviewPane(QWidget):
    def __init__(self, renderer, layout_manager, parent=None) -> None:
        super().__init__(parent)
        self.renderer = renderer
        self.lm = layout_manager
        self.entry: Optional[DesignEntry] = None
        self.layout_entry: Optional[DesignEntry] = None
        self.palette_id: str = "graphite"
        self.data: DesignData = offline_data()
        self.sample: bool = False
        self.custom_name: str = ""
        self.setMinimumHeight(230)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_preview(self, entry: Optional[DesignEntry], palette_id: str,
                    layout_entry: Optional[DesignEntry], data: DesignData,
                    sample: bool, custom_name: str) -> None:
        self.entry = entry
        self.palette_id = palette_id
        self.layout_entry = layout_entry
        self.data = data
        self.sample = sample
        self.custom_name = custom_name
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing |
                         QPainter.RenderHint.SmoothPixmapTransform, True)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        path = QPainterPath()
        path.addRoundedRect(r, 14, 14)
        p.fillPath(path, QBrush(QColor("#090b10")))
        # subtle native-painted dot grid for the stage
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 10))
        for yy in range(16, self.height() - 8, 22):
            for xx in range(16, self.width() - 8, 22):
                p.drawEllipse(xx, yy, 1, 1)
        p.setPen(QPen(QColor("#242b39"), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(r, 14, 14)
        if self.entry is not None and self.layout_entry is not None:
            lw, lh = self.lm.preferred_size(self.layout_entry)
            area = r.adjusted(14, 14, -14, -14)
            self.renderer.paint(p, area, self.entry, self.palette_id, self.data,
                                name=self.custom_name, sample=self.sample, thumb=False,
                                layout_entry=self.layout_entry, logical_size=(lw, lh), radius=14.0)
        p.end()


# ---------------------------------------------------------------------------
# Gallery window
# ---------------------------------------------------------------------------
class GalleryWindow(QWidget):
    activateRequested = Signal(str)
    renameRequested = Signal(str, str)
    resetNameRequested = Signal(str)
    resetAllNamesRequested = Signal()
    favoriteToggled = Signal(str)
    dataModeRequested = Signal(str)
    closed = Signal()

    def __init__(self, renderer, layout_manager, parent=None) -> None:
        super().__init__(parent)
        self.renderer = renderer
        self.lm = layout_manager
        self.setWindowTitle("AMO Monitor — Design Gallery")
        self.setWindowFlags(Qt.WindowType.Window)
        self.setMinimumSize(940, 620)
        self.resize(1220, 800)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)

        # state mirrored from the controller
        self.selected_theme = "graphite"
        self.selected_layout = "classic-ticker"
        self.custom_names: Dict[str, str] = {}
        self.favorites: List[str] = []
        self.data_mode = "live"
        self.live_data: DesignData = offline_data()
        self.connected = False
        self.last_error = ""
        self.demo_data: DesignData = demo_data()
        self.preview_id: str = self.selected_layout
        self._generation = 0
        self._thumb_cache: Dict[tuple, QPixmap] = {}
        self.cards: Dict[str, DesignCard] = {}
        self._building = True

        self._build_ui()
        self._build_cards()
        self._building = False

        self._live_refresh_timer = QTimer(self)
        self._live_refresh_timer.setInterval(2600)
        self._live_refresh_timer.timeout.connect(self._on_live_refresh_tick)

        self._scroll_timer = QTimer(self)
        self._scroll_timer.setSingleShot(True)
        self._scroll_timer.setInterval(140)
        self._scroll_timer.timeout.connect(self._refresh_visible_thumbs)
        self.scroll.verticalScrollBar().valueChanged.connect(lambda _v: self._scroll_timer.start())

        self._apply_theme()
        self._apply_filter()
        self._update_detail()

    # ---- UI construction ------------------------------------------------
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(10)
        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title = QLabel("Design Gallery")
        title.setObjectName("galleryTitle")
        self.subtitle = QLabel("")
        self.subtitle.setObjectName("gallerySubtitle")
        title_col.addWidget(title)
        title_col.addWidget(self.subtitle)
        header.addLayout(title_col)
        header.addStretch(1)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search designs or custom names…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setMinimumWidth(230)
        self.search_edit.setMaximumWidth(300)
        self.search_edit.textChanged.connect(self._apply_filter)
        header.addWidget(self.search_edit)

        self.category_combo = QComboBox()
        self.category_combo.setMinimumWidth(170)
        self.category_combo.currentIndexChanged.connect(self._apply_filter)
        header.addWidget(self.category_combo)

        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        self.preview_btn = QPushButton("Preview data")
        self.live_btn = QPushButton("Live data")
        for b, mode in ((self.preview_btn, "preview"), (self.live_btn, "live")):
            b.setCheckable(True)
            b.setObjectName("modeButton")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            self.mode_group.addButton(b)
            b.clicked.connect(lambda checked=False, m=mode: self.dataModeRequested.emit(m))
        self.live_btn.setChecked(True)
        mode_row = QHBoxLayout()
        mode_row.setSpacing(0)
        mode_row.addWidget(self.preview_btn)
        mode_row.addWidget(self.live_btn)
        header.addLayout(mode_row)

        self.reset_names_btn = QPushButton("Restore all names")
        self.reset_names_btn.setObjectName("ghostButton")
        self.reset_names_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_names_btn.setEnabled(False)
        self.reset_names_btn.clicked.connect(self._confirm_reset_all_names)
        header.addWidget(self.reset_names_btn)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setObjectName("galleryScroll")
        self.container = QWidget()
        self.container.setObjectName("galleryContainer")
        self.flow = FlowLayout(self.container, 8, 8)
        self.scroll.setWidget(self.container)
        self.scroll.viewport().installEventFilter(self)
        splitter.addWidget(self.scroll)

        # Detail panel
        detail = QFrame()
        detail.setObjectName("detailPanel")
        detail.setMinimumWidth(350)
        detail.setMaximumWidth(470)
        dl = QVBoxLayout(detail)
        dl.setContentsMargins(14, 14, 14, 14)
        dl.setSpacing(8)
        self.preview_pane = PreviewPane(self.renderer, self.lm)
        dl.addWidget(self.preview_pane, 1)
        self.preview_title = QLabel("")
        self.preview_title.setObjectName("previewTitle")
        self.preview_title.setWordWrap(True)
        dl.addWidget(self.preview_title)
        self.preview_meta = QLabel("")
        self.preview_meta.setObjectName("previewMeta")
        dl.addWidget(self.preview_meta)
        self.preview_desc = QLabel("")
        self.preview_desc.setObjectName("previewDesc")
        self.preview_desc.setWordWrap(True)
        dl.addWidget(self.preview_desc)

        name_label = QLabel("Custom name")
        name_label.setObjectName("fieldLabel")
        dl.addWidget(name_label)
        name_row = QHBoxLayout()
        name_row.setSpacing(6)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Optional name shown in the widget header")
        self.name_edit.setMaxLength(48)
        self.name_edit.returnPressed.connect(self._apply_name)
        name_row.addWidget(self.name_edit, 1)
        self.apply_name_btn = QPushButton("Apply")
        self.apply_name_btn.setObjectName("ghostButton")
        self.apply_name_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.apply_name_btn.clicked.connect(self._apply_name)
        name_row.addWidget(self.apply_name_btn)
        self.restore_name_btn = QPushButton("Restore")
        self.restore_name_btn.setObjectName("ghostButton")
        self.restore_name_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.restore_name_btn.clicked.connect(self._reset_name)
        name_row.addWidget(self.restore_name_btn)
        dl.addLayout(name_row)

        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self.activate_btn = QPushButton("Activate design")
        self.activate_btn.setObjectName("primaryButton")
        self.activate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.activate_btn.clicked.connect(self._activate_previewed)
        action_row.addWidget(self.activate_btn, 1)
        self.favorite_btn = QPushButton("☆ Favorite")
        self.favorite_btn.setObjectName("ghostButton")
        self.favorite_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.favorite_btn.clicked.connect(self._toggle_favorite_previewed)
        action_row.addWidget(self.favorite_btn)
        dl.addLayout(action_row)

        self.info_label = QLabel("")
        self.info_label.setObjectName("previewInfo")
        self.info_label.setWordWrap(True)
        dl.addWidget(self.info_label)
        splitter.addWidget(detail)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        splitter.setSizes([760, 410])
        root.addWidget(splitter, 1)

        self.add_css()

    def add_css(self) -> None:
        """Native Qt stylesheet (QSS) for the gallery chrome only."""
        self.setStyleSheet("""
            QWidget { background: #0e1015; color: #e7ebf3; font-size: 12px; }
            #galleryTitle { font-size: 20px; font-weight: 700; color: #f3f6fb; background: transparent; }
            #gallerySubtitle { font-size: 11px; color: #8b95a8; background: transparent; }
            #galleryContainer { background: transparent; }
            #galleryScroll { background: #0e1015; border: none; }
            QLineEdit, QComboBox { background: #171b24; border: 1px solid #2a3140; border-radius: 7px; padding: 6px 9px; color: #e7ebf3; selection-background-color: #3c5f96; }
            QLineEdit:focus, QComboBox:focus { border: 1px solid #6f9be0; }
            QComboBox::drop-down { border: none; width: 20px; }
            QComboBox QAbstractItemView { background: #171b24; border: 1px solid #2a3140; selection-background-color: #263752; outline: none; padding: 4px; }
            QPushButton { background: #1a1f2a; border: 1px solid #2c3444; border-radius: 7px; padding: 6px 11px; color: #dfe5ef; }
            QPushButton:hover { background: #222937; border-color: #3c475c; }
            QPushButton:pressed { background: #141922; }
            QPushButton:disabled { color: #586174; background: #141821; border-color: #202633; }
            #primaryButton { background: #3b6cc0; border: 1px solid #5b8ade; color: #ffffff; font-weight: 700; padding: 8px 14px; }
            #primaryButton:hover { background: #4579d2; }
            #primaryButton:pressed { background: #315da8; }
            #ghostButton { background: transparent; border: 1px solid #2c3444; }
            #ghostButton:hover { background: #1b212d; }
            #modeButton { background: #151922; border: 1px solid #2a3140; border-radius: 0px; padding: 6px 11px; color: #9aa5b8; }
            #modeButton:checked { background: #2c4e86; border-color: #4f7bc4; color: #ffffff; font-weight: 700; }
            #modeButton:first { border-top-left-radius: 7px; border-bottom-left-radius: 7px; }
            #modeButton:last { border-top-right-radius: 7px; border-bottom-right-radius: 7px; }
            #detailPanel { background: #11141b; border: 1px solid #232a37; border-radius: 14px; }
            #previewTitle { font-size: 16px; font-weight: 700; color: #f2f5fa; background: transparent; }
            #previewMeta { font-size: 10px; font-weight: 700; color: #7fa3dc; background: transparent; }
            #previewDesc { font-size: 11px; color: #a2acbd; background: transparent; }
            #fieldLabel { font-size: 10px; font-weight: 700; color: #8b95a8; background: transparent; }
            #previewInfo { font-size: 10px; color: #7d8799; background: transparent; }
            QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
            QScrollBar::handle:vertical { background: #2c3444; border-radius: 4px; min-height: 28px; }
            QScrollBar::handle:vertical:hover { background: #3b465b; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
            QSplitter::handle { background: transparent; }
            QToolTip { background: #171b24; color: #e7ebf3; border: 1px solid #2a3140; padding: 4px; }
        """)

    def _apply_theme(self) -> None:
        """Apply the current theme accent to gallery chrome (native palette)."""
        try:
            pal = self.renderer.tm.palette(self.selected_theme)
        except Exception:
            pal = None
        # Keep gallery chrome dark and legible regardless of the widget theme.
        app_font = self.renderer.tm.ui_font_family()
        f = self.font()
        f.setFamily(app_font)
        self.setFont(f)

    # ---- cards ----------------------------------------------------------
    def _build_cards(self) -> None:
        for entry in self.lm.all_entries:
            card = DesignCard(entry, self.container)
            card.clicked.connect(self._on_card_clicked)
            card.doubleClicked.connect(self._on_card_activated)
            card.favoriteToggled.connect(self.favoriteToggled)
            self.flow.addWidget(card)
            self.cards[entry.id] = card

    def _populate_categories(self) -> None:
        current = self.category_combo.currentData() if self.category_combo.count() else "all"
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        for key, label, count in self.lm.family_counts():
            self.category_combo.addItem(f"{label} ({count})", key)
        self.category_combo.addItem(f"Favorites ({len(self.favorites)})", "favorites")
        idx = self.category_combo.findData(current)
        self.category_combo.setCurrentIndex(max(0, idx))
        self.category_combo.blockSignals(False)

    def _apply_filter(self) -> None:
        if self._building:
            return
        self._populate_categories()
        family = self.category_combo.currentData() or "all"
        query = self.search_edit.text()
        # Include favorites first in query so Favorites filter works with search.
        entries = self.lm.filter_entries(family if family in FAMILY_LABELS else "all", query,
                                         favorites=self.favorites, custom_names=self.custom_names)
        if family == "favorites":
            entries = [e for e in entries if e.id in self.favorites]
        visible_ids = {e.id for e in entries}
        order = [e.id for e in entries]
        # Keep stable flow order: apply order via stacking list order = manager order.
        for eid, card in self.cards.items():
            card.setVisible(eid in visible_ids)
        # Move visible cards to front in result order by re-adding layout items is
        # unnecessary because catalog order already matches manager order.
        self._update_card_states()
        n = len(order)
        total = len(self.lm.all_entries)
        self.subtitle.setText(f"{n} of {total} designs shown · 20 themes · 67 layouts · 21 ticker styles · native Qt")
        self.flow.invalidate()
        self._relayout_cards()
        self._scroll_timer.start()
        if self.preview_id not in visible_ids and entries:
            # Keep the previewed card visible if possible; otherwise keep selection.
            pass

    def _relayout_cards(self) -> None:
        w = max(120, self.scroll.viewport().width())
        self.container.setFixedWidth(w)
        h = self.flow.heightForWidth(w)
        self.container.setMinimumHeight(max(h, 10))
        self.flow.activate()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        from PySide6.QtCore import QEvent
        if watched is self.scroll.viewport() and event.type() == QEvent.Type.Resize:
            QTimer.singleShot(0, self._relayout_cards)
        return super().eventFilter(watched, event)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        QTimer.singleShot(0, self._relayout_cards)

    def _update_card_states(self) -> None:
        favs = set(self.favorites)
        for eid, card in self.cards.items():
            e = card.entry
            custom = self.custom_names.get(eid, "")
            display = custom or e.name
            active = (e.kind == "theme" and eid == self.selected_theme) or \
                     (e.kind != "theme" and eid == self.selected_layout)
            card.set_card_state(display, e.name, bool(custom), eid in favs,
                                eid == self.preview_id, active)

    def _entry_for(self, entry_id: str) -> DesignEntry:
        return self.lm.require_entry(entry_id)

    def _layout_for(self, entry: DesignEntry) -> DesignEntry:
        if entry.kind == "theme":
            return self.lm.layout(self.selected_layout)
        return entry

    def _palette_for(self, entry: DesignEntry) -> str:
        if entry.kind == "theme":
            return entry.id
        if entry.kind == "ticker" and entry.palette_id:
            return entry.palette_id
        return self.selected_theme

    def _current_data(self) -> Tuple[DesignData, bool]:
        if self.data_mode == "preview":
            return self.demo_data, True
        return self.live_data, False

    def _thumb_pixmap(self, entry: DesignEntry) -> QPixmap:
        layout = self._layout_for(entry)
        palette = self._palette_for(entry)
        custom = self.custom_names.get(entry.id, "")
        gen = 0 if self.data_mode == "preview" else self._generation
        lw, lh = self.lm.preferred_size(layout)
        if layout.inline:
            lw, lh = min(430.0, float(lw)), max(48.0, min(float(lh), 76.0))
        key = (entry.id, palette, layout.id, gen, lw, lh, custom, self.data_mode,
               self.connected if self.data_mode == "live" else True,
               getattr(self.renderer, "style_key", (100, 100, 100)))
        cached = self._thumb_cache.get(key)
        if cached is not None:
            return cached
        data, sample = self._current_data()
        pm = QPixmap(int(THUMB_W * 2), int(THUMB_H * 2))
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        try:
            self.renderer.paint(p, QRectF(0, 0, THUMB_W * 2, THUMB_H * 2), entry, palette, data,
                                name=custom, sample=sample, thumb=True, layout_entry=layout,
                                logical_size=(lw, lh), radius=10.0)
        finally:
            p.end()
        pm.setDevicePixelRatio(2.0)
        if len(self._thumb_cache) > 520:
            self._thumb_cache.clear()
        self._thumb_cache[key] = pm
        return pm

    def _refresh_visible_thumbs(self) -> None:
        if not self.isVisible():
            return
        vp = self.scroll.viewport().rect()
        y0 = self.scroll.verticalScrollBar().value()
        vis = QRect(0, y0, vp.width(), vp.height())
        for eid, card in self.cards.items():
            if not card.isVisible():
                continue
            if not card.geometry().intersects(vis):
                continue
            try:
                card.set_pixmap(self._thumb_pixmap(card.entry))
            except Exception:
                card.set_pixmap(None)

    def refresh_all_thumbs(self) -> None:
        """Refresh every visible card immediately (used after state changes)."""
        self._refresh_visible_thumbs()

    # ---- controller-facing state ---------------------------------------
    def set_catalog_state(self, selected_theme: str, selected_layout: str,
                          favorites: List[str], custom_names: Dict[str, str]) -> None:
        self.selected_theme = selected_theme
        self.selected_layout = selected_layout
        self.favorites = list(favorites)
        self.custom_names = dict(custom_names)
        if self._building:
            return
        self._apply_theme()
        self._apply_filter()
        self._update_detail()
        self._scroll_timer.start()

    def set_data_state(self, data_mode: str, live_data: DesignData, connected: bool,
                       last_error: str = "") -> None:
        mode_changed = data_mode != self.data_mode
        connected_changed = connected != self.connected
        self.data_mode = data_mode
        self.live_data = live_data
        self.connected = connected
        self.last_error = last_error
        self.preview_btn.setChecked(data_mode == "preview")
        self.live_btn.setChecked(data_mode == "live")
        self._style_key = getattr(self.renderer, "style_key", (100, 100, 100))
        if getattr(self, "_last_style_key", None) != self._style_key:
            self._last_style_key = self._style_key
            self._thumb_cache.clear()
            self._scroll_timer.start()
        if mode_changed:
            self._generation += 1
            self._thumb_cache.clear()
            self._update_detail()
            self._scroll_timer.start()
            if self.isVisible():
                if data_mode == "live":
                    self._live_refresh_timer.start()
                else:
                    self._live_refresh_timer.stop()
        elif data_mode == "live" and connected_changed:
            self._generation += 1
            self._update_detail()
            self._scroll_timer.start()

    def on_live_snapshot(self, data: DesignData, connected: bool, last_error: str = "") -> None:
        old_connected = self.connected
        old_status = self.live_data.status
        self.live_data = data
        self.connected = connected
        self.last_error = last_error
        if self.data_mode == "live":
            self._update_detail()
            if self.isVisible() and (data.status != old_status or connected != old_connected):
                self._scroll_timer.start()

    def _on_live_refresh_tick(self) -> None:
        if self.isVisible() and self.data_mode == "live":
            self._generation += 1
            self._update_detail()
            self._refresh_visible_thumbs()

    # ---- preview / detail ------------------------------------------------
    def _preview_entry_obj(self) -> Optional[DesignEntry]:
        return self.lm.entry(self.preview_id)

    def _update_detail(self) -> None:
        entry = self._preview_entry_obj()
        if entry is None:
            return
        layout = self._layout_for(entry)
        palette = self._palette_for(entry)
        custom = self.custom_names.get(entry.id, "")
        data, sample = self._current_data()
        self.preview_pane.set_preview(entry, palette, layout, data, sample, custom)
        self.preview_title.setText(custom or entry.name)
        kind_label = {"theme": "Theme", "layout": "Layout", "ticker": "Ticker style"}.get(entry.kind, "Layout")
        meta = f"{entry.family_label.upper()} · {kind_label.upper()}"
        if custom:
            meta += f" · ORIGINAL NAME: {entry.name}"
        self.preview_meta.setText(meta)
        self.preview_desc.setText(entry.description or "No description")
        self.name_edit.blockSignals(True)
        self.name_edit.setText(custom)
        self.name_edit.setPlaceholderText(f"Original name: {entry.name}")
        self.name_edit.blockSignals(False)
        self.restore_name_btn.setEnabled(bool(custom))
        is_fav = entry.id in self.favorites
        self.favorite_btn.setText("★ Favorited" if is_fav else "☆ Favorite")
        self.reset_names_btn.setEnabled(bool(self.custom_names))
        active = (entry.kind == "theme" and entry.id == self.selected_theme) or \
                 (entry.kind != "theme" and entry.id == self.selected_layout)
        self.activate_btn.setText("Active design ✓" if active else "Activate design")
        self.activate_btn.setEnabled(True)
        # Info line
        theme_name = self.renderer.tm.name(self.selected_theme)
        if entry.kind == "theme":
            info = (f"Applying this theme re-colours the active layout "
                    f"“{layout.name}”. Themes and layouts combine independently.")
        elif entry.palette_id:
            info = (f"This ticker style owns the “{self.renderer.tm.name(entry.palette_id)}” palette. "
                    f"Activating it selects that palette; choosing a theme later re-colours the same ticker.")
        elif entry.kind == "ticker":
            info = (f"Single-line ticker rendered with the current palette “{theme_name}”. "
                    f"All 21 ticker styles are genuine one-line layouts.")
        else:
            info = (f"Layout combines with any theme; currently “{theme_name}”. "
                    f"Preview uses sample data, live mode reads the backend.")
        if sample:
            info += " Preview pane shows DEMO sample data."
        elif self.connected:
            info += f" Live backend connected · updated {data.updated_label}."
        else:
            info += " Live backend OFFLINE — showing N/A until it reconnects."
        self.info_label.setText(info)

    # ---- user actions ----------------------------------------------------
    def _on_card_clicked(self, entry_id: str) -> None:
        self.preview_id = entry_id
        self._update_card_states()
        self._update_detail()

    def _on_card_activated(self, entry_id: str) -> None:
        self.preview_id = entry_id
        self._update_card_states()
        self._update_detail()
        self.activateRequested.emit(entry_id)

    def _activate_previewed(self) -> None:
        if self.preview_id:
            self.activateRequested.emit(self.preview_id)

    def _apply_name(self) -> None:
        entry = self._preview_entry_obj()
        if entry is None:
            return
        text = self.name_edit.text().strip()
        if not text or text == entry.name:
            self.resetNameRequested.emit(entry.id)
        else:
            self.renameRequested.emit(entry.id, text)

    def _reset_name(self) -> None:
        entry = self._preview_entry_obj()
        if entry is not None:
            self.name_edit.setText("")
            self.resetNameRequested.emit(entry.id)

    def _toggle_favorite_previewed(self) -> None:
        if self.preview_id:
            self.favoriteToggled.emit(self.preview_id)

    def _confirm_reset_all_names(self) -> None:
        if not self.custom_names:
            return
        answer = QMessageBox.question(
            self, "Restore all names",
            "Restore the original name for every design?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.resetAllNamesRequested.emit()

    # ---- visibility ------------------------------------------------------
    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self.data_mode == "live":
            self._live_refresh_timer.start()
        else:
            self._live_refresh_timer.stop()
        QTimer.singleShot(0, self._on_first_show)

    def _on_first_show(self) -> None:
        self._relayout_cards()
        self._update_card_states()
        self._update_detail()
        self._refresh_visible_thumbs()
        # Scroll the active card into view when opening.
        card = self.cards.get(self.selected_layout)
        if card is not None and card.isVisible():
            self.scroll.ensureWidgetVisible(card, 20, 20)

    def hideEvent(self, event) -> None:  # noqa: N802
        super().hideEvent(event)
        self._live_refresh_timer.stop()

    def closeEvent(self, event) -> None:  # noqa: N802
        event.ignore()
        self.hide()
        self.closed.emit()
