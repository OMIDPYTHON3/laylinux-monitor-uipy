"""Background streaming worker for the AMO Monitor Rust daemon.

The worker owns exactly one persistent Unix-socket connection while live mode
is active.  On that connection it asks for the ``hardware`` summary once and
then sends the mandatory streaming request::

    {"action": "stream", "interval_ms": 1000}

and parses newline-delimited JSON objects of the form
``{"timestamp": ..., "sensors": {...}}`` continuously.  Everything runs in a
single ``QThread``; the GUI thread only receives Qt signals.

An optional HTTP endpoint is still supported as a polling fallback (HTTP has
no stream endpoint), while the default/default Unix socket transport is pure
streaming.
"""

from __future__ import annotations

import json
import select
import socket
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
MIN_INTERVAL_MS = 100


def _friendly_error(exc: Exception, label: str) -> str:
    msg = str(exc).strip().replace("\n", " ")
    if len(msg) > 220:
        msg = msg[:219] + "…"
    if isinstance(exc, AmoError):
        return msg
    return f"Backend error at {label}: {msg or exc.__class__.__name__}"


class BackendWorker(QThread):
    """Single streaming/background worker; active only while live mode is on."""

    snapshotReady = Signal(dict)
    hardwareReady = Signal(dict)
    connectionChanged = Signal(bool, str)  # connected, message
    pollFailed = Signal(str)
    statusChanged = Signal(dict)

    def __init__(self, socket_path: str = DEFAULT_SOCKET, http_url: str = "",
                 api_key: str = "", interval_ms: int = 1000, timeout: float = 2.5,
                 parent=None) -> None:
        super().__init__(parent)
        self._cv = threading.Condition()
        self._config = {
            "socket_path": (socket_path or DEFAULT_SOCKET).strip(),
            "http_url": (http_url or "").strip(),
            "api_key": (api_key or "").strip(),
            "interval_ms": max(MIN_INTERVAL_MS, int(interval_ms)),
            "timeout": max(0.25, float(timeout)),
        }
        self._active = False
        self._stop = False
        self._reconnect_requested = False
        # Bumped whenever the active connection has to be re-established
        # (endpoint/interval change, activation, explicit reconnect).
        self._epoch = 0
        self.worker_thread_ident: Optional[int] = None
        self._last_stream_request: Optional[dict] = None
        self._last_connected = False

    # ---- thread-safe configuration -------------------------------------
    def configure(self, socket_path: Optional[str] = None, http_url: Optional[str] = None,
                  api_key: Optional[str] = None, interval_ms: Optional[int] = None,
                  timeout: Optional[float] = None) -> None:
        with self._cv:
            old = dict(self._config)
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
                self._config["interval_ms"] = max(MIN_INTERVAL_MS, int(interval_ms))
            if timeout is not None:
                self._config["timeout"] = max(0.25, float(timeout))
            if self._config != old:
                self._epoch += 1
                self._cv.notify_all()

    def set_active(self, active: bool) -> None:
        with self._cv:
            active = bool(active)
            if self._active != active:
                self._active = active
                self._epoch += 1
                self._cv.notify_all()

    def is_active(self) -> bool:
        with self._cv:
            return self._active

    def reconnect_now(self) -> None:
        """Drop the current connection (if any) and reconnect immediately."""
        with self._cv:
            self._reconnect_requested = True
            self._epoch += 1
            self._cv.notify_all()
        self._emit_status("reconnecting", connected=False, reconnecting=True,
                          attempt=0, message="Reconnect requested")

    def shutdown(self) -> None:
        with self._cv:
            self._stop = True
            self._active = False
            self._cv.notify_all()
        if not self.wait(4000):
            self.wait(1000)

    # ---- helpers --------------------------------------------------------
    @staticmethod
    def _label(cfg: dict) -> str:
        return cfg["http_url"] if cfg["http_url"] else cfg["socket_path"]

    @staticmethod
    def _make_monitor(cfg: dict) -> AmoMonitor:
        if cfg["http_url"]:
            return AmoMonitor(http=cfg["http_url"], api_key=cfg["api_key"] or None,
                              timeout=cfg["timeout"])
        return AmoMonitor(socket_path=cfg["socket_path"], timeout=cfg["timeout"])

    def _emit_status(self, state: str, *, connected: bool = False,
                     reconnecting: bool = False, attempt: int = 0,
                     message: str = "") -> None:
        cfg = dict(self._config)
        self.statusChanged.emit({
            "state": state,
            "connected": bool(connected),
            "reconnecting": bool(reconnecting),
            "attempt": int(attempt),
            "message": message,
            "socket_path": cfg["socket_path"],
            "http_url": cfg["http_url"],
            "interval_ms": cfg["interval_ms"],
            "active": bool(self.is_active()),
        })

    def _should_stop(self, epoch: int) -> bool:
        with self._cv:
            return (self._stop or not self._active or self._epoch != epoch
                    or self._reconnect_requested)

    def _wait_wake(self, seconds: float) -> None:
        """Sleep up to ``seconds``; wake early on stop/config/reconnect."""
        end = time.monotonic() + max(0.0, seconds)
        with self._cv:
            while not self._stop and self._active and not self._reconnect_requested:
                remaining = end - time.monotonic()
                if remaining <= 0:
                    return
                self._cv.wait(min(remaining, 0.25))

    # ---- Unix socket streaming -----------------------------------------
    @staticmethod
    def _json_line(obj: dict) -> bytes:
        return (json.dumps(obj, separators=(",", ":")) + "\n").encode("utf-8")

    def _recv_line(self, sock: socket.socket, buf: bytearray, epoch: int,
                   deadline: Optional[float] = None) -> Optional[bytes]:
        """Read one newline-terminated line while staying interruptible."""
        while True:
            if self._should_stop(epoch):
                return None
            idx = buf.find(b"\n")
            if idx >= 0:
                line = bytes(buf[:idx])
                del buf[:idx + 1]
                return line
            if deadline is not None and time.monotonic() > deadline:
                raise TimeoutError("backend did not answer in time")
            try:
                ready, _, _ = select.select([sock], [], [], 0.1)
            except (OSError, ValueError) as exc:
                raise ConnectionError(f"socket closed: {exc}") from exc
            if not ready:
                continue
            chunk = sock.recv(65536)
            if not chunk:
                return b""
            buf.extend(chunk)

    def _fetch_hardware(self, sock: socket.socket, buf: bytearray, epoch: int) -> Optional[dict]:
        """Ask for the hardware summary on the same socket before streaming."""
        sock.sendall(self._json_line({"action": "hardware"}))
        deadline = time.monotonic() + 2.0
        try:
            line = self._recv_line(sock, buf, epoch, deadline=deadline)
        except Exception:
            return None
        if line is None or line == b"":
            return None
        try:
            obj = json.loads(line.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None
        if not isinstance(obj, dict) or "error" in obj:
            return None
        return obj

    def _run_unix_stream(self, cfg: dict, epoch: int) -> None:
        """One connection attempt: hardware (best effort) then stream forever."""
        label = self._label(cfg)
        interval = max(MIN_INTERVAL_MS, int(cfg["interval_ms"]))
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            try:
                sock.settimeout(max(0.25, float(cfg["timeout"])))
                sock.connect(cfg["socket_path"])
                sock.settimeout(None)
            except OSError as exc:
                raise AmoError(
                    f"cannot reach amo-monitor daemon at {cfg['socket_path']}: {exc}. "
                    "Start it with: amo-monitor --daemon") from exc

            buf = bytearray()
            hw = self._fetch_hardware(sock, buf, epoch)
            if self._should_stop(epoch):
                return
            if hw is not None:
                self.hardwareReady.emit(hw)

            # Mandatory streaming request (newline-delimited JSON).
            request = {"action": "stream", "interval_ms": interval}
            self._last_stream_request = dict(request)
            sock.sendall(self._json_line(request))
            self._emit_status("connecting", connected=False, reconnecting=False,
                              attempt=0, message=f"Streaming from {label}")

            connected_here = False
            while not self._should_stop(epoch):
                try:
                    ready, _, _ = select.select([sock], [], [], 0.1)
                except (OSError, ValueError) as exc:
                    raise ConnectionError(f"socket closed: {exc}") from exc
                if not ready:
                    continue
                chunk = sock.recv(65536)
                if not chunk:
                    if self._should_stop(epoch):
                        return
                    raise ConnectionError("backend closed the stream connection")
                buf.extend(chunk)
                while True:
                    idx = buf.find(b"\n")
                    if idx < 0:
                        break
                    raw = bytes(buf[:idx])
                    del buf[:idx + 1]
                    if not raw.strip():
                        continue
                    try:
                        payload = json.loads(raw.decode("utf-8"))
                    except (ValueError, UnicodeDecodeError) as exc:
                        raise RuntimeError(f"invalid JSON in stream: {exc}") from exc
                    if not isinstance(payload, dict):
                        raise RuntimeError("unexpected stream payload")
                    if "error" in payload:
                        raise RuntimeError(str(payload.get("error")))
                    if not isinstance(payload.get("sensors"), dict):
                        raise RuntimeError("stream payload missing sensors map")
                    if not connected_here:
                        connected_here = True
                        self._last_connected = True
                        self.connectionChanged.emit(True, f"Connected · {label}")
                    self._emit_status("streaming", connected=True, reconnecting=False,
                                      attempt=0, message=f"Streaming · {label}")
                    self.snapshotReady.emit(payload)
        finally:
            try:
                sock.close()
            except OSError:
                pass
            if self._last_connected:
                self._last_connected = False

    # ---- HTTP polling fallback -----------------------------------------
    def _run_http(self, cfg: dict, epoch: int) -> None:
        label = self._label(cfg)
        interval = max(MIN_INTERVAL_MS, int(cfg["interval_ms"])) / 1000.0
        monitor = self._make_monitor(cfg)
        hw = None
        try:
            hw = monitor.hardware()
        except Exception:
            hw = None
        if hw is not None and isinstance(hw, dict):
            self.hardwareReady.emit(hw)
        self._emit_status("connecting", connected=False, message=f"Connecting · {label}")
        connected_here = False
        while not self._should_stop(epoch):
            started = time.monotonic()
            snap = monitor.all()
            if not isinstance(snap, dict) or not ("cpu" in snap or "memory" in snap):
                raise RuntimeError("unexpected snapshot from backend")
            if not connected_here:
                connected_here = True
                self.connectionChanged.emit(True, f"Connected · {label}")
            self._emit_status("polling", connected=True, message=f"Connected · {label}")
            self.snapshotReady.emit(snap)
            while not self._should_stop(epoch):
                remaining = interval - (time.monotonic() - started)
                if remaining <= 0:
                    break
                self._wait_wake(remaining)
                if self._should_stop(epoch):
                    break

    # ---- worker loop ----------------------------------------------------
    def run(self) -> None:  # noqa: D401 - QThread entry point
        self.worker_thread_ident = threading.get_ident()
        attempt = 0
        backoff = 0.5
        last_mode = None

        while True:
            with self._cv:
                if self._stop:
                    break
                if not self._active:
                    self._reconnect_requested = False
                    if last_mode != "idle":
                        last_mode = "idle"
                        attempt = 0
                        backoff = 0.5
                        self._cv.release()
                        try:
                            self._emit_status("preview", connected=False,
                                              message="Preview mode — backend idle")
                            if self._last_connected:
                                self._last_connected = False
                                self.connectionChanged.emit(False, "Preview mode")
                        finally:
                            self._cv.acquire()
                    self._cv.wait(0.25)
                    continue
                cfg = dict(self._config)
                epoch = self._epoch
                manual = self._reconnect_requested
                self._reconnect_requested = False
                last_mode = "active"

            if manual:
                attempt = 0
                backoff = 0.5
            reconnecting = attempt > 0
            self._emit_status("reconnecting" if reconnecting else "connecting",
                              connected=False, reconnecting=reconnecting,
                              attempt=attempt,
                              message=(f"Reconnecting (attempt {attempt}) · {self._label(cfg)}"
                                       if reconnecting else f"Connecting · {self._label(cfg)}"))
            try:
                if cfg["http_url"]:
                    self._run_http(cfg, epoch)
                else:
                    self._run_unix_stream(cfg, epoch)
                # Clean exit from a connection loop: stop, inactive, config
                # change or explicit reconnect.  No error/backoff in that case.
                if self._should_stop(epoch):
                    with self._cv:
                        if self._reconnect_requested:
                            attempt = 0
                            backoff = 0.5
                    continue
            except Exception as exc:  # noqa: BLE001 - any backend failure is OFFLINE
                with self._cv:
                    deliberate = (self._stop or not self._active or self._epoch != epoch
                                  or self._reconnect_requested)
                if deliberate:
                    continue
                msg = _friendly_error(exc, self._label(cfg))
                attempt += 1
                self.pollFailed.emit(msg)
                self.connectionChanged.emit(False, msg)
                self._emit_status("reconnecting", connected=False, reconnecting=True,
                                  attempt=attempt,
                                  message=f"Reconnecting (attempt {attempt}) · {msg}")
                self._wait_wake(backoff)
                backoff = min(backoff * 2.0, 5.0)
                continue

            # Reached only when a loop returned while still supposed to run.
            with self._cv:
                if self._stop:
                    break
                if not self._active:
                    continue
                wait = min(0.25, max(0.05, cfg["timeout"]))
            self._wait_wake(wait)
