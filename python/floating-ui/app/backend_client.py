"""Background polling worker built on the existing AMO Monitor Python SDK.

One worker thread talks to the Rust daemon through ``amo_monitor.AmoMonitor``
(Unix socket by default, optional HTTP API). It never blocks the Qt GUI
thread; snapshots and connection changes arrive through Qt signals.
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QThread, Signal

# Make the repository's existing SDK importable without modifying or copying it.
_PYTHON_ROOT = Path(__file__).resolve().parents[2]
if str(_PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(_PYTHON_ROOT))

from amo_monitor import AmoError, AmoMonitor  # noqa: E402

DEFAULT_SOCKET = "/run/amo-monitor/monitor.sock"


def _friendly_error(exc: Exception, label: str) -> str:
    msg = str(exc).strip().replace("\n", " ")
    if len(msg) > 220:
        msg = msg[:219] + "…"
    if isinstance(exc, AmoError):
        return msg
    return f"Backend error at {label}: {msg or exc.__class__.__name__}"


class BackendWorker(QThread):
    """Single polling thread; active only while live data mode is selected."""

    snapshotReady = Signal(dict)
    connectionChanged = Signal(bool, str)  # connected, message
    pollFailed = Signal(str)

    def __init__(self, socket_path: str = DEFAULT_SOCKET, http_url: str = "",
                 api_key: str = "", interval_ms: int = 1000, timeout: float = 2.5,
                 parent=None) -> None:
        super().__init__(parent)
        self._cv = threading.Condition()
        self._config = {
            "socket_path": socket_path or DEFAULT_SOCKET,
            "http_url": (http_url or "").strip(),
            "api_key": (api_key or "").strip(),
            "interval_ms": max(250, int(interval_ms)),
            "timeout": float(timeout),
        }
        self._active = False
        self._stop = False
        self.worker_thread_ident: Optional[int] = None

    # ---- thread-safe configuration -------------------------------------
    def configure(self, socket_path: Optional[str] = None, http_url: Optional[str] = None,
                  api_key: Optional[str] = None, interval_ms: Optional[int] = None,
                  timeout: Optional[float] = None) -> None:
        with self._cv:
            if socket_path is not None:
                self._config["socket_path"] = (socket_path or DEFAULT_SOCKET).strip()
            if http_url is not None:
                url = (http_url or "").strip()
                if url and not url.lower().startswith(("http://", "https://")):
                    url = "http://" + url
                self._config["http_url"] = url
            if api_key is not None:
                self._config["api_key"] = (api_key or "").strip()
            if interval_ms is not None:
                self._config["interval_ms"] = max(250, int(interval_ms))
            if timeout is not None:
                self._config["timeout"] = max(0.25, float(timeout))
            self._cv.notify_all()

    def set_active(self, active: bool) -> None:
        with self._cv:
            if self._active != bool(active):
                self._active = bool(active)
                self._cv.notify_all()

    def is_active(self) -> bool:
        with self._cv:
            return self._active

    def shutdown(self) -> None:
        with self._cv:
            self._stop = True
            self._active = False
            self._cv.notify_all()
        if not self.wait(4000):
            self.wait(1000)

    # ---- worker loop ----------------------------------------------------
    @staticmethod
    def _label(cfg: dict) -> str:
        return cfg["http_url"] if cfg["http_url"] else cfg["socket_path"]

    @staticmethod
    def _make_monitor(cfg: dict) -> AmoMonitor:
        if cfg["http_url"]:
            return AmoMonitor(
                http=cfg["http_url"],
                api_key=cfg["api_key"] or None,
                timeout=cfg["timeout"],
            )
        return AmoMonitor(socket_path=cfg["socket_path"], timeout=cfg["timeout"])

    def run(self) -> None:  # noqa: D401 - QThread entry point
        self.worker_thread_ident = threading.get_ident()
        monitor: Optional[AmoMonitor] = None
        signature = None
        connected = False
        last_label = ""
        offline_reported = False

        while True:
            with self._cv:
                if self._stop:
                    break
                if not self._active:
                    self._cv.wait(0.5)
                    continue
                cfg = dict(self._config)

            label = self._label(cfg)
            sig = (cfg["socket_path"], cfg["http_url"], cfg["api_key"], cfg["timeout"])
            if sig != signature:
                monitor = self._make_monitor(cfg)
                signature = sig

            started = time.monotonic()
            try:
                snap = monitor.all()
                if not isinstance(snap, dict) or not ("cpu" in snap or "memory" in snap):
                    raise RuntimeError("unexpected snapshot from backend")
                if not connected or last_label != label:
                    connected = True
                    last_label = label
                    offline_reported = False
                    self.connectionChanged.emit(True, f"Connected · {label}")
                self.snapshotReady.emit(snap)
            except Exception as exc:  # noqa: BLE001 - any backend failure is OFFLINE
                if connected or not offline_reported:
                    connected = False
                    offline_reported = True
                    msg = _friendly_error(exc, label)
                    self.pollFailed.emit(msg)
                    self.connectionChanged.emit(False, msg)

            with self._cv:
                if self._stop or not self._active:
                    continue
                # New config or activation wakes the wait immediately.
                if (cfg["socket_path"], cfg["http_url"], cfg["api_key"],
                        cfg["timeout"], cfg["interval_ms"]) != (
                        self._config["socket_path"], self._config["http_url"],
                        self._config["api_key"], self._config["timeout"],
                        self._config["interval_ms"]):
                    continue
                remaining = cfg["interval_ms"] / 1000.0 - (time.monotonic() - started)
                if remaining > 0:
                    self._cv.wait(remaining)
