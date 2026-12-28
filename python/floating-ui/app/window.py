"""Frameless floating window, overlay controls and native settings dialog."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QSlider, QSpinBox, QVBoxLayout,
    QWidget,
)

from .backend_client import DEFAULT_SOCKET
from .widget import WidgetSurface

MIN_W = 320
MIN_H = 48


class GlyphButton(QAbstractButton):
    """Small flat circular button with a custom-painted icon."""

    def __init__(self, kind: str, tooltip: str, parent=None) -> None:
        super().__init__(parent)
        self.kind = kind
        self._hover = False
        self.setFixedSize(24, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = self.rect()
        down = self.isDown()
        p.setPen(QPen(QColor(255, 255, 255, 70 if self._hover else 42), 1.0))
        p.setBrush(QColor(20, 24, 33, 238 if (self._hover or down) else 190))
        p.drawEllipse(r.adjusted(1, 1, -1, -1))
        pen = QPen(QColor(232, 236, 245, 235 if self._hover else 200), 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy = r.center().x() + 0.5, r.center().y() + 0.5
        if self.kind == "gallery":
            for dx in (-4.2, 0.8):
                for dy in (-4.2, 0.8):
                    p.drawRect(int(cx + dx), int(cy + dy), 4, 4)
        elif self.kind == "settings":
            p.drawEllipse(r.adjusted(8, 8, -8, -8))
            for i in range(8):
                import math
                a = i * math.pi / 4.0
                p.drawLine(int(round(cx + math.cos(a) * 5.2)), int(round(cy + math.sin(a) * 5.2)),
                           int(round(cx + math.cos(a) * 7.2)), int(round(cy + math.sin(a) * 7.2)))
        elif self.kind == "minimize":
            p.drawLine(int(cx - 4), int(cy + 2), int(cx + 4), int(cy + 2))
        elif self.kind == "hide":
            p.drawLine(int(cx - 4), int(cy - 1), int(cx), int(cy + 3))
            p.drawLine(int(cx), int(cy + 3), int(cx + 4), int(cy - 1))
            p.drawLine(int(cx - 5), int(cy - 4), int(cx + 5), int(cy - 4))
        p.end()


class WindowControls(QWidget):
    galleryClicked = Signal()
    settingsClicked = Signal()
    minimizeClicked = Signal()
    hideClicked = Signal()
    hoverChanged = Signal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(3)
        self.gallery_btn = GlyphButton("gallery", "Open Design Gallery")
        self.settings_btn = GlyphButton("settings", "Settings")
        self.minimize_btn = GlyphButton("minimize", "Minimize")
        self.hide_btn = GlyphButton("hide", "Hide widget to tray")
        for b in (self.gallery_btn, self.settings_btn, self.minimize_btn, self.hide_btn):
            lay.addWidget(b)
        self.gallery_btn.clicked.connect(self.galleryClicked)
        self.settings_btn.clicked.connect(self.settingsClicked)
        self.minimize_btn.clicked.connect(self.minimizeClicked)
        self.hide_btn.clicked.connect(self.hideClicked)
        self.adjustSize()

    def enterEvent(self, event) -> None:  # noqa: N802
        self.hoverChanged.emit(True)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self.hoverChanged.emit(False)
        super().leaveEvent(event)


class FloatingWindow(QWidget):
    """Frameless, always-on-top, draggable and resizable floating widget."""

    geometryChanged = Signal(int, int, int, int)
    visibilityChanged = Signal(bool)
    hideRequested = Signal()
    minimizeRequested = Signal()
    galleryRequested = Signal()
    settingsRequested = Signal()
    dataModeRequested = Signal(str)
    clickThroughToggled = Signal(bool)
    alwaysOnTopToggled = Signal(bool)
    resetSizeRequested = Signal()
    quitRequested = Signal()

    def __init__(self, renderer, layout_manager, geometry: Optional[tuple] = None,
                 always_on_top: bool = True, parent=None) -> None:
        super().__init__(parent)
        self._always_on_top = bool(always_on_top)
        self._click_through = False
        self._data_mode = "preview"
        flags = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
        if self._always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setWindowTitle("AMO Monitor Widget")
        self.setMinimumSize(MIN_W, MIN_H)
        if geometry:
            x, y, w, h = geometry
            self.setGeometry(int(x), int(y), max(MIN_W, int(w)), max(MIN_H, int(h)))

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.surface = WidgetSurface(renderer, layout_manager, self)
        lay.addWidget(self.surface)

        self.controls = WindowControls(self)
        self.controls.hide()
        self._surface_hover = False
        self._controls_hover = False
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(240)
        self._hide_timer.timeout.connect(self._maybe_hide_controls)

        self.surface.dragStarted.connect(self._on_drag_started)
        self.surface.dragMoved.connect(self._on_drag_moved)
        self.surface.dragFinished.connect(self._on_drag_finished)
        self.surface.resizeMoved.connect(self._on_resize_moved)
        self.surface.hoverChanged.connect(self._on_surface_hover)
        self.surface.contextMenuRequested.connect(self._show_context_menu)
        self.surface.doubleClicked.connect(self.galleryRequested)
        self.controls.galleryClicked.connect(self.galleryRequested)
        self.controls.settingsClicked.connect(self.settingsRequested)
        self.controls.minimizeClicked.connect(self.minimizeRequested)
        self.controls.hideClicked.connect(self.hideRequested)
        self.controls.hoverChanged.connect(self._on_controls_hover)

        self._drag_offset: Optional[QPoint] = None
        self._resize_origin: Optional[QPoint] = None
        self._resize_start_geom: Optional[QRect] = None
        self._resize_edges = Qt.Edge(0)
        self._restoring = False

    # ---- state setters --------------------------------------------------
    def set_opacity_value(self, opacity: float) -> None:
        self.setWindowOpacity(max(0.15, min(1.0, float(opacity))))

    def set_data_mode(self, mode: str) -> None:
        self._data_mode = "live" if mode == "live" else "preview"

    def set_always_on_top(self, enabled: bool) -> None:
        self._always_on_top = bool(enabled)
        self._set_window_flag(Qt.WindowType.WindowStaysOnTopHint, self._always_on_top)

    def set_click_through(self, enabled: bool) -> None:
        self._click_through = bool(enabled)
        self._set_window_flag(Qt.WindowType.WindowTransparentForInput, self._click_through)

    def is_click_through(self) -> bool:
        return self._click_through

    def set_controls_visible(self, visible: bool) -> None:
        self.controls.setVisible(visible)
        if visible:
            self._place_controls()

    def _set_window_flag(self, flag, enabled: bool) -> None:
        visible = self.isVisible()
        geom = self.geometry()
        self._restoring = True
        self.setWindowFlag(flag, bool(enabled))
        if visible:
            self.setGeometry(geom)
            self.show()
        self._restoring = False

    # ---- overlay controls ----------------------------------------------
    def _place_controls(self) -> None:
        self.controls.adjustSize()
        x = max(6, self.width() - self.controls.width() - 8)
        self.controls.move(x, 8)
        self.controls.raise_()

    def _on_surface_hover(self, hovered: bool) -> None:
        self._surface_hover = hovered
        if hovered:
            self._hide_timer.stop()
            self._place_controls()
            self.controls.show()
            self.controls.raise_()
        else:
            self._hide_timer.start()

    def _on_controls_hover(self, hovered: bool) -> None:
        self._controls_hover = hovered
        if hovered:
            self._hide_timer.stop()
        else:
            self._hide_timer.start()

    def _maybe_hide_controls(self) -> None:
        if not self._surface_hover and not self._controls_hover:
            self.controls.hide()

    # ---- drag / resize --------------------------------------------------
    def _on_drag_started(self, global_pos: QPoint) -> None:
        self._drag_offset = global_pos - self.frameGeometry().topLeft()
        self._hide_timer.stop()
        self.controls.hide()

    def _on_drag_moved(self, global_pos: QPoint) -> None:
        if self._drag_offset is not None:
            self.move(global_pos - self._drag_offset)

    def _on_drag_finished(self) -> None:
        self._drag_offset = None
        self._resize_origin = None
        self._resize_start_geom = None
        self._resize_edges = Qt.Edge(0)
        if self.isVisible():
            self.geometryChanged.emit(self.x(), self.y(), self.width(), self.height())

    def _on_resize_moved(self, global_pos: QPoint, edges) -> None:
        if self._resize_origin is None or self._drag_offset is not None:
            self._resize_origin = QPoint(global_pos)
            self._resize_start_geom = QRect(self.geometry())
            self._resize_edges = edges
            return
        origin = self._resize_origin
        base = self._resize_start_geom
        dx = global_pos.x() - origin.x()
        dy = global_pos.y() - origin.y()
        left, top, right, bottom = base.left(), base.top(), base.right(), base.bottom()
        if edges & Qt.Edge.LeftEdge:
            left = min(base.left() + dx, base.right() - MIN_W + 1)
        if edges & Qt.Edge.RightEdge:
            right = max(base.right() + dx, base.left() + MIN_W - 1)
        if edges & Qt.Edge.TopEdge:
            top = min(base.top() + dy, base.bottom() - MIN_H + 1)
        if edges & Qt.Edge.BottomEdge:
            bottom = max(base.bottom() + dy, base.top() + MIN_H - 1)
        self.setGeometry(left, top, right - left + 1, bottom - top + 1)

    # ---- Qt events ------------------------------------------------------
    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._place_controls()
        if self.isVisible() and not self._restoring:
            self.geometryChanged.emit(self.x(), self.y(), self.width(), self.height())

    def moveEvent(self, event) -> None:  # noqa: N802
        super().moveEvent(event)
        if self.isVisible() and not self._restoring:
            self.geometryChanged.emit(self.x(), self.y(), self.width(), self.height())

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if not self._restoring:
            self.visibilityChanged.emit(True)

    def hideEvent(self, event) -> None:  # noqa: N802
        super().hideEvent(event)
        if not self._restoring:
            self.visibilityChanged.emit(False)

    # ---- context menu ---------------------------------------------------
    def _show_context_menu(self, global_pos: QPoint) -> None:
        menu = QMenu(self)
        act_gallery = menu.addAction("Open Design Gallery")
        act_gallery.triggered.connect(self.galleryRequested)
        act_settings = menu.addAction("Settings…")
        act_settings.triggered.connect(self.settingsRequested)
        menu.addSeparator()
        mode_menu = menu.addMenu("Data Mode")
        group = QActionGroup(menu)
        group.setExclusive(True)
        act_preview = QAction("Preview sample data", menu, checkable=True)
        act_live = QAction("Live backend", menu, checkable=True)
        act_preview.setChecked(self._data_mode == "preview")
        act_live.setChecked(self._data_mode == "live")
        group.addAction(act_preview)
        group.addAction(act_live)
        mode_menu.addAction(act_preview)
        mode_menu.addAction(act_live)
        act_preview.triggered.connect(lambda: self.dataModeRequested.emit("preview"))
        act_live.triggered.connect(lambda: self.dataModeRequested.emit("live"))
        menu.addSeparator()
        act_click = QAction("Click-through (ignore mouse)", menu, checkable=True)
        act_click.setChecked(self._click_through)
        act_click.toggled.connect(self.clickThroughToggled)
        menu.addAction(act_click)
        act_top = QAction("Always on top", menu, checkable=True)
        act_top.setChecked(self._always_on_top)
        act_top.toggled.connect(self.alwaysOnTopToggled)
        menu.addAction(act_top)
        act_reset = menu.addAction("Reset widget size")
        act_reset.triggered.connect(self.resetSizeRequested)
        menu.addSeparator()
        act_hide = menu.addAction("Hide widget")
        act_hide.triggered.connect(self.hideRequested)
        act_quit = menu.addAction("Quit")
        act_quit.triggered.connect(self.quitRequested)
        menu.exec(global_pos)


class SettingsDialog(QDialog):
    """Native settings form for widget, backend and startup preferences."""

    def __init__(self, parent, settings: dict, autostart_supported: bool = True) -> None:
        super().__init__(parent)
        self.setWindowTitle("Widget Settings")
        self.setModal(True)
        self.setMinimumWidth(440)
        self._autostart_supported = autostart_supported
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(12)

        title = QLabel("Floating widget settings")
        title.setObjectName("dialogTitle")
        root.addWidget(title)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(10)

        # Appearance
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(15, 100)
        self.opacity_slider.setValue(int(round(float(settings.get("opacity", 0.97)) * 100)))
        self.opacity_label = QLabel(f"{self.opacity_slider.value()}%")
        self.opacity_label.setMinimumWidth(42)
        self.opacity_slider.valueChanged.connect(lambda v: self.opacity_label.setText(f"{v}%"))
        op_row = QHBoxLayout()
        op_row.setContentsMargins(0, 0, 0, 0)
        op_row.addWidget(self.opacity_slider, 1)
        op_row.addWidget(self.opacity_label)
        op_box = QWidget()
        op_box.setLayout(op_row)
        form.addRow("Opacity", op_box)

        self.top_check = QCheckBox("Keep widget above other windows")
        self.top_check.setChecked(bool(settings.get("always_on_top", True)))
        form.addRow("Always on top", self.top_check)

        self.click_check = QCheckBox("Click-through (ignore mouse input)")
        self.click_check.setChecked(bool(settings.get("click_through", False)))
        form.addRow("Click-through", self.click_check)

        # Data
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Preview (sample data)", "preview")
        self.mode_combo.addItem("Live backend", "live")
        self.mode_combo.setCurrentIndex(1 if settings.get("data_mode") == "live" else 0)
        form.addRow("Data source", self.mode_combo)

        self.refresh_spin = QSpinBox()
        self.refresh_spin.setRange(250, 60000)
        self.refresh_spin.setSingleStep(250)
        self.refresh_spin.setSuffix(" ms")
        self.refresh_spin.setValue(int(settings.get("refresh_interval_ms", 1000)))
        form.addRow("Refresh interval", self.refresh_spin)

        self.socket_edit = QLineEdit(str(settings.get("socket_path") or DEFAULT_SOCKET))
        self.socket_edit.setPlaceholderText(DEFAULT_SOCKET)
        form.addRow("Unix socket", self.socket_edit)

        self.http_edit = QLineEdit(str(settings.get("http_url") or ""))
        self.http_edit.setPlaceholderText("Optional — e.g. http://127.0.0.1:8787 (overrides socket)")
        form.addRow("HTTP endpoint", self.http_edit)

        self.api_edit = QLineEdit(str(settings.get("api_key") or ""))
        self.api_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_edit.setPlaceholderText("Optional API key")
        form.addRow("API key", self.api_edit)

        # Startup
        self.startup_check = QCheckBox("Start the widget automatically when I log in")
        self.startup_check.setChecked(bool(settings.get("startup_enabled", False)))
        if not autostart_supported:
            self.startup_check.setEnabled(False)
            self.startup_check.setText("Automatic startup unavailable on this desktop")
        form.addRow("Startup", self.startup_check)
        root.addLayout(form)

        hint = QLabel("Preview values are sample data only and are never mixed into live monitoring. "
                      "Live mode polls the existing AMO Monitor backend.")
        hint.setWordWrap(True)
        hint.setObjectName("dialogHint")
        root.addWidget(hint)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        save_btn = buttons.button(QDialogButtonBox.StandardButton.Save)
        save_btn.setText("Save settings")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancel")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def values(self) -> dict:
        return {
            "opacity": self.opacity_slider.value() / 100.0,
            "always_on_top": self.top_check.isChecked(),
            "click_through": self.click_check.isChecked(),
            "data_mode": self.mode_combo.currentData(),
            "refresh_interval_ms": int(self.refresh_spin.value()),
            "socket_path": self.socket_edit.text().strip() or DEFAULT_SOCKET,
            "http_url": self.http_edit.text().strip(),
            "api_key": self.api_edit.text().strip(),
            "startup_enabled": self.startup_check.isChecked() if self._autostart_supported else False,
        }
