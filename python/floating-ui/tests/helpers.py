"""Shared test helpers (offscreen Qt, event-loop spin, fake backend daemon)."""

from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_APP = None


def get_app():
    global _APP
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication(["amo-floating-ui-tests"])
        app.setQuitOnLastWindowClosed(False)
    _APP = app
    return app


def spin(ms: int) -> None:
    from PySide6.QtCore import QEventLoop, QTimer
    loop = QEventLoop()
    QTimer.singleShot(int(ms), loop.quit)
    loop.exec()


def wait_until(cond, timeout_ms: int = 8000, step_ms: int = 25) -> bool:
    deadline = time.monotonic() + timeout_ms / 1000.0
    while time.monotonic() < deadline:
        spin(step_ms)
        try:
            if cond():
                return True
        except Exception:
            pass
    return False


def make_controller(tmp_path, **overrides):
    get_app()
    from app.settings import SettingsStore
    from main import AppController
    store = SettingsStore(Path(tmp_path) / "settings.json")
    store.load()
    store.data.update(overrides)
    store.save()
    ctrl = AppController(get_app(), store)
    return ctrl, store


FAKE_SNAPSHOT = {
    "ts": 1760000000000,
    "version": "test",
    "cpu": {
        "model": "AMD Ryzen 7 5800X 8-Core Processor", "usage": 37, "freq_mhz": 4650,
        "temp": 61, "power_w": 88.5, "voltage": 1.244, "pl1_w": 105, "pl2_w": 142, "count": 16,
    },
    "gpu": [{
        "name": "NVIDIA GeForce RTX 4070", "usage": 63, "freq_mhz": 2610, "temp": 71,
        "power_w": 215, "voltage": 1.03,
    }],
    "memory": {
        "total": 32 * 1024 ** 3, "used": 20 * 1024 ** 3,
        "swap_total": 8 * 1024 ** 3, "swap_used": 2 * 1024 ** 3,
        "type": "DDR5", "freq_mhz": 6000,
    },
    "network": {"up_bps": 2048, "down_bps": 5 * 1048576},
    "disk": {
        "read_bps": 123 * 1048576, "write_bps": 5 * 1048576,
        "devices": [{"name": "nvme0n1", "manufacturer": "Samsung", "model": "990 PRO",
                     "active_percent": 42}],
    },
}

FAKE_SNAPSHOT_2 = {
    **FAKE_SNAPSHOT,
    "ts": 1760000005000,
    "cpu": {**FAKE_SNAPSHOT["cpu"], "usage": 81, "temp": 70},
    "gpu": [{**FAKE_SNAPSHOT["gpu"][0], "usage": 12}],
}


class FakeBackend:
    """Tiny Unix-socket server speaking the amo-monitor snapshot protocol."""

    def __init__(self, path, snapshot=None) -> None:
        self.path = str(path)
        self.snapshot = snapshot if snapshot is not None else FAKE_SNAPSHOT
        self.connections = 0
        self._sock = None
        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.Lock()

    def start(self) -> None:
        try:
            os.unlink(self.path)
        except OSError:
            pass
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.bind(self.path)
        s.listen(8)
        s.settimeout(0.15)
        self._sock = s
        self._stop.clear()
        self._thread = threading.Thread(target=self._serve, name="fake-amo-backend", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        try:
            os.unlink(self.path)
        except OSError:
            pass

    def _serve(self) -> None:
        while not self._stop.is_set():
            sock = self._sock
            if sock is None:
                break
            try:
                conn, _ = sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            with conn:
                try:
                    conn.settimeout(1.0)
                    buf = b""
                    while b"\n" not in buf:
                        chunk = conn.recv(65536)
                        if not chunk:
                            break
                        buf += chunk
                    if not buf:
                        continue
                    try:
                        req = json.loads(buf.split(b"\n")[0].decode())
                    except ValueError:
                        req = {}
                    with self._lock:
                        snap = self.snapshot
                    if req.get("action") == "snapshot":
                        payload = snap
                    elif req.get("action") == "get":
                        payload = {"timestamp": snap.get("ts"), "sensors": {}}
                    else:
                        payload = {"error": "unsupported"}
                    conn.sendall((json.dumps(payload) + "\n").encode())
                    self.connections += 1
                except OSError:
                    continue
