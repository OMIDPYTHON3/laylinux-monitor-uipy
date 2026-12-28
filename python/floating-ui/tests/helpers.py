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


def snapshot_to_sensors(snap: dict) -> dict:
    """Convert a legacy engine snapshot into the flat registry sensor map."""
    c = snap.get("cpu") or {}
    mem = snap.get("memory") or {}
    gpus = snap.get("gpu") if isinstance(snap.get("gpu"), list) else []
    g = gpus[0] if gpus and isinstance(gpus[0], dict) else {}
    net = snap.get("network") or {}
    disk = snap.get("disk") or {}
    devices = disk.get("devices") if isinstance(disk.get("devices"), list) else []
    dev = devices[0] if devices and isinstance(devices[0], dict) else {}
    total = mem.get("total")
    used = mem.get("used")
    ram_pct = None
    if isinstance(total, (int, float)) and total > 0 and isinstance(used, (int, float)):
        ram_pct = used / total * 100.0
    return {
        "cpu.usage": c.get("usage"),
        "cpu.temperature": c.get("temp"),
        "cpu.power": c.get("power_w"),
        "cpu.frequency": c.get("freq_mhz"),
        "cpu.voltage": c.get("voltage"),
        "cpu.pl1": c.get("pl1_w"),
        "cpu.pl2": c.get("pl2_w"),
        "cpu.cores": c.get("count"),
        "gpu.usage": g.get("usage"),
        "gpu.temperature": g.get("temp"),
        "gpu.hotspot": None,
        "gpu.power": g.get("power_w"),
        "gpu.voltage": g.get("voltage"),
        "gpu.frequency": g.get("freq_mhz"),
        "gpu.vram.used": None,
        "gpu.vram.total": None,
        "gpu.fan": None,
        "ram.usage": ram_pct,
        "ram.total": total,
        "ram.used": used,
        "ram.free": mem.get("free"),
        "ram.available": mem.get("available"),
        "ram.cached": None,
        "ram.swap.total": mem.get("swap_total"),
        "ram.swap.used": mem.get("swap_used"),
        "ram.speed": mem.get("freq_mhz"),
        "disk.read": disk.get("read_bps"),
        "disk.write": disk.get("write_bps"),
        "disk.iops": disk.get("iops"),
        "disk.active": dev.get("active_percent"),
        "network.download": net.get("down_bps"),
        "network.upload": net.get("up_bps"),
        "network.total.rx": net.get("rx_total"),
        "network.total.tx": net.get("tx_total"),
    }


def snapshot_to_hardware(snap: dict) -> dict:
    """Convert a legacy engine snapshot into a hardware-summary response."""
    c = snap.get("cpu") or {}
    gpus = snap.get("gpu") if isinstance(snap.get("gpu"), list) else []
    disk = snap.get("disk") or {}
    devices = disk.get("devices") if isinstance(disk.get("devices"), list) else []
    return {
        "cpu": {"model": c.get("model"), "cores": c.get("count")},
        "gpu": [
            {
                "name": g.get("name"), "usage": g.get("usage"), "temp": g.get("temp"),
                "power_w": g.get("power_w"), "voltage": g.get("voltage"),
                "freq_mhz": g.get("freq_mhz"), "vram_used": None, "vram_total": None,
            }
            for g in gpus if isinstance(g, dict)
        ],
        "disks": [
            {
                "name": d.get("name"), "manufacturer": d.get("manufacturer"),
                "model": d.get("model"), "removable": False,
                "active_percent": d.get("active_percent"),
            }
            for d in devices if isinstance(d, dict)
        ],
        "network_interfaces": [],
        "battery": [],
    }


class FakeBackend:
    """Tiny Unix-socket server speaking the real amo-monitor protocol.

    Supports the streaming protocol used by the widget (``hardware`` followed
    by one persistent ``stream`` request) plus legacy ``get``/``snapshot``.
    """

    def __init__(self, path, snapshot=None) -> None:
        self.path = str(path)
        self.snapshot = snapshot if snapshot is not None else FAKE_SNAPSHOT
        self.connections = 0
        self.active_connections = 0
        self.requests = []
        self._sock = None
        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._clients = []
        self._client_threads = []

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
        with self._lock:
            clients = list(self._clients)
            self._clients.clear()
        for conn in clients:
            try:
                conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                conn.close()
            except OSError:
                pass
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        for t in self._client_threads:
            t.join(timeout=1.0)
        self._client_threads = []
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
            with self._lock:
                self.connections += 1
                self.active_connections += 1
                self._clients.append(conn)
            t = threading.Thread(target=self._handle_conn, args=(conn,),
                                 name="fake-amo-client", daemon=True)
            self._client_threads.append(t)
            t.start()

    def _send(self, conn, payload: dict) -> bool:
        try:
            conn.sendall((json.dumps(payload) + "\n").encode())
            return True
        except OSError:
            return False

    def _stream_payload(self) -> dict:
        with self._lock:
            snap = self.snapshot
        return {"timestamp": snap.get("ts", int(time.time() * 1000)),
                "sensors": snapshot_to_sensors(snap)}

    def _handle_conn(self, conn) -> None:
        try:
            conn.settimeout(0.15)
            buf = b""
            while not self._stop.is_set():
                while b"\n" not in buf:
                    try:
                        chunk = conn.recv(65536)
                    except socket.timeout:
                        if self._stop.is_set():
                            return
                        continue
                    except OSError:
                        return
                    if not chunk:
                        return
                    buf += chunk
                raw, buf = buf.split(b"\n", 1)
                if not raw.strip():
                    continue
                try:
                    req = json.loads(raw.decode())
                except ValueError:
                    req = {}
                with self._lock:
                    self.requests.append(dict(req) if isinstance(req, dict) else {})
                    snap = self.snapshot
                action = req.get("action") if isinstance(req, dict) else None
                if action == "hardware":
                    if not self._send(conn, snapshot_to_hardware(snap)):
                        return
                elif action == "snapshot":
                    if not self._send(conn, snap):
                        return
                elif action == "get":
                    metrics = req.get("metrics") if isinstance(req, dict) else None
                    sensors = snapshot_to_sensors(snap)
                    if metrics:
                        sensors = {k: sensors.get(k) for k in metrics}
                    if not self._send(conn, {"timestamp": snap.get("ts"), "sensors": sensors}):
                        return
                elif action == "stream":
                    interval_ms = req.get("interval_ms", 1000) if isinstance(req, dict) else 1000
                    try:
                        step = max(0.05, min(0.2, float(interval_ms) / 1000.0))
                    except (TypeError, ValueError):
                        step = 0.1
                    # Stream until the client disconnects or the server stops.
                    while not self._stop.is_set():
                        if not self._send(conn, self._stream_payload()):
                            return
                        if self._stop.wait(step):
                            return
                else:
                    if not self._send(conn, {"error": "unsupported"}):
                        return
        finally:
            with self._lock:
                self.active_connections = max(0, self.active_connections - 1)
                if conn in self._clients:
                    self._clients.remove(conn)
            try:
                conn.close()
            except OSError:
                pass
