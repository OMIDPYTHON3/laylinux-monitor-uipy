"""Persistent settings and optional XDG autostart entry."""

from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict

APP_DIR_NAME = "amo-monitor-floating-ui"
SETTINGS_FILENAME = "settings.json"
AUTOSTART_FILENAME = "amo-monitor-widget.desktop"

DEFAULTS: Dict[str, Any] = {
    "version": 1,
    "selected_theme": "graphite",
    "selected_layout": "classic-ticker",
    "custom_names": {},
    "favorites": [],
    "window_x": None,
    "window_y": None,
    "window_width": 900,
    "window_height": 48,
    "window_auto_fit": True,
    "opacity": 0.97,
    "refresh_interval_ms": 1000,
    "startup_enabled": False,
    "window_visible": True,
    "data_mode": "live",
    "font_size": 100,
    "spacing": 100,
    "padding": 100,
    "always_on_top": True,
    "click_through": False,
    "socket_path": "/run/amo-monitor/monitor.sock",
    "http_url": "",
    "api_key": "",
}


def config_root() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / APP_DIR_NAME


def autostart_dir() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "autostart"


class SettingsStore:
    """Loads, validates and atomically saves the JSON settings file."""

    def __init__(self, path: Path | None = None, main_script: Path | None = None) -> None:
        self.path = Path(path) if path else config_root() / SETTINGS_FILENAME
        self.main_script = Path(main_script) if main_script else Path(__file__).resolve().parent.parent / "main.py"
        self.data: Dict[str, Any] = copy.deepcopy(DEFAULTS)

    # ---- load/save ------------------------------------------------------
    def load(self) -> Dict[str, Any]:
        merged = copy.deepcopy(DEFAULTS)
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key, default in DEFAULTS.items():
                    if key not in raw:
                        continue
                    val = raw[key]
                    if isinstance(default, dict) and isinstance(val, dict):
                        merged[key] = val
                    elif isinstance(default, list) and isinstance(val, list):
                        merged[key] = val
                    elif default is None:
                        merged[key] = val if (val is None or isinstance(val, (int, float))) else default
                    elif isinstance(default, bool):
                        merged[key] = bool(val)
                    elif isinstance(default, int) and isinstance(val, (int, float)) and not isinstance(val, bool):
                        merged[key] = int(val)
                    elif isinstance(default, float) and isinstance(val, (int, float)) and not isinstance(val, bool):
                        merged[key] = float(val)
                    elif isinstance(default, str) and isinstance(val, str):
                        merged[key] = val
        except (OSError, ValueError, TypeError):
            pass
        self.data = self._sanitize(merged)
        return self.data

    def save(self) -> None:
        self.data = self._sanitize(self.data)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self.data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            os.replace(tmp, self.path)
        except OSError:
            pass

    def _sanitize(self, d: Dict[str, Any]) -> Dict[str, Any]:
        out = copy.deepcopy(DEFAULTS)
        out.update({k: d[k] for k in DEFAULTS if k in d})
        # selected theme/layout validated elsewhere; keep strings here
        out["selected_theme"] = str(out.get("selected_theme") or DEFAULTS["selected_theme"])
        out["selected_layout"] = str(out.get("selected_layout") or DEFAULTS["selected_layout"])
        names = out.get("custom_names")
        clean_names: Dict[str, str] = {}
        if isinstance(names, dict):
            for k, v in names.items():
                if isinstance(k, str) and isinstance(v, str):
                    v = v.strip()
                    if v:
                        clean_names[k] = v[:48]
        out["custom_names"] = clean_names
        favs = out.get("favorites")
        seen = set()
        clean_favs = []
        if isinstance(favs, list):
            for v in favs:
                if isinstance(v, str) and v not in seen:
                    seen.add(v)
                    clean_favs.append(v)
        out["favorites"] = clean_favs
        for key in ("window_x", "window_y"):
            v = out.get(key)
            out[key] = int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        for key, lo, hi in (("window_width", 180, 4000), ("window_height", 24, 3000)):
            try:
                out[key] = max(lo, min(hi, int(out.get(key, DEFAULTS[key]))))
            except (TypeError, ValueError):
                out[key] = DEFAULTS[key]
        for key, lo, hi in (("font_size", 70, 180), ("spacing", 50, 200), ("padding", 50, 200)):
            try:
                out[key] = max(lo, min(hi, int(out.get(key, DEFAULTS[key]))))
            except (TypeError, ValueError):
                out[key] = DEFAULTS[key]
        try:
            out["opacity"] = max(0.15, min(1.0, float(out.get("opacity", DEFAULTS["opacity"]))))
        except (TypeError, ValueError):
            out["opacity"] = DEFAULTS["opacity"]
        try:
            out["refresh_interval_ms"] = max(250, min(60000, int(out.get("refresh_interval_ms", 1000))))
        except (TypeError, ValueError):
            out["refresh_interval_ms"] = 1000
        out["startup_enabled"] = bool(out.get("startup_enabled", False))
        out["window_visible"] = bool(out.get("window_visible", True))
        out["data_mode"] = out.get("data_mode") if out.get("data_mode") in ("preview", "live") else DEFAULTS["data_mode"]
        out["window_auto_fit"] = bool(out.get("window_auto_fit", True))
        out["always_on_top"] = bool(out.get("always_on_top", True))
        out["click_through"] = bool(out.get("click_through", False))
        for key in ("socket_path", "http_url", "api_key"):
            val = out.get(key)
            out[key] = val.strip() if isinstance(val, str) else DEFAULTS[key]
        out["version"] = 1
        return out

    # ---- convenient accessors ------------------------------------------
    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value: Any, save: bool = True) -> None:
        self.data[key] = value
        if save:
            self.save()

    # ---- custom names ---------------------------------------------------
    def custom_name(self, entry_id: str, fallback: str = "") -> str:
        return self.data.get("custom_names", {}).get(entry_id, fallback)

    def set_custom_name(self, entry_id: str, name: str) -> None:
        names = self.data.setdefault("custom_names", {})
        clean = (name or "").strip()[:48]
        if clean:
            names[entry_id] = clean
        else:
            names.pop(entry_id, None)
        self.save()

    def reset_custom_name(self, entry_id: str) -> None:
        self.data.setdefault("custom_names", {}).pop(entry_id, None)
        self.save()

    def reset_all_custom_names(self) -> None:
        self.data["custom_names"] = {}
        self.save()

    # ---- favorites ------------------------------------------------------
    def is_favorite(self, entry_id: str) -> bool:
        return entry_id in self.data.get("favorites", [])

    def toggle_favorite(self, entry_id: str) -> bool:
        favs = self.data.setdefault("favorites", [])
        if entry_id in favs:
            favs.remove(entry_id)
            state = False
        else:
            favs.append(entry_id)
            state = True
        self.save()
        return state

    # ---- startup on login ----------------------------------------------
    @property
    def autostart_path(self) -> Path:
        return autostart_dir() / AUTOSTART_FILENAME

    def startup_entry_exists(self) -> bool:
        return self.autostart_path.exists()

    def apply_startup(self, enabled: bool) -> None:
        """Create or remove the XDG autostart .desktop file."""
        self.data["startup_enabled"] = bool(enabled)
        path = self.autostart_path
        try:
            if enabled:
                path.parent.mkdir(parents=True, exist_ok=True)
                if getattr(sys, "frozen", False):
                    # One-file executable: relaunch the binary itself.
                    exec_line = f'"{os.path.abspath(sys.executable)}"'
                else:
                    exec_line = f'"{os.path.abspath(sys.executable)}" "{self.main_script}"'
                content = (
                    "[Desktop Entry]\n"
                    "Type=Application\n"
                    "Name=AMO Monitor Widget\n"
                    "Comment=Native Linux system monitor widget\n"
                    f"Exec={exec_line}\n"
                    "Terminal=false\n"
                    "X-GNOME-Autostart-enabled=true\n"
                )
                path.write_text(content, encoding="utf-8")
                try:
                    os.chmod(path, 0o755)
                except OSError:
                    pass
            elif path.exists():
                path.unlink()
        except OSError:
            self.data["startup_enabled"] = False
        self.save()
