#!/usr/bin/env python3
"""AMO Monitor — native PySide6 floating widget and Design Gallery.

Run:
    python3 main.py                 # floating widget (live streaming by default)
    python3 main.py --mode preview  # isolated DEMO/PREVIEW sample data
    python3 main.py --mode live     # stream the existing AMO Monitor backend
    python3 main.py --gallery       # open the gallery on start

Pure Python + Qt Widgets/QPainter/QSS. No web view, browser or web server.
"""

from __future__ import annotations

import argparse
import os
import signal
import sys
import time
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QObject, QPoint, QRect, QSize, Qt, QTimer  # noqa: E402
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon  # noqa: E402

from app.backend_client import DEFAULT_SOCKET, BackendWorker  # noqa: E402
from app.gallery import GalleryWindow  # noqa: E402
from app.layout_manager import DesignEntry, LayoutManager  # noqa: E402
from app.model import DesignData, demo_data, map_snapshot, offline_data  # noqa: E402
from app.renderer import DesignRenderer  # noqa: E402
from app.settings import SettingsStore, autostart_dir  # noqa: E402
from app.theme_manager import ThemeManager  # noqa: E402
from app.window import FloatingWindow, SettingsDialog  # noqa: E402


def make_icon(renderer: DesignRenderer) -> QIcon:
    icon = QIcon()
    for size in (24, 32, 48, 64, 128, 256):
        pm = QPixmap(size, size)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        renderer.paint_icon(p, size)
        p.end()
        icon.addPixmap(pm)
    return icon


class AppController(QObject):
    """Wires settings, the backend worker thread, the widget and the gallery."""

    def __init__(self, app: QApplication, store: SettingsStore) -> None:
        super().__init__()
        self.app = app
        self.store = store
        self.tm = ThemeManager()
        self.lm = LayoutManager()
        self.renderer = DesignRenderer(self.tm, self.lm)
        self.renderer.validate()

        self._validate_settings()
        s = self.store.data
        self.renderer.set_style(int(s.get("font_size", 100)), int(s.get("spacing", 100)),
                                int(s.get("padding", 100)))
        self.demo: DesignData = demo_data()
        self.live_data: DesignData = offline_data()
        self.connected = False
        self.last_error = ""
        self.hardware: dict = {}
        self.last_snapshot_raw: Optional[dict] = None
        self.snapshot_count = 0
        self.last_success_time = ""
        self.worker_status: dict = {}
        self._quitting = False
        self._fitting = False
        self._last_fit_size: Optional[tuple] = None

        self.icon = make_icon(self.renderer)
        self.app.setWindowIcon(self.icon)

        hint = self._natural_hint()
        geometry = self._initial_geometry(s, hint)
        self.window = FloatingWindow(
            self.renderer, self.lm, geometry=geometry,
            always_on_top=bool(s.get("always_on_top", True)),
        )
        self.window.setWindowIcon(self.icon)
        self.window.set_opacity_value(float(s.get("opacity", 0.97)))
        self.window.set_data_mode(s.get("data_mode", "live"))

        self.gallery = GalleryWindow(self.renderer, self.lm)
        self.gallery.setWindowIcon(self.icon)
        self.gallery.hide()

        # ---- worker thread --------------------------------------------------
        self.worker = BackendWorker(
            socket_path=str(s.get("socket_path") or DEFAULT_SOCKET),
            http_url=str(s.get("http_url") or ""),
            api_key=str(s.get("api_key") or ""),
            interval_ms=int(s.get("refresh_interval_ms", 1000)),
        )
        self.worker.snapshotReady.connect(self._on_snapshot)
        self.worker.hardwareReady.connect(self._on_hardware)
        self.worker.connectionChanged.connect(self._on_connection_changed)
        self.worker.pollFailed.connect(self._on_poll_failed)
        self.worker.statusChanged.connect(self._on_worker_status)
        self.worker.start()

        # ---- timers ---------------------------------------------------------
        self._geom_timer = QTimer(self)
        self._geom_timer.setSingleShot(True)
        self._geom_timer.setInterval(320)
        self._geom_timer.timeout.connect(self._flush_geometry)
        self._pending_geom = None

        # ---- tray -----------------------------------------------------------
        self.tray: Optional[QSystemTrayIcon] = None
        self._tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        self._build_tray()

        # ---- signals --------------------------------------------------------
        w = self.window
        w.galleryRequested.connect(self.show_gallery)
        w.settingsRequested.connect(self.show_settings)
        w.minimizeRequested.connect(self.minimize_widget)
        w.hideRequested.connect(self.hide_widget)
        w.dataModeRequested.connect(self.set_data_mode)
        w.clickThroughToggled.connect(self.set_click_through)
        w.alwaysOnTopToggled.connect(self.set_always_on_top)
        w.resetSizeRequested.connect(lambda: self.reset_size())
        w.userResized.connect(self._on_user_resized)
        w.quitRequested.connect(self.quit)
        w.geometryChanged.connect(self._on_geometry_changed)
        w.visibilityChanged.connect(self._on_visibility_changed)

        g = self.gallery
        g.activateRequested.connect(self.activate_entry)
        g.renameRequested.connect(self.rename_entry)
        g.resetNameRequested.connect(self.reset_name)
        g.resetAllNamesRequested.connect(self.reset_all_names)
        g.favoriteToggled.connect(self.toggle_favorite)
        g.dataModeRequested.connect(self.set_data_mode)
        g.closed.connect(self._on_gallery_closed)

        self._settings_dialog: Optional[SettingsDialog] = None

        # ---- initial state --------------------------------------------------
        self._sync_all(fit=bool(s.get("window_auto_fit", True)))
        if s.get("click_through"):
            self.window.set_click_through(True)
        self._apply_data_mode_to_worker()

        show = bool(s.get("window_visible", True))
        if not show and not self._tray_available:
            show = True
        if show:
            self.window.show()
        self._update_tray_menu()

    # ---- settings validation / geometry ------------------------------------
    def _validate_settings(self) -> None:
        s = self.store.data
        if s.get("selected_theme") not in self.tm.by_id:
            s["selected_theme"] = self.lm.default_theme
        layout = self.lm.entry(str(s.get("selected_layout") or ""))
        if layout is None or layout.kind == "theme":
            s["selected_layout"] = self.lm.default_layout
        # Drop custom names / favourites for unknown ids.
        s["custom_names"] = {k: v for k, v in s.get("custom_names", {}).items()
                             if k in self.lm.by_id and v}
        s["favorites"] = [k for k in s.get("favorites", []) if k in self.lm.by_id]

    def _screen_avail(self) -> QRect:
        screen = self.app.primaryScreen()
        return screen.availableGeometry() if screen is not None else QRect(0, 0, 1440, 900)

    def _natural_hint(self) -> QSize:
        layout = self._active_layout()
        theme = str(self.store.data.get("selected_theme") or self.lm.default_theme)
        data, sample = self._current_data()
        try:
            w, h = self.renderer.natural_size(
                layout, theme, data, name=self._custom_name_for_widget(layout),
                sample=sample, layout_entry=layout,
            )
            return QSize(int(w), int(h))
        except Exception:
            return QSize(900, 44 if layout.inline else 320)

    def _capped_size(self, hint: QSize) -> tuple:
        avail = self._screen_avail()
        max_w = max(180, avail.width() - 20)
        max_h = max(24, avail.height() - 60)
        w = max(180, min(int(hint.width()), max_w))
        h = max(24, min(int(hint.height()), max_h))
        return w, h

    def _initial_geometry(self, s: dict, hint: QSize) -> tuple:
        if bool(s.get("window_auto_fit", True)):
            w, h = self._capped_size(hint)
        else:
            w = max(180, min(4000, int(s.get("window_width", 900))))
            h = max(24, min(3000, int(s.get("window_height", 48))))
        avail = self._screen_avail()
        x, y = s.get("window_x"), s.get("window_y")
        if x is None or y is None:
            x = avail.x() + max(12, avail.width() - w - 28)
            y = avail.y() + 32
        x = max(avail.x() - w + 80, min(int(x), avail.x() + avail.width() - 80))
        y = max(avail.y(), min(int(y), avail.y() + avail.height() - 40))
        return (int(x), int(y), int(w), int(h))

    def _fit_window_to_content(self) -> None:
        """Match window geometry to the measured rendered content."""
        surf = self.window.surface
        surf._refresh_sizing()
        hint = self.window.natural_size()
        w, h = self._capped_size(hint)
        avail = self._screen_avail()
        x = max(avail.x() - w + 80, min(self.window.x(), avail.x() + avail.width() - 80))
        y = max(avail.y(), min(self.window.y(), avail.y() + avail.height() - 40))
        self._fitting = True
        try:
            self.window.setGeometry(int(x), int(y), int(w), int(h))
            self._last_fit_size = (int(w), int(h))
            self.store.data["window_auto_fit"] = True
        finally:
            self._fitting = False

    # ---- state sync ---------------------------------------------------------
    def _active_layout(self) -> DesignEntry:
        return self.lm.layout(str(self.store.data["selected_layout"]))

    def _current_data(self):
        if self.store.data.get("data_mode") == "live":
            return self.live_data, False
        return self.demo, True

    def _custom_name_for_widget(self, layout: DesignEntry) -> str:
        return self.store.custom_name(layout.id, "")

    def _sync_all(self, fit: Optional[bool] = None) -> None:
        s = self.store.data
        theme = str(s["selected_theme"])
        layout = self._active_layout()
        data, sample = self._current_data()
        self.window.surface.set_design(layout, theme, layout_entry=layout)
        self.window.surface.set_custom_name(self._custom_name_for_widget(layout))
        self.window.surface.set_data(data, sample=sample)
        self.window.set_data_mode(str(s.get("data_mode", "live")))
        if fit is None:
            fit = bool(s.get("window_auto_fit", True))
        if fit:
            self._fit_window_to_content()
        self.gallery.set_catalog_state(theme, layout.id, list(s.get("favorites", [])),
                                       dict(s.get("custom_names", {})))
        self.gallery.set_data_state(str(s.get("data_mode", "live")), self.live_data,
                                    self.connected, self.last_error)
        self._update_tray_menu()
        self._update_tooltip()

    def _push_widget_data(self) -> None:
        data, sample = self._current_data()
        self.window.surface.set_data(data, sample=sample)

    def _update_tooltip(self) -> None:
        s = self.store.data
        mode = s.get("data_mode", "live")
        if mode == "preview":
            tip = "AMO Monitor Widget — PREVIEW (DEMO sample data, not live)"
        else:
            data = self.live_data
            if self.connected and data.online:
                tip = f"AMO Monitor Widget — ONLINE · updated {data.updated_label}"
            else:
                tip = "AMO Monitor Widget — OFFLINE"
                if self.last_error:
                    tip += f": {self.last_error}"
        self.window.setToolTip(tip)
        if self.tray is not None:
            self.tray.setToolTip(tip)

    # ---- tray ---------------------------------------------------------------
    def _build_tray(self) -> None:
        if not self._tray_available:
            return
        tray = QSystemTrayIcon(self.icon, self)
        menu = QMenu()
        self._act_show = QAction("Show floating widget", menu)
        self._act_show.triggered.connect(self.show_widget)
        self._act_gallery = QAction("Design Gallery…", menu)
        self._act_gallery.triggered.connect(self.show_gallery)
        self._act_settings = QAction("Settings…", menu)
        self._act_settings.triggered.connect(self.show_settings)
        menu.addAction(self._act_show)
        menu.addAction(self._act_gallery)
        menu.addAction(self._act_settings)
        menu.addSeparator()
        group = QActionGroup(menu)
        group.setExclusive(True)
        self._act_preview = QAction("Preview sample data", menu, checkable=True)
        self._act_live = QAction("Live backend", menu, checkable=True)
        group.addAction(self._act_preview)
        group.addAction(self._act_live)
        self._act_preview.triggered.connect(lambda: self.set_data_mode("preview"))
        self._act_live.triggered.connect(lambda: self.set_data_mode("live"))
        menu.addAction(self._act_preview)
        menu.addAction(self._act_live)
        self._act_click = QAction("Click-through", menu, checkable=True)
        self._act_click.toggled.connect(self.set_click_through)
        menu.addAction(self._act_click)
        self._act_top = QAction("Always on top", menu, checkable=True)
        self._act_top.toggled.connect(self.set_always_on_top)
        menu.addAction(self._act_top)
        menu.addSeparator()
        self._act_hide = QAction("Hide widget", menu)
        self._act_hide.triggered.connect(self.hide_widget)
        self._act_quit = QAction("Quit", menu)
        self._act_quit.triggered.connect(self.quit)
        menu.addAction(self._act_hide)
        menu.addAction(self._act_quit)
        tray.setContextMenu(menu)
        tray.activated.connect(self._on_tray_activated)
        self._tray_menu = menu
        self.tray = tray
        tray.show()

    def _update_tray_menu(self) -> None:
        if self.tray is None:
            return
        s = self.store.data
        mode = s.get("data_mode", "live")
        self._act_preview.setChecked(mode == "preview")
        self._act_live.setChecked(mode == "live")
        self._act_click.blockSignals(True)
        self._act_click.setChecked(bool(s.get("click_through", False)))
        self._act_click.blockSignals(False)
        self._act_top.blockSignals(True)
        self._act_top.setChecked(bool(s.get("always_on_top", True)))
        self._act_top.blockSignals(False)

    def _on_tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.window.isVisible() and not self.window.isMinimized():
                self.hide_widget()
            else:
                self.show_widget()
        elif reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_gallery()

    # ---- design activation ----------------------------------------------------
    def entry_for(self, entry_id: str) -> DesignEntry:
        return self.lm.require_entry(entry_id)

    def activate_entry(self, entry_id: str) -> None:
        entry = self.entry_for(entry_id)
        s = self.store.data
        if entry.kind == "theme":
            s["selected_theme"] = entry.id
        else:
            s["selected_layout"] = entry.id
            if entry.palette_id:
                s["selected_theme"] = entry.palette_id
        self.store.save()
        self.gallery.preview_id = entry.id
        self._sync_all()

    def set_theme(self, theme_id: str) -> None:
        if theme_id not in self.tm.by_id:
            raise KeyError(f"unknown theme: {theme_id}")
        self.store.data["selected_theme"] = theme_id
        self.store.save()
        self._sync_all()

    def set_layout(self, layout_id: str) -> None:
        entry = self.entry_for(layout_id)
        if entry.kind == "theme":
            raise ValueError("theme ids cannot be used as layouts")
        self.activate_entry(layout_id)

    # ---- custom names & favourites -------------------------------------------
    def rename_entry(self, entry_id: str, name: str) -> None:
        entry = self.entry_for(entry_id)
        clean = (name or "").strip()[:48]
        if not clean or clean == entry.name:
            self.store.reset_custom_name(entry_id)
        else:
            self.store.set_custom_name(entry_id, clean)
        self._sync_all()

    def reset_name(self, entry_id: str) -> None:
        self.entry_for(entry_id)
        self.store.reset_custom_name(entry_id)
        self._sync_all()

    def reset_all_names(self) -> None:
        self.store.reset_all_custom_names()
        self._sync_all()

    def toggle_favorite(self, entry_id: str) -> bool:
        self.entry_for(entry_id)
        state = self.store.toggle_favorite(entry_id)
        self._sync_all()
        return state

    # ---- data mode & backend --------------------------------------------------
    def _apply_data_mode_to_worker(self) -> None:
        live = self.store.data.get("data_mode") == "live"
        if live:
            self.worker.configure(
                socket_path=str(self.store.data.get("socket_path") or DEFAULT_SOCKET),
                http_url=str(self.store.data.get("http_url") or ""),
                api_key=str(self.store.data.get("api_key") or ""),
                interval_ms=int(self.store.data.get("refresh_interval_ms", 1000)),
            )
            self.worker.set_active(True)
        else:
            self.worker.set_active(False)

    def set_data_mode(self, mode: str) -> None:
        mode = "live" if mode == "live" else "preview"
        if self.store.data.get("data_mode") == mode:
            self._sync_all()
            return
        self.store.data["data_mode"] = mode
        self.store.save()
        if mode == "live":
            # Show the honest last/offline state immediately; snapshot follows.
            data, sample = self._current_data()
            self.window.surface.set_data(data, sample=False)
            self.window.surface.set_design(self._active_layout(), str(self.store.data["selected_theme"]),
                                           layout_entry=self._active_layout())
            self.window.surface.set_custom_name(self._custom_name_for_widget(self._active_layout()))
        self._sync_all()
        self._apply_data_mode_to_worker()

    def _on_snapshot(self, snap: dict) -> None:
        self.last_snapshot_raw = snap
        self.snapshot_count += 1
        self.last_success_time = time.strftime("%H:%M:%S")
        self.live_data = map_snapshot(snap, online=True, hardware=self.hardware or None)
        self.connected = True
        self.last_error = ""
        if self.store.data.get("data_mode") == "live":
            self._push_widget_data()
            self.gallery.on_live_snapshot(self.live_data, True, "")
        self._update_tooltip()

    def _on_hardware(self, hw: dict) -> None:
        if not isinstance(hw, dict):
            return
        self.hardware = dict(hw)
        # Hardware metadata arrives before streaming; if a snapshot arrived
        # first, remap it immediately with the now-known model names.
        if self.last_snapshot_raw is not None:
            self.live_data = map_snapshot(self.last_snapshot_raw, online=True,
                                          hardware=self.hardware or None)
            if self.store.data.get("data_mode") == "live" and self.connected:
                self._push_widget_data()
                self.gallery.on_live_snapshot(self.live_data, True, self.last_error)
                self._update_tooltip()

    def _on_connection_changed(self, connected: bool, message: str) -> None:
        if message == "Preview mode":
            # Switching to DEMO/preview must not wipe the last live snapshot;
            # the widget is showing isolated preview data anyway.
            self.connected = False
            self._update_tooltip()
            return
        self.connected = bool(connected)
        if connected:
            self.last_error = ""
        else:
            self.last_error = message or "Backend unavailable"
            self.live_data = offline_data()
            self.last_snapshot_raw = None
            if self.store.data.get("data_mode") == "live":
                self._push_widget_data()
                self.gallery.on_live_snapshot(self.live_data, False, self.last_error)
        self._update_tooltip()

    def _on_poll_failed(self, message: str) -> None:
        self.last_error = message or "Backend unavailable"
        if not self.connected and self.store.data.get("data_mode") == "live":
            self.gallery.on_live_snapshot(self.live_data, False, self.last_error)
        self._update_tooltip()

    def _on_worker_status(self, status: dict) -> None:
        if isinstance(status, dict):
            self.worker_status = dict(status)

    def diagnostics_snapshot(self) -> dict:
        s = self.store.data
        mode = s.get("data_mode", "live")
        if mode == "preview":
            status = "DEMO / PREVIEW"
        else:
            status = "ONLINE" if (self.connected and self.live_data.online) else "OFFLINE"
        ws = self.worker_status or {}
        reconnecting = bool(ws.get("reconnecting", False)) and mode == "live"
        if reconnecting:
            attempt = int(ws.get("attempt", 0))
            reconnection = (f"reconnecting (attempt {attempt})" if attempt
                            else "reconnecting")
        elif mode == "preview":
            reconnection = "inactive (preview)"
        elif self.connected:
            reconnection = "automatic on disconnect"
        else:
            reconnection = "waiting to reconnect"
        return {
            "socket_path": str(s.get("socket_path") or DEFAULT_SOCKET),
            "status": status,
            "last_update": self.last_success_time or "never",
            "interval_ms": int(s.get("refresh_interval_ms", 1000)),
            "snapshot_count": int(self.snapshot_count),
            "last_error": self.last_error or "",
            "reconnection": reconnection,
            "connected": bool(self.connected),
            "data_mode": mode,
            "http_url": str(s.get("http_url") or ""),
        }

    def reconnect_backend(self) -> None:
        if self.store.data.get("data_mode") != "live":
            self.set_data_mode("live")
            return
        self.last_error = ""
        self.worker.reconnect_now()

    # ---- window options -------------------------------------------------------
    def set_opacity(self, opacity: float) -> None:
        value = max(0.15, min(1.0, float(opacity)))
        self.store.data["opacity"] = value
        self.store.save()
        self.window.set_opacity_value(value)

    def set_click_through(self, enabled: bool) -> None:
        enabled = bool(enabled)
        self.store.data["click_through"] = enabled
        self.store.save()
        self.window.set_click_through(enabled)
        self._update_tray_menu()

    def set_always_on_top(self, enabled: bool) -> None:
        enabled = bool(enabled)
        self.store.data["always_on_top"] = enabled
        self.store.save()
        self.window.set_always_on_top(enabled)
        self._update_tray_menu()

    def set_refresh_interval(self, interval_ms: int) -> None:
        interval = max(250, min(60000, int(interval_ms)))
        self.store.data["refresh_interval_ms"] = interval
        self.store.save()
        self.worker.configure(interval_ms=interval)

    def set_render_style(self, font_size: int = 100, spacing: int = 100,
                         padding: int = 100) -> None:
        fs = max(70, min(180, int(font_size)))
        sp = max(50, min(200, int(spacing)))
        pd = max(50, min(200, int(padding)))
        s = self.store.data
        s["font_size"], s["spacing"], s["padding"] = fs, sp, pd
        self.store.save()
        self.renderer.set_style(fs, sp, pd)
        self.window.surface._refresh_sizing()
        self._sync_all(fit=True)

    def configure_backend(self, socket_path: Optional[str] = None, http_url: Optional[str] = None,
                          api_key: Optional[str] = None) -> None:
        s = self.store.data
        if socket_path is not None:
            s["socket_path"] = socket_path.strip() or DEFAULT_SOCKET
        if http_url is not None:
            s["http_url"] = http_url.strip()
        if api_key is not None:
            s["api_key"] = api_key.strip()
        self.store.save()
        self.worker.configure(socket_path=s.get("socket_path"), http_url=s.get("http_url"),
                              api_key=s.get("api_key"))

    # ---- geometry & visibility ------------------------------------------------
    def _on_geometry_changed(self, x: int, y: int, w: int, h: int) -> None:
        if self._quitting or self._fitting:
            return
        if self.window.isMinimized():
            return
        self._pending_geom = (int(x), int(y), int(w), int(h))
        self._geom_timer.start()

    def _on_user_resized(self) -> None:
        # A manual drag-resize opts out of content auto-fit until "Reset size".
        self.store.data["window_auto_fit"] = False
        self.store.save()

    def _flush_geometry(self) -> None:
        if self._pending_geom is None:
            return
        x, y, w, h = self._pending_geom
        self._pending_geom = None
        s = self.store.data
        s["window_x"], s["window_y"] = x, y
        s["window_width"], s["window_height"] = max(180, min(4000, w)), max(24, min(3000, h))
        self.store.save()

    def flush_state(self) -> None:
        """Persist pending geometry and visibility immediately (tests/shutdown)."""
        self._geom_timer.stop()
        self._flush_geometry()
        s = self.store.data
        if not self._quitting:
            s["window_visible"] = bool(self.window.isVisible() and not self.window.isMinimized())
            if self.window.isVisible() and not self.window.isMinimized():
                s["window_x"], s["window_y"] = self.window.x(), self.window.y()
                s["window_width"], s["window_height"] = self.window.width(), self.window.height()
        self.store.save()

    def _on_visibility_changed(self, visible: bool) -> None:
        if self._quitting:
            return
        self.store.data["window_visible"] = bool(visible)
        self.store.save()

    def reset_size(self) -> None:
        """Return to the measured content size for the active design."""
        self._fit_window_to_content()
        self.store.save()

    # ---- windows ---------------------------------------------------------------
    def show_widget(self) -> None:
        if self.window.isMinimized():
            self.window.showNormal()
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()

    def hide_widget(self) -> None:
        self.window.hide()

    def minimize_widget(self) -> None:
        self.window.showMinimized()

    def show_gallery(self) -> None:
        s = self.store.data
        if not self.gallery.isVisible():
            # Opening the gallery starts on the currently active layout.
            self.gallery.preview_id = self._active_layout().id
        self.gallery.set_catalog_state(str(s["selected_theme"]), self._active_layout().id,
                                       list(s.get("favorites", [])), dict(s.get("custom_names", {})))
        self.gallery.set_data_state(str(s.get("data_mode", "live")), self.live_data,
                                    self.connected, self.last_error)
        self.gallery.show()
        self.gallery.raise_()
        self.gallery.activateWindow()

    def hide_gallery(self) -> None:
        self.gallery.hide()

    def _on_gallery_closed(self) -> None:
        pass

    def _apply_settings(self, vals: dict) -> None:
        s = self.store.data
        s["opacity"] = vals["opacity"]
        s["always_on_top"] = vals["always_on_top"]
        s["click_through"] = vals["click_through"]
        s["refresh_interval_ms"] = vals["refresh_interval_ms"]
        s["socket_path"] = vals["socket_path"]
        s["http_url"] = vals["http_url"]
        s["api_key"] = vals["api_key"]
        s["font_size"] = int(vals.get("font_size", s.get("font_size", 100)))
        s["spacing"] = int(vals.get("spacing", s.get("spacing", 100)))
        s["padding"] = int(vals.get("padding", s.get("padding", 100)))
        self.store.apply_startup(bool(vals["startup_enabled"]))
        self.renderer.set_style(s["font_size"], s["spacing"], s["padding"])
        self.window.set_opacity_value(vals["opacity"])
        self.window.set_always_on_top(vals["always_on_top"])
        self.window.set_click_through(vals["click_through"])
        self.worker.configure(socket_path=vals["socket_path"], http_url=vals["http_url"],
                              api_key=vals["api_key"], interval_ms=vals["refresh_interval_ms"])
        mode = vals["data_mode"]
        if mode != s.get("data_mode"):
            self.set_data_mode(mode)
        else:
            self.store.save()
            self.window.surface._refresh_sizing()
            self._sync_all(fit=True)
            self._apply_data_mode_to_worker()

    def show_settings(self) -> None:
        self.flush_state()
        dlg = SettingsDialog(
            self.window, dict(self.store.data), autostart_supported=True,
            diagnostics=self.diagnostics_snapshot(),
            diagnostics_provider=self.diagnostics_snapshot,
            on_reconnect=self.reconnect_backend,
        )
        self._settings_dialog = dlg
        if dlg.exec() != SettingsDialog.DialogCode.Accepted:
            self._settings_dialog = None
            return
        vals = dlg.values()
        self._settings_dialog = None
        self._apply_settings(vals)

    # ---- shutdown --------------------------------------------------------------
    def shutdown(self, app_quit: bool = True) -> None:
        if self._quitting:
            return
        self.flush_state()
        self._quitting = True
        try:
            self.worker.shutdown()
        except Exception:
            pass
        self.gallery.hide()
        if self.tray is not None:
            self.tray.hide()
        self.window.hide()
        if app_quit:
            self.app.quit()

    def quit(self) -> None:
        self.shutdown(app_quit=True)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="AMO Monitor native floating widget and design gallery")
    p.add_argument("--config", default=None, help="Path to settings.json (default: XDG config dir)")
    p.add_argument("--socket", default=None, help="Unix socket path of the AMO Monitor daemon")
    p.add_argument("--http", default=None, help="HTTP API endpoint (overrides Unix socket)")
    p.add_argument("--api-key", default=None, help="Optional HTTP API key")
    p.add_argument("--mode", choices=("preview", "live"), default=None, help="Data source")
    p.add_argument("--gallery", action="store_true", help="Open the Design Gallery on start")
    p.add_argument("--reset-window", action="store_true", help="Ignore stored window position/size")
    p.add_argument("--select", default=None, help="Activate a design id on start")
    return p


def main(argv: Optional[list] = None) -> int:
    args = build_parser().parse_args(argv)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("AMO Monitor Floating UI")
    app.setApplicationDisplayName("AMO Monitor")
    app.setOrganizationName("AMO Monitor")
    app.setQuitOnLastWindowClosed(False)

    store = SettingsStore(Path(args.config) if args.config else None)
    store.load()
    changed = False
    if args.socket is not None:
        store.data["socket_path"] = args.socket.strip() or DEFAULT_SOCKET
        changed = True
    if args.http is not None:
        store.data["http_url"] = args.http.strip()
        changed = True
    if args.api_key is not None:
        store.data["api_key"] = args.api_key.strip()
        changed = True
    if args.mode is not None:
        store.data["data_mode"] = args.mode
        changed = True
    if args.reset_window:
        store.data["window_x"] = None
        store.data["window_y"] = None
        store.data["window_auto_fit"] = True
        store.data["window_width"] = 900
        store.data["window_height"] = 48
        store.data["window_visible"] = True
        store.data["click_through"] = False
        changed = True
    if changed:
        store.save()

    controller = AppController(app, store)
    if args.select:
        try:
            controller.activate_entry(args.select)
        except KeyError as exc:
            print(f"warning: {exc}", file=sys.stderr)
    if args.gallery:
        controller.show_gallery()

    # Graceful shutdown on SIGINT/SIGTERM (Ctrl+C in a terminal).
    def _signal_handler(*_args):
        controller.quit()
    try:
        signal.signal(signal.SIGINT, _signal_handler)
        signal.signal(signal.SIGTERM, _signal_handler)
    except (ValueError, OSError):
        pass
    # Let the Python interpreter run periodically so signals are delivered.
    pulse = QTimer()
    pulse.start(250)
    pulse.timeout.connect(lambda: None)
    controller._pulse = pulse

    rc = app.exec()
    if not controller._quitting:
        controller.quit()
    return int(rc)


if __name__ == "__main__":
    raise SystemExit(main())
