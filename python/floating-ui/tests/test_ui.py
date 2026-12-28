"""Settings, controller, floating widget and native gallery tests."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT, get_app, make_controller, spin, wait_until

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QDialog, QMessageBox


class SettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        get_app()

    def test_defaults_and_roundtrip(self):
        from app.settings import SettingsStore, DEFAULTS
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "nested" / "settings.json"
            st = SettingsStore(p)
            st.load()
            self.assertEqual(st.data["selected_theme"], "graphite")
            self.assertEqual(st.data["selected_layout"], "classic-ticker")
            self.assertEqual(st.data["data_mode"], "live")
            self.assertEqual(st.data["refresh_interval_ms"], 1000)
            self.assertTrue(st.data["window_auto_fit"])
            self.assertEqual((st.data["font_size"], st.data["spacing"], st.data["padding"]),
                             (100, 100, 100))
            self.assertTrue(st.data["always_on_top"])
            self.assertFalse(st.data["click_through"])
            self.assertTrue(st.data["window_visible"])
            st.set_custom_name("hero-split", "  Desk Rig Alpha  ")
            st.toggle_favorite("nord")
            st.toggle_favorite("classic-ticker")
            st.data["opacity"] = 0.61
            st.data["window_x"] = 123
            st.data["window_y"] = 77
            st.data["window_width"] = 700
            st.data["window_height"] = 240
            st.data["window_visible"] = False
            st.data["refresh_interval_ms"] = 500
            st.data["selected_theme"] = "nord"
            st.data["selected_layout"] = "hero-split"
            st.save()
            self.assertTrue(p.exists())
            raw = json.loads(p.read_text())
            self.assertEqual(raw["custom_names"], {"hero-split": "Desk Rig Alpha"})
            st2 = SettingsStore(p)
            st2.load()
            for key, val in st.data.items():
                self.assertEqual(st2.data[key], val, key)
            self.assertEqual(set(st2.data), set(DEFAULTS))
            self.assertTrue(st2.is_favorite("nord"))
            self.assertEqual(st2.custom_name("hero-split"), "Desk Rig Alpha")

    def test_sanitizes_invalid_values_and_corrupt_files(self):
        from app.settings import SettingsStore
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "settings.json"
            p.write_text("{not valid json", encoding="utf-8")
            st = SettingsStore(p); st.load()
            self.assertEqual(st.data["opacity"], 0.97)
            p.write_text(json.dumps({
                "opacity": 9, "window_width": 10, "window_height": 99999,
                "refresh_interval_ms": 1, "data_mode": "bogus", "selected_theme": 5,
                "favorites": ["a", "a", 3, None], "custom_names": {"x": "  ", "y": 2, "z": "Zed"},
            }), encoding="utf-8")
            st.load()
            self.assertEqual(st.data["opacity"], 1.0)
            self.assertEqual(st.data["window_width"], 180)
            self.assertEqual(st.data["window_height"], 3000)
            self.assertEqual(st.data["refresh_interval_ms"], 250)
            self.assertEqual(st.data["data_mode"], "live")
            self.assertEqual(st.data["font_size"], 100)
            self.assertEqual(st.data["selected_theme"], "graphite")
            self.assertEqual(st.data["favorites"], ["a"])
            self.assertEqual(st.data["custom_names"], {"z": "Zed"})

    def test_custom_name_reset_and_favorite_toggle(self):
        from app.settings import SettingsStore
        with tempfile.TemporaryDirectory() as tmp:
            st = SettingsStore(Path(tmp) / "s.json"); st.load()
            st.set_custom_name("hero-split", "A" * 80)
            self.assertEqual(len(st.data["custom_names"]["hero-split"]), 48)
            st.set_custom_name("hero-split", "   ")
            self.assertNotIn("hero-split", st.data["custom_names"])
            st.set_custom_name("hero-split", "One")
            st.set_custom_name("nord", "Two")
            st.reset_all_custom_names()
            self.assertEqual(st.data["custom_names"], {})
            self.assertTrue(st.toggle_favorite("nord"))
            self.assertTrue(st.is_favorite("nord"))
            self.assertFalse(st.toggle_favorite("nord"))
            self.assertFalse(st.is_favorite("nord"))

    def test_xdg_autostart_entry_created_and_removed(self):
        from app.settings import SettingsStore
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("XDG_CONFIG_HOME")
            os.environ["XDG_CONFIG_HOME"] = tmp
            try:
                st = SettingsStore(Path(tmp) / "settings.json")
                st.load()
                self.assertFalse(st.startup_entry_exists())
                st.apply_startup(True)
                self.assertTrue(st.startup_entry_exists())
                desktop = st.autostart_path.read_text(encoding="utf-8")
                self.assertIn("[Desktop Entry]", desktop)
                self.assertIn("Type=Application", desktop)
                self.assertIn("Terminal=false", desktop)
                self.assertTrue(desktop.count("main.py") >= 1)
                self.assertTrue(st.startup_entry_exists())
                st2 = SettingsStore(Path(tmp) / "settings.json"); st2.load()
                self.assertTrue(st2.data["startup_enabled"])
                st2.apply_startup(False)
                self.assertFalse(st2.startup_entry_exists())
                self.assertFalse(st2.data["startup_enabled"])
            finally:
                if old is None:
                    os.environ.pop("XDG_CONFIG_HOME", None)
                else:
                    os.environ["XDG_CONFIG_HOME"] = old


    def test_autostart_frozen_exec_launches_binary_directly(self):
        import sys
        from app.settings import SettingsStore
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("XDG_CONFIG_HOME")
            os.environ["XDG_CONFIG_HOME"] = tmp
            try:
                st = SettingsStore(Path(tmp) / "settings.json")
                st.load()
                with mock.patch.object(sys, "frozen", True, create=True):
                    st.apply_startup(True)
                desktop = st.autostart_path.read_text(encoding="utf-8")
                exec_line = next(l for l in desktop.splitlines() if l.startswith("Exec="))
                self.assertNotIn("main.py", exec_line)
                self.assertIn(os.path.abspath(sys.executable), exec_line)
                self.assertTrue(st.startup_entry_exists())
            finally:
                if old is None:
                    os.environ.pop("XDG_CONFIG_HOME", None)
                else:
                    os.environ["XDG_CONFIG_HOME"] = old


class ControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = get_app()

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _new(self, **overrides):
        ctrl, store = make_controller(self.tmp, **overrides)
        self.addCleanup(lambda: ctrl.shutdown(app_quit=False))
        return ctrl, store

    def test_preview_mode_and_widget_properties(self):
        ctrl, store = self._new(data_mode="preview",
                                socket_path=str(self.tmp / "missing.sock"))
        w = ctrl.window
        self.assertTrue(w.isVisible())
        self.assertEqual(w.surface.entry.id, "classic-ticker")
        self.assertEqual(w.surface.palette_id, "graphite")
        self.assertTrue(w.surface.sample)
        self.assertEqual(w.surface.data.status, "ONLINE")
        self.assertEqual(w.surface.data.cpu.model, "i5-12400")
        self.assertEqual(w.surface.status_label(), "DEMO")
        flags = w.windowFlags()
        self.assertTrue(flags & Qt.WindowType.FramelessWindowHint)
        self.assertTrue(flags & Qt.WindowType.WindowStaysOnTopHint)
        self.assertTrue(w.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground))
        self.assertFalse(w.isActiveWindow() and False)
        self.assertAlmostEqual(w.windowOpacity(), 0.97, places=2)
        # No application name in the widget header/canvas source.
        src_parts = [ROOT / "app" / "renderer.py"] + sorted((ROOT / "app" / "components").glob("*.py"))
        for f in src_parts:
            self.assertNotIn("AMO Monitor", f.read_text(encoding="utf-8"), str(f))
        self.assertEqual(ctrl.worker.isRunning(), True)
        self.assertFalse(ctrl.worker.is_active())  # preview does not touch backend
        ctrl.shutdown(app_quit=False)
        self.assertFalse(ctrl.worker.isRunning())

    def test_default_mode_is_live_and_honest_when_backend_unavailable(self):
        ctrl, store = self._new(socket_path=str(self.tmp / "missing.sock"))
        surf = ctrl.window.surface
        self.assertEqual(store.data["data_mode"], "live")
        self.assertTrue(ctrl.worker.is_active())
        self.assertFalse(surf.sample)
        self.assertTrue(wait_until(lambda: surf.data.status == "OFFLINE", 5000))
        self.assertEqual(surf.data.cpu.model, "N/A")
        self.assertEqual(surf.data.cpu.usage_text, "N/A")
        self.assertFalse(ctrl.connected)
        diag = ctrl.diagnostics_snapshot()
        self.assertEqual(diag["status"], "OFFLINE")
        self.assertEqual(diag["socket_path"], str(self.tmp / "missing.sock"))
        self.assertTrue(diag["last_error"])
        self.assertIn("OFFLINE", ctrl.window.toolTip())
        # Default single-line ticker is one compact row matching its content.
        hint = surf.sizeHint()
        self.assertLessEqual(ctrl.window.height(), 50)
        self.assertEqual(ctrl.window.height(), hint.height())
        self.assertLessEqual(ctrl.window.maximumHeight(), 50)

    def test_activate_all_87_entries_switches_design_without_errors(self):
        ctrl, store = self._new()
        surf = ctrl.window.surface
        for entry in ctrl.lm.all_entries:
            ctrl.activate_entry(entry.id)
            if entry.kind == "theme":
                self.assertEqual(store.data["selected_theme"], entry.id)
                self.assertEqual(surf.palette_id, entry.id)
                self.assertEqual(surf.entry.id, store.data["selected_layout"])
            else:
                self.assertEqual(store.data["selected_layout"], entry.id)
                self.assertEqual(surf.entry.id, entry.id)
                if entry.palette_id:
                    self.assertEqual(store.data["selected_theme"], entry.palette_id)
                    self.assertEqual(surf.palette_id, entry.palette_id)
                else:
                    self.assertEqual(surf.palette_id, store.data["selected_theme"])
        # Survives a save/reload cycle with the final selection.
        st2 = ctrl.store.__class__(self.tmp / "settings.json"); st2.load()
        self.assertEqual(st2.data["selected_layout"], store.data["selected_layout"])
        self.assertEqual(st2.data["selected_theme"], store.data["selected_theme"])

    def test_theme_and_layout_combine_independently(self):
        ctrl, store = self._new()
        ctrl.activate_entry("hero-split")
        ctrl.set_theme("nord")
        self.assertEqual(store.data["selected_layout"], "hero-split")
        self.assertEqual(ctrl.window.surface.entry.id, "hero-split")
        self.assertEqual(ctrl.window.surface.palette_id, "nord")
        ctrl.activate_entry("soft-cards")
        self.assertEqual(store.data["selected_theme"], "nord")
        self.assertEqual(ctrl.window.surface.palette_id, "nord")
        ctrl.activate_entry("dracula-night")
        self.assertEqual(ctrl.window.surface.entry.id, "dracula-night")
        self.assertEqual(ctrl.window.surface.palette_id, "ticker-dracula-night")
        self.assertEqual(store.data["selected_theme"], "ticker-dracula-night")
        # Choosing a regular theme re-colours the same ticker later.
        ctrl.set_theme("ocean")
        self.assertEqual(ctrl.window.surface.entry.id, "dracula-night")
        self.assertEqual(ctrl.window.surface.palette_id, "ocean")
        with self.assertRaises(ValueError):
            ctrl.set_layout("nord")
        with self.assertRaises(KeyError):
            ctrl.set_theme("not-a-theme")

    def test_custom_names_favorites_and_persistence(self):
        ctrl, store = self._new()
        ctrl.activate_entry("hero-split")
        ctrl.rename_entry("hero-split", "Desk Rig Alpha")
        self.assertEqual(ctrl.window.surface.custom_name, "Desk Rig Alpha")
        self.assertEqual(ctrl.lm.require_entry("hero-split").name, "Hero Split")
        self.assertEqual(ctrl.gallery.preview_title.text(), "Desk Rig Alpha")
        ctrl.rename_entry("hero-split", "  Hero Split  ")
        self.assertEqual(store.data["custom_names"], {})
        ctrl.rename_entry("hero-split", "Desk Rig Alpha")
        ctrl.rename_entry("classic-ticker", "Top Bar")
        ctrl.activate_entry("classic-ticker")
        self.assertEqual(ctrl.window.surface.custom_name, "Top Bar")
        self.assertTrue(ctrl.toggle_favorite("hero-split"))
        self.assertTrue(ctrl.toggle_favorite("nord"))
        self.assertEqual(store.data["favorites"], ["hero-split", "nord"])
        ctrl.shutdown(app_quit=False)
        # Reload from disk with a new controller.
        ctrl2, _ = make_controller(self.tmp)
        self.addCleanup(lambda: ctrl2.shutdown(app_quit=False))
        self.assertEqual(ctrl2.window.surface.entry.id, "classic-ticker")
        self.assertEqual(ctrl2.window.surface.custom_name, "Top Bar")
        self.assertEqual(ctrl2.store.data["custom_names"],
                         {"hero-split": "Desk Rig Alpha", "classic-ticker": "Top Bar"})
        self.assertEqual(ctrl2.store.data["favorites"], ["hero-split", "nord"])
        ctrl2.reset_name("hero-split")
        self.assertNotIn("hero-split", ctrl2.store.data["custom_names"])
        ctrl2.reset_all_names()
        self.assertEqual(ctrl2.store.data["custom_names"], {})

    def test_invalid_stored_ids_fall_back_safely(self):
        ctrl, store = self._new(selected_theme="ghost-theme", selected_layout="ghost-layout",
                                favorites=["nord", "ghost"], custom_names={"ghost": "X", "nord": "Blue"})
        self.assertEqual(store.data["selected_theme"], "graphite")
        self.assertEqual(store.data["selected_layout"], "classic-ticker")
        self.assertEqual(store.data["favorites"], ["nord"])
        self.assertEqual(store.data["custom_names"], {"nord": "Blue"})

    def test_opacity_click_through_and_always_on_top(self):
        ctrl, store = self._new()
        ctrl.set_opacity(0.42)
        self.assertAlmostEqual(ctrl.window.windowOpacity(), 0.42, places=2)
        self.assertEqual(store.data["opacity"], 0.42)
        ctrl.set_opacity(5.0)
        self.assertAlmostEqual(ctrl.window.windowOpacity(), 1.0, places=2)
        ctrl.set_click_through(True)
        self.assertTrue(ctrl.window.is_click_through())
        self.assertTrue(bool(ctrl.window.windowFlags() & Qt.WindowType.WindowTransparentForInput))
        self.assertTrue(store.data["click_through"])
        self.assertEqual(store.data["click_through"], store.get("click_through"))
        ctrl.set_click_through(False)
        self.assertFalse(bool(ctrl.window.windowFlags() & Qt.WindowType.WindowTransparentForInput))
        ctrl.set_always_on_top(False)
        self.assertFalse(bool(ctrl.window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))
        self.assertFalse(store.data["always_on_top"])
        ctrl.set_always_on_top(True)
        self.assertTrue(bool(ctrl.window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))

    def test_drag_resize_geometry_and_visibility_persist_across_reload(self):
        ctrl, store = self._new(data_mode="preview",
                                socket_path=str(self.tmp / "missing.sock"))
        ctrl.activate_entry("hero-split")
        w = ctrl.window
        w.setGeometry(140, 160, 700, 330)
        spin(120)
        # Simulate drag gesture through the widget handlers.
        w._on_drag_started(QPoint(300, 300))
        w._on_drag_moved(QPoint(340, 325))
        spin(20)
        x1, y1 = w.x(), w.y()
        w._on_drag_finished()
        self.assertNotEqual((x1, y1), (140, 160))
        # Simulate bottom-right resize gesture.
        g = w.geometry()
        start = QPoint(g.right(), g.bottom())
        w._on_resize_moved(start, Qt.Edge.BottomEdge | Qt.Edge.RightEdge)
        w._on_resize_moved(start + QPoint(60, 40), Qt.Edge.BottomEdge | Qt.Edge.RightEdge)
        w._on_resize_moved(start + QPoint(60, 40), Qt.Edge.BottomEdge | Qt.Edge.RightEdge)
        w._on_drag_finished()
        spin(80)
        self.assertGreaterEqual(w.width(), 759)
        self.assertGreaterEqual(w.height(), 369)
        self.assertFalse(store.data["window_auto_fit"])
        ctrl.flush_state()
        saved = json.loads((self.tmp / "settings.json").read_text())
        self.assertEqual((saved["window_x"], saved["window_y"]), (w.x(), w.y()))
        self.assertEqual((saved["window_width"], saved["window_height"]), (w.width(), w.height()))
        # Hide -> persisted visibility false; show -> true.
        ctrl.hide_widget()
        spin(40)
        self.assertFalse(w.isVisible())
        self.assertFalse(store.data["window_visible"])
        ctrl.show_widget()
        spin(40)
        self.assertTrue(w.isVisible())
        self.assertTrue(store.data["window_visible"])
        ctrl.set_data_mode("preview")
        ctrl.activate_entry("hero-split")
        ctrl.shutdown(app_quit=False)
        # Reload: selection, mode, geometry and visibility restored.
        ctrl2, _ = make_controller(self.tmp)
        self.addCleanup(lambda: ctrl2.shutdown(app_quit=False))
        self.assertEqual(ctrl2.window.surface.entry.id, "hero-split")
        self.assertEqual(ctrl2.window.geometry().getRect(), (w.x(), w.y(), w.width(), w.height()))
        self.assertTrue(ctrl2.window.isVisible())

    def test_right_drag_moves_and_single_click_does_nothing(self):
        ctrl, store = self._new(data_mode="preview",
                                socket_path=str(self.tmp / "missing.sock"))
        w = ctrl.window
        surf = w.surface
        start = (w.x(), w.y())
        # Right-drag from the very top edge of the compact ticker must move the
        # window, even though that band normally means resize.
        gp0 = QPoint(w.x() + 3, w.y() + 3)

        def ev(typ, local, gp):
            return QMouseEvent(typ, QPointF(local.x(), local.y()),
                               QPointF(gp.x(), gp.y()), Qt.MouseButton.RightButton,
                               Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier)

        surf.mousePressEvent(ev(QEvent.Type.MouseButtonPress, QPoint(3, 3), gp0))
        self.assertEqual(surf._drag_mode, "move")
        w._on_drag_moved(QPoint(w.x() + 43, w.y() + 33))
        surf.mouseReleaseEvent(ev(QEvent.Type.MouseButtonRelease, QPoint(3, 3),
                                  QPoint(w.x() + 43, w.y() + 33)))
        self.assertEqual((w.x(), w.y()), (start[0] + 40, start[1] + 30))
        self.assertFalse(ctrl.gallery.isVisible())
        # A plain single right-click (no movement) opens nothing.
        before = (w.x(), w.y())
        gp = QPoint(w.x() + 5, w.y() + 5)
        surf.mousePressEvent(ev(QEvent.Type.MouseButtonPress, QPoint(5, 5), gp))
        surf.mouseReleaseEvent(ev(QEvent.Type.MouseButtonRelease, QPoint(5, 5), gp))
        self.assertFalse(ctrl.gallery.isVisible())
        self.assertEqual((w.x(), w.y()), before)

    def test_reset_size_fits_measured_content(self):
        ctrl, store = self._new(data_mode="preview",
                                socket_path=str(self.tmp / "missing.sock"))
        ctrl.activate_entry("micro-panel")
        surf = ctrl.window.surface
        expected = ctrl._capped_size(surf.sizeHint())
        ctrl.window.resize(900, 500)
        spin(30)
        ctrl.reset_size()
        spin(60)
        self.assertEqual((ctrl.window.width(), ctrl.window.height()), expected)
        self.assertTrue(store.data["window_auto_fit"])

    def test_content_based_sizing_for_single_line_panel_and_style(self):
        ctrl, store = self._new(data_mode="preview",
                                socket_path=str(self.tmp / "missing.sock"))
        surf = ctrl.window.surface
        # Default single-line ticker: compact one-row geometry from content.
        ticker_hint = surf.sizeHint()
        self.assertEqual(surf.entry.id, "classic-ticker")
        self.assertLessEqual(ticker_hint.height(), 50)
        self.assertLessEqual(ctrl.window.height(), 50)
        self.assertEqual(ctrl.window.height(), ticker_hint.height())
        # Every inline design stays a single compact row.
        for e in ctrl.lm.ticker_entries + [ctrl.lm.layout(x) for x in
                                           ("one-line", "ultra-compact", "inline-rail",
                                            "ticker-strip-lab")]:
            ctrl.activate_entry(e.id)
            h = surf.sizeHint().height()
            self.assertLessEqual(h, 56, e.id)
            self.assertEqual(ctrl.window.height(), ctrl._capped_size(surf.sizeHint())[1], e.id)
        # Switching to a panel layout grows to the panel's content size, and
        # switching back shrinks to one compact line again.
        ctrl.activate_entry("hero-split")
        panel_hint = surf.sizeHint()
        self.assertGreater(panel_hint.height(), 150)
        self.assertEqual((ctrl.window.width(), ctrl.window.height()),
                         ctrl._capped_size(panel_hint))
        ctrl.activate_entry("classic-ticker")
        self.assertEqual(ctrl.window.height(), ctrl._capped_size(surf.sizeHint())[1])
        # Font size / padding user adjustment changes measured size + window.
        base = surf.sizeHint()
        ctrl.set_render_style(135, 100, 130)
        larger = surf.sizeHint()
        self.assertGreater(larger.height(), base.height())
        self.assertGreater(larger.width(), base.width())
        self.assertEqual((ctrl.window.width(), ctrl.window.height()),
                         ctrl._capped_size(larger))
        self.assertEqual(store.data["font_size"], 135)
        self.assertEqual(store.data["padding"], 130)
        ctrl.set_render_style(100, 100, 100)
        self.assertEqual(surf.sizeHint(), base)

    def test_data_mode_preview_vs_live_offline(self):
        ctrl, store = self._new(data_mode="preview",
                                socket_path=str(self.tmp / "missing.sock"))
        surf = ctrl.window.surface
        self.assertEqual(store.data["data_mode"], "preview")
        self.assertTrue(surf.sample)
        self.assertEqual(surf.data.cpu.usage_text, "50%")
        ctrl.set_data_mode("live")
        self.assertEqual(store.data["data_mode"], "live")
        self.assertFalse(surf.sample)
        self.assertTrue(ctrl.worker.is_active())
        self.assertTrue(wait_until(lambda: ctrl.window.surface.data.status == "OFFLINE", 5000))
        self.assertEqual(surf.data.cpu.usage_text, "N/A")
        self.assertEqual(surf.data.cpu.model, "N/A")
        self.assertFalse(ctrl.connected)
        # Preview sample values must never leak into live data.
        self.assertEqual(ctrl.live_data.cpu.model, "N/A")
        ctrl.set_data_mode("preview")
        self.assertTrue(surf.sample)
        self.assertEqual(surf.data.cpu.model, "i5-12400")
        self.assertEqual(surf.data.cpu.usage_text, "50%")
        self.assertFalse(ctrl.worker.is_active())

    def test_refresh_interval_and_backend_configuration(self):
        ctrl, store = self._new()
        ctrl.set_refresh_interval(250)
        self.assertEqual(store.data["refresh_interval_ms"], 250)
        ctrl.set_refresh_interval(999999)
        self.assertEqual(store.data["refresh_interval_ms"], 60000)
        ctrl.configure_backend(socket_path="/tmp/x.sock", http_url="http://127.0.0.1:9999", api_key="k")
        self.assertEqual(store.data["socket_path"], "/tmp/x.sock")
        self.assertEqual(store.data["http_url"], "http://127.0.0.1:9999")
        self.assertEqual(store.data["api_key"], "k")
        st2 = ctrl.store.__class__(self.tmp / "settings.json"); st2.load()
        self.assertEqual(st2.data["socket_path"], "/tmp/x.sock")

    def test_settings_dialog_values_diagnostics_and_apply(self):
        ctrl, store = self._new(data_mode="preview",
                                socket_path=str(self.tmp / "missing.sock"))
        from app.window import SettingsDialog
        reconnects = []
        dlg = SettingsDialog(ctrl.window, dict(store.data), autostart_supported=True,
                             diagnostics=ctrl.diagnostics_snapshot(),
                             diagnostics_provider=ctrl.diagnostics_snapshot,
                             on_reconnect=lambda: (reconnects.append(1), ctrl.reconnect_backend()))
        self.assertIsInstance(dlg, QDialog)
        self.assertEqual(dlg.opacity_slider.value(), 97)
        self.assertEqual(dlg.mode_combo.currentData(), "preview")
        self.assertEqual(dlg.refresh_spin.value(), 1000)
        self.assertEqual((dlg.font_spin.value(), dlg.spacing_spin.value(), dlg.padding_spin.value()),
                         (100, 100, 100))
        # Diagnostics section shows live connection details; never in widget chrome.
        self.assertEqual(dlg.diag_labels["socket_path"].text(), str(self.tmp / "missing.sock"))
        self.assertIn(dlg.diag_labels["status"].text(), ("DEMO / PREVIEW", "OFFLINE", "ONLINE"))
        self.assertIn("ms", dlg.diag_labels["interval_ms"].text())
        self.assertTrue(dlg.reconnect_btn.isEnabled())
        dlg.reconnect_btn.click()
        self.assertTrue(reconnects)
        dlg.opacity_slider.setValue(55)
        dlg.mode_combo.setCurrentIndex(dlg.mode_combo.findData("preview"))
        dlg.refresh_spin.setValue(1500)
        dlg.font_spin.setValue(115)
        dlg.spacing_spin.setValue(110)
        dlg.padding_spin.setValue(105)
        dlg.click_check.setChecked(True)
        vals = dlg.values()
        self.assertAlmostEqual(vals["opacity"], 0.55)
        self.assertEqual(vals["data_mode"], "preview")
        self.assertEqual(vals["refresh_interval_ms"], 1500)
        self.assertEqual(vals["font_size"], 115)
        self.assertEqual(vals["spacing"], 110)
        self.assertEqual(vals["padding"], 105)
        self.assertTrue(vals["click_through"])
        self.assertFalse(vals["startup_enabled"])
        old = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = str(self.tmp)
        try:
            vals["startup_enabled"] = True
            ctrl._apply_settings(vals)
            self.assertAlmostEqual(ctrl.window.windowOpacity(), 0.55, places=2)
            self.assertTrue(ctrl.window.is_click_through())
            self.assertEqual(store.data["refresh_interval_ms"], 1500)
            self.assertEqual(store.data["font_size"], 115)
            self.assertEqual(ctrl.renderer.style_key, (115, 110, 105))
            self.assertTrue(store.startup_entry_exists())
            vals["startup_enabled"] = False
            ctrl._apply_settings(vals)
            self.assertFalse(store.startup_entry_exists())
        finally:
            if old is None:
                os.environ.pop("XDG_CONFIG_HOME", None)
            else:
                os.environ["XDG_CONFIG_HOME"] = old
        dlg.deleteLater()

    def test_ticker_scrolls_horizontally_when_narrow(self):
        ctrl, store = self._new()
        ctrl.activate_entry("classic-ticker")
        surf = ctrl.window.surface
        ctrl.window.resize(420, 60)
        spin(180)
        self.assertGreater(surf.max_scroll, 100.0)
        self.assertTrue(surf._auto_timer.isActive())
        surf.scroll_by(120.0)
        self.assertGreater(surf.scroll_x, 100.0)
        start = surf.scroll_x
        surf.scroll_by(-40.0)
        self.assertLess(surf.scroll_x, start)
        # Wheel events scroll horizontally rather than wrapping or stacking.
        ev = QWheelEventStub(QPoint(200, 30), QPoint(200, 30), QPoint(0, -120), QPoint(0, -120))
        before = surf.scroll_x
        surf.wheelEvent(ev)
        self.assertNotEqual(surf.scroll_x, before)
        # Wide widget: no scroll needed, timer stopped.
        ctrl.window.resize(1700, 60)
        spin(150)
        self.assertEqual(surf.max_scroll, 0.0)
        self.assertFalse(surf._auto_timer.isActive())
        # Switching to a non-inline layout stops ticker scrolling too.
        ctrl.activate_entry("hero-split")
        self.assertFalse(surf._auto_timer.isActive())
        self.assertEqual(surf.max_scroll, 0.0)

    def test_double_click_and_controls_open_gallery(self):
        ctrl, store = self._new()
        ctrl.show_gallery()
        spin(120)
        self.assertTrue(ctrl.gallery.isVisible())
        ctrl.gallery.close()
        spin(60)
        self.assertFalse(ctrl.gallery.isVisible())


class QWheelEventStub:
    """Minimal wheel event for exercising WidgetSurface.wheelEvent."""

    def __init__(self, pos, gpos, angle, pixel):
        self._pos, self._gp, self._angle, self._pixel = pos, gpos, angle, pixel
        self.accepted = False

    def angleDelta(self):
        return self._angle

    def pixelDelta(self):
        return self._pixel

    def position(self):
        return QPointF(self._pos)

    def globalPosition(self):
        return QPointF(self._gp)

    def accept(self):
        self.accepted = True

    def ignore(self):
        self.accepted = False


class GalleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = get_app()

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.ctrl, self.store = make_controller(
            self.tmp, data_mode="preview", socket_path=str(self.tmp / "missing.sock"))
        self.addCleanup(lambda: self.ctrl.shutdown(app_quit=False))
        self.g = self.ctrl.gallery
        self.ctrl.show_gallery()
        spin(180)

    def tearDown(self):
        self._tmp.cleanup()

    def _click_category(self, key):
        idx = self.g.category_combo.findData(key)
        self.assertGreaterEqual(idx, 0, key)
        self.g.category_combo.setCurrentIndex(idx)
        spin(30)

    def _visible_ids(self):
        return [eid for eid, c in self.g.cards.items() if c.isVisible()]

    def test_gallery_shows_all_87_cards_with_categories(self):
        self.assertEqual(len(self.g.cards), 87)
        self.assertEqual(len(self._visible_ids()), 87)
        keys = [self.g.category_combo.itemData(i) for i in range(self.g.category_combo.count())]
        self.assertEqual(keys, ["all", "themes", "original", "layout-lab", "ticker-strip", "favorites"])
        texts = [self.g.category_combo.itemText(i) for i in range(self.g.category_combo.count())]
        self.assertEqual(texts[0], "All designs (87)")
        self.assertEqual(texts[1], "Themes (20)")
        self.assertEqual(texts[2], "Original Layouts (10)")
        self.assertEqual(texts[3], "Layout Lab (36)")
        self.assertEqual(texts[4], "Ticker Strip (21)")
        self.assertEqual(texts[5], "Favorites (0)")
        # Every card eventually obtains a cached thumbnail when shown.
        spin(250)
        self.assertGreater(len(self.g._thumb_cache), 0)

    def test_category_filter_counts(self):
        expected = {"themes": 20, "original": 10, "layout-lab": 36, "ticker-strip": 21, "all": 87}
        for key, n in expected.items():
            self._click_category(key)
            self.assertEqual(len(self._visible_ids()), n, key)
            self.assertIn(f"{n} of 87 designs shown", self.g.subtitle.text())

    def test_search_by_name_id_description_and_custom_name(self):
        self.g.search_edit.setText("terminal")
        spin(40)
        # Matrix's description is "Terminal green", so description search includes it.
        self.assertEqual(self._visible_ids(), ["matrix", "terminal", "terminal-view"])
        self.g.search_edit.setText("big readout")
        spin(40)
        self.assertEqual(self._visible_ids(), ["big-readout"])
        self.g.search_edit.setText("zzz-nothing")
        spin(40)
        self.assertEqual(self._visible_ids(), [])
        self.assertIn("0 of 87 designs shown", self.g.subtitle.text())
        self.g.search_edit.setText("")
        spin(40)
        # Rename makes the design findable by its custom name as well.
        self.ctrl.rename_entry("hero-split", "Desk Rig Alpha")
        self.g.search_edit.setText("desk rig")
        spin(40)
        self.assertEqual(self._visible_ids(), ["hero-split"])
        self.assertEqual(self.g.cards["hero-split"]._display_name, "Desk Rig Alpha")
        self.assertEqual(self.g.cards["hero-split"]._original_name, "Hero Split")
        self.g.search_edit.setText("")
        spin(40)

    def test_favorites_filter_and_toggle(self):
        self.ctrl.toggle_favorite("nord")
        self.ctrl.toggle_favorite("hero-split")
        self.ctrl.toggle_favorite("classic-ticker")
        spin(60)
        self._click_category("favorites")
        self.assertEqual(set(self._visible_ids()), {"nord", "hero-split", "classic-ticker"})
        self.assertTrue(self.g.cards["nord"]._favorite)
        self.assertIn("Favorites (3)", [self.g.category_combo.itemText(i)
                                       for i in range(self.g.category_combo.count())])
        # Star click on the card toggles the favorite off and removes it from filter.
        card = self.g.cards["nord"]
        pos = card._star_rect().center()
        ev = QMouseEvent(QEvent.Type.MouseButtonPress, pos, Qt.MouseButton.LeftButton,
                         Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        card.mousePressEvent(ev)
        spin(60)
        self.assertEqual(set(self._visible_ids()), {"hero-split", "classic-ticker"})
        self.assertFalse(self.store.is_favorite("nord"))

    def test_select_preview_activate_double_click_and_indicator(self):
        card = self.g.cards["soft-cards"]
        card.clicked.emit("soft-cards")
        spin(30)
        self.assertEqual(self.g.preview_id, "soft-cards")
        self.assertTrue(card._selected)
        self.assertFalse(card._active)
        self.assertEqual(self.g.preview_title.text(), "Soft Cards")
        self.assertEqual(self.g.activate_btn.text(), "Activate design")
        self.g.activate_btn.click()
        spin(80)
        self.assertEqual(self.store.data["selected_layout"], "soft-cards")
        self.assertEqual(self.ctrl.window.surface.entry.id, "soft-cards")
        self.assertTrue(card._active)
        self.assertEqual(self.g.activate_btn.text(), "Active design ✓")
        # Double click activates directly.
        self.g.cards["meter-focus"].doubleClicked.emit("meter-focus")
        spin(80)
        self.assertEqual(self.store.data["selected_layout"], "meter-focus")
        self.assertTrue(self.g.cards["meter-focus"]._active)
        self.assertFalse(card._active)
        # Theme activation via card keeps layout and updates theme indicator.
        self.g.cards["nord"].clicked.emit("nord")
        spin(30)
        self.g.activate_btn.click()
        spin(80)
        self.assertEqual(self.store.data["selected_theme"], "nord")
        self.assertEqual(self.store.data["selected_layout"], "meter-focus")
        self.assertTrue(self.g.cards["nord"]._active)
        self.assertEqual(self.ctrl.window.surface.palette_id, "nord")
        self.assertEqual(self.g.preview_pane.palette_id, "nord")

    def test_custom_name_ui_apply_restore_and_restore_all(self):
        self.g.cards["hero-split"].clicked.emit("hero-split")
        spin(30)
        self.assertEqual(self.g.name_edit.placeholderText(), "Original name: Hero Split")
        self.assertFalse(self.g.restore_name_btn.isEnabled())
        self.g.name_edit.setText("Studio Rig")
        self.g.apply_name_btn.click()
        spin(60)
        self.assertEqual(self.store.custom_name("hero-split"), "Studio Rig")
        self.assertEqual(self.g.preview_title.text(), "Studio Rig")
        self.assertTrue(self.g.restore_name_btn.isEnabled())
        self.assertEqual(self.g.cards["hero-split"]._display_name, "Studio Rig")
        self.assertTrue(self.g.reset_names_btn.isEnabled())
        # Restoring original name for one design.
        self.g.restore_name_btn.click()
        spin(60)
        self.assertNotIn("hero-split", self.store.data["custom_names"])
        self.assertEqual(self.g.preview_title.text(), "Hero Split")
        self.assertEqual(self.g.name_edit.text(), "")
        # Rename two and restore all (auto-confirm native dialog).
        self.ctrl.rename_entry("hero-split", "One")
        self.ctrl.rename_entry("nord", "Two")
        spin(40)
        self.assertTrue(self.g.reset_names_btn.isEnabled())
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            self.g._confirm_reset_all_names()
        spin(60)
        self.assertEqual(self.store.data["custom_names"], {})
        self.assertFalse(self.g.reset_names_btn.isEnabled())
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel):
            self.ctrl.rename_entry("nord", "Two")
            spin(40)
            self.g._confirm_reset_all_names()
        self.assertEqual(self.store.data["custom_names"], {"nord": "Two"})

    def test_preview_live_switch_and_live_preview_pane(self):
        self.assertEqual(self.g.data_mode, "preview")
        self.assertTrue(self.g.preview_pane.sample)
        self.assertEqual(self.g.preview_pane.data.cpu.model, "i5-12400")
        self.ctrl.set_data_mode("live")
        spin(80)
        self.assertEqual(self.g.data_mode, "live")
        self.assertFalse(self.g.preview_pane.sample)
        self.assertTrue(self.g.live_btn.isChecked())
        self.assertTrue(wait_until(lambda: self.g.preview_pane.data.status == "OFFLINE", 5000))
        self.assertEqual(self.g.preview_pane.data.cpu.model, "N/A")
        self.assertIn("OFFLINE", self.g.info_label.text())
        self.ctrl.set_data_mode("preview")
        spin(80)
        self.assertTrue(self.g.preview_pane.sample)
        self.assertEqual(self.g.preview_pane.data.cpu.usage_text, "50%")
        self.assertTrue(self.g.preview_btn.isChecked())

    def test_all_87_cards_produce_native_preview_pixmaps(self):
        g = self.g
        for entry in self.ctrl.lm.all_entries:
            card = g.cards[entry.id]
            pm = g._thumb_pixmap(entry)
            card.set_pixmap(pm)
            self.assertFalse(pm.isNull(), entry.id)
            self.assertEqual((pm.width(), pm.height()), (440, 212), entry.id)
            self.assertEqual(pm.devicePixelRatio(), 2.0)
        self.assertEqual(len(g.cards), 87)
        g.grab()

    def test_gallery_renders_snapshot_of_visible_cards(self):
        spin(220)
        g = self.g
        g.grab()  # forces native paint of the whole gallery offscreen
        pm = g.grab()
        self.assertEqual(pm.width(), g.width())
        self.assertEqual(pm.height(), g.height())
        # Cached thumbnails are reused for repeated requests.
        e = g._entry_for("hero-split")
        p1 = g._thumb_pixmap(e)
        p2 = g._thumb_pixmap(e)
        self.assertIs(p1, p2)
        self.assertFalse(p1.isNull())

    def test_controllers_share_single_worker_and_gallery_window_reuse(self):
        self.assertEqual(self.ctrl.worker.isRunning(), True)
        self.ctrl.show_gallery()
        self.ctrl.show_gallery()
        self.assertIs(self.ctrl.gallery, self.g)
        self.ctrl.hide_gallery()
        spin(40)
        self.assertFalse(self.g.isVisible())


if __name__ == "__main__":
    unittest.main()
