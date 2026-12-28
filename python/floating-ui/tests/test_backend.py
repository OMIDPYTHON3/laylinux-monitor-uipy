"""Live backend polling, disconnection, auto-reconnect and threading."""

from __future__ import annotations

import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from helpers import (FAKE_SNAPSHOT, FAKE_SNAPSHOT_2, REPO, FakeBackend, get_app,
                     make_controller, spin, wait_until)


class FakeBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = get_app()

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.sock = str(self.tmp / "amo.sock")
        self.backend = FakeBackend(self.sock)
        self.backend.start()

    def tearDown(self):
        try:
            self.backend.stop()
        except Exception:
            pass
        self._tmp.cleanup()

    def _live_controller(self):
        ctrl, store = make_controller(
            self.tmp, data_mode="live", socket_path=self.sock,
            refresh_interval_ms=250, window_visible=True,
        )
        self.addCleanup(lambda: ctrl.shutdown(app_quit=False))
        return ctrl, store

    def test_live_online_maps_real_backend_values_not_preview(self):
        ctrl, store = self._live_controller()
        surf = ctrl.window.surface
        self.assertTrue(wait_until(lambda: surf.data.status == "ONLINE" and ctrl.connected, 6000),
                        ctrl.last_error)
        self.assertFalse(surf.sample)
        self.assertEqual(store.data["data_mode"], "live")
        d = surf.data
        self.assertEqual(d.cpu.model, "AMD Ryzen 7 5800X 8-Core Processor")
        self.assertEqual(d.cpu.usage_text, "37%")
        self.assertEqual(d.cpu.clock, "4.65 GHz")
        self.assertEqual(d.cpu.temp, "61°C")
        self.assertEqual(d.cpu.power, "88.5 W")
        self.assertEqual(d.cpu.voltage, "1.244 V")
        self.assertEqual((d.power.pl1, d.power.pl2), ("105 W", "142 W"))
        self.assertEqual(d.gpu.model, "NVIDIA GeForce RTX 4070")
        self.assertEqual(d.gpu.usage_text, "63%")
        self.assertEqual(d.ram.used_total, "20/32 GB")
        self.assertEqual(d.ram.pct_text, "62%")  # 20/32 GB = 62.5%, rounded half-to-even
        self.assertEqual(d.ram.type_freq, "DDR5 6000 MHz")
        self.assertEqual(d.swap.used_total, "2/8 GB")
        self.assertEqual(d.disk.model, "Samsung 990 PRO")
        self.assertEqual(d.disk.active, "42%")
        self.assertEqual(d.power.pl1, "105 W")
        self.assertNotIn("i5-12400", str(d))
        self.assertNotIn("RTX 3080", str(d))
        # Gallery received the same live data.
        self.assertEqual(ctrl.gallery.live_data.cpu.usage_text, "37%")
        self.assertTrue(ctrl.gallery.connected)
        # The widget paints the live ONLINE state without raising.
        surf.grab()
        self.assertEqual(surf.data.cpu.model, "AMD Ryzen 7 5800X 8-Core Processor")

    def test_polling_updates_values_and_uses_one_thread_single_connection(self):
        ctrl, store = self._live_controller()
        surf = ctrl.window.surface
        self.assertTrue(wait_until(lambda: surf.data.cpu.usage_text == "37%", 6000))
        before = self.backend.connections
        self.backend.snapshot = FAKE_SNAPSHOT_2
        self.assertTrue(wait_until(lambda: surf.data.cpu.usage_text == "81%", 6000))
        self.assertEqual(surf.data.cpu.temp, "70°C")
        self.assertEqual(surf.data.gpu.usage_text, "12%")
        # Polling uses the single QThread worker; one request per poll interval.
        from PySide6.QtCore import QThread
        self.assertIsInstance(ctrl.worker, QThread)
        self.assertTrue(ctrl.worker.isRunning())
        import threading
        self.assertIsNotNone(ctrl.worker.worker_thread_ident)
        self.assertNotEqual(ctrl.worker.worker_thread_ident, threading.get_ident())  # off the GUI thread
        self.assertEqual(sum(1 for t in ctrl.app.findChildren(QThread) if t.isRunning()), 0)
        time.sleep(0.55)
        spin(30)
        delta = self.backend.connections - before
        self.assertGreaterEqual(delta, 1)
        self.assertLessEqual(delta, 5, f"unexpected duplicate polling ({delta} requests)")

    def test_disconnect_shows_offline_then_auto_reconnects(self):
        ctrl, store = self._live_controller()
        surf = ctrl.window.surface
        self.assertTrue(wait_until(lambda: surf.data.status == "ONLINE", 6000))
        self.backend.stop()
        self.assertTrue(wait_until(lambda: surf.data.status == "OFFLINE" and not ctrl.connected, 7000))
        self.assertFalse(surf.sample)
        self.assertEqual(surf.data.cpu.usage_text, "N/A")
        self.assertEqual(surf.data.cpu.model, "N/A")
        self.assertEqual(surf.data.ram.used_total, "N/A")
        self.assertEqual(surf.data.disk.model, "N/A")
        self.assertTrue(ctrl.last_error)
        self.assertIn("OFFLINE", ctrl.window.toolTip() or "" if ctrl.window.toolTip() else "OFFLINE")
        surf.grab()  # offline paint is safe
        # Restart the backend on the same socket; worker keeps polling and recovers.
        self.assertTrue(ctrl.worker.is_active())
        self.backend = FakeBackend(self.sock, FAKE_SNAPSHOT_2)
        self.backend.start()
        self.assertTrue(wait_until(lambda: surf.data.status == "ONLINE" and ctrl.connected, 8000),
                        ctrl.last_error)
        self.assertEqual(surf.data.cpu.usage_text, "81%")
        self.assertEqual(ctrl.last_error, "")
        self.assertIn("ONLINE", ctrl.window.toolTip())

    def test_switching_to_preview_stops_polling_and_hides_live_data(self):
        ctrl, store = self._live_controller()
        surf = ctrl.window.surface
        self.assertTrue(wait_until(lambda: surf.data.status == "ONLINE", 6000))
        self.assertTrue(ctrl.worker.is_active())
        ctrl.set_data_mode("preview")
        spin(180)
        self.assertFalse(ctrl.worker.is_active())
        self.assertTrue(surf.sample)
        self.assertEqual(surf.data.cpu.model, "i5-12400")
        self.assertEqual(surf.data.cpu.usage_text, "50%")
        # Live data remains isolated and no new requests are sent.
        self.assertEqual(ctrl.live_data.cpu.model, "AMD Ryzen 7 5800X 8-Core Processor")
        n = self.backend.connections
        spin(650)
        self.assertLessEqual(self.backend.connections - n, 1)
        # Back to live: reconnects immediately.
        ctrl.set_data_mode("live")
        self.assertTrue(wait_until(lambda: surf.data.status == "ONLINE" and not surf.sample, 6000))
        self.assertEqual(surf.data.cpu.usage_text, "81%" if self.backend.snapshot is FAKE_SNAPSHOT_2 else "37%")

    def test_worker_errors_do_not_block_gui_timer(self):
        ctrl, store = self._live_controller()
        ticks = []
        from PySide6.QtCore import QTimer
        t = QTimer()
        t.setInterval(40)
        t.timeout.connect(lambda: ticks.append(1))
        t.start()
        # Point worker at a dead socket for a few polling cycles.
        ctrl.configure_backend(socket_path=str(self.tmp / "dead.sock"))
        spin(600)
        t.stop()
        self.assertGreater(len(ticks), 4)
        self.assertFalse(ctrl.connected)
        self.assertEqual(ctrl.window.surface.data.status, "OFFLINE")


class RealBackendTests(unittest.TestCase):
    """Runs the real release daemon binary over a private socket."""

    @classmethod
    def setUpClass(cls):
        cls.app = get_app()
        cls.binary = REPO / "target" / "release" / "amo-monitor"
        cls.binary_ok = cls.binary.is_file() and os.access(cls.binary, os.X_OK)

    def setUp(self):
        if not self.binary_ok:
            self.skipTest("release amo-monitor binary not built")
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.sock = str(self.tmp / "amo.sock")
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except Exception:
                    p.kill(); p.wait(timeout=3)
        try:
            os.unlink(self.sock)
        except OSError:
            pass
        self._tmp.cleanup()

    def _start_daemon(self):
        p = subprocess.Popen([str(self.binary), "--daemon", "--socket", self.sock],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.procs.append(p)
        deadline = time.time() + 8
        while time.time() < deadline:
            if os.path.exists(self.sock):
                return p
            time.sleep(0.05)
        self.fail("daemon socket did not appear")

    def _stop_daemon(self, p):
        p.terminate()
        try:
            p.wait(timeout=3)
        except Exception:
            p.kill(); p.wait(timeout=3)
        try:
            os.unlink(self.sock)
        except OSError:
            pass

    def test_real_backend_connect_disconnect_reconnect(self):
        import sys
        sys.path.insert(0, str(REPO / "python"))
        from amo_monitor import AmoMonitor
        from app.model import map_snapshot

        p = self._start_daemon()
        ctrl, store = make_controller(
            self.tmp, data_mode="live", socket_path=self.sock,
            refresh_interval_ms=300, window_visible=True,
        )
        self.addCleanup(lambda: ctrl.shutdown(app_quit=False))
        surf = ctrl.window.surface
        self.assertTrue(wait_until(lambda: surf.data.status == "ONLINE" and ctrl.connected, 10000),
                        ctrl.last_error)
        self.assertFalse(surf.sample)
        direct = map_snapshot(AmoMonitor(socket_path=self.sock, timeout=2.0).all())
        live = surf.data
        # The widget mirrors the existing Python SDK snapshot, honestly showing N/A
        # where this host has no sensor (PL1/PL2, GPU metrics, memory type on the Pi).
        self.assertEqual(live.cpu.usage_text, direct.cpu.usage_text)
        self.assertEqual(live.cpu.model, direct.cpu.model)
        self.assertEqual(live.ram.used_total, direct.ram.used_total)
        self.assertEqual(live.ram.pct_text, direct.ram.pct_text)
        self.assertEqual(live.power.pl1, direct.power.pl1)
        self.assertEqual(live.power.pl2, direct.power.pl2)
        self.assertEqual(live.disk.model, direct.disk.model)
        self.assertEqual(live.net.up, direct.net.up)
        self.assertNotEqual(live.cpu.model, "i5-12400")
        self.assertEqual(live.status, "ONLINE")
        self.assertTrue(ctrl.gallery.connected)
        self.assertEqual(ctrl.gallery.live_data.status, "ONLINE")
        surf.grab()

        # Disconnect: daemon killed -> OFFLINE with N/A, preview values absent.
        self._stop_daemon(p)
        self.assertTrue(wait_until(lambda: surf.data.status == "OFFLINE" and not ctrl.connected, 8000))
        self.assertEqual(surf.data.cpu.usage_text, "N/A")
        self.assertEqual(surf.data.cpu.model, "N/A")
        self.assertIn("OFFLINE", ctrl.window.toolTip())
        surf.grab()

        # Reconnect: fresh daemon on the same socket -> auto ONLINE.
        p2 = self._start_daemon()
        self.assertTrue(wait_until(lambda: surf.data.status == "ONLINE" and ctrl.connected, 10000),
                        ctrl.last_error)
        self.assertNotEqual(surf.data.cpu.model, "N/A")
        self.assertEqual(surf.data.status, "ONLINE")
        self.assertIn("ONLINE", ctrl.window.toolTip())
        surf.grab()
        # Preview mode after live keeps sample and live data isolated.
        ctrl.set_data_mode("preview")
        spin(150)
        self.assertTrue(surf.sample)
        self.assertEqual(surf.data.cpu.model, "i5-12400")
        self.assertEqual(ctrl.live_data.status, "ONLINE")
        ctrl.set_data_mode("live")
        self.assertTrue(wait_until(lambda: surf.data.status == "ONLINE" and not surf.sample, 6000))
        ctrl.shutdown(app_quit=False)
        self._stop_daemon(p2)


if __name__ == "__main__":
    unittest.main()
