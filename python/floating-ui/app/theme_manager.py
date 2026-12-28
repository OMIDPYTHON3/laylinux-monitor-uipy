"""Theme manager: palettes and typography, independent of layout structure."""

from __future__ import annotations

from typing import Dict, List, Optional

from PySide6.QtGui import QFont, QFontDatabase

from designs.themes import ALL_PALETTES_BY_ID, THEMES, THEMES_BY_ID, TICKER_PALETTES, TICKER_PALETTES_BY_ID

SANS_FALLBACKS = [
    "Inter", "Cantarell", "Open Sans", "Noto Sans", "DejaVu Sans", "Liberation Sans",
    "Ubuntu", "Segoe UI", "Sans Serif",
]
MONO_FALLBACKS = [
    "JetBrains Mono", "Cascadia Code", "DejaVu Sans Mono", "Liberation Mono",
    "Noto Sans Mono", "Ubuntu Mono", "monospace", "Monospace",
]


class ThemeManager:
    """Read-only registry of the 20 themes plus 8 ticker palette variations."""

    def __init__(self) -> None:
        self.themes = THEMES
        self.ticker_palettes = TICKER_PALETTES
        # Public palette records flatten the colour dictionary and keep metadata.
        self.by_id: Dict[str, dict] = {}
        for t in list(THEMES) + list(TICKER_PALETTES):
            rec = dict(t["palette"])
            rec["id"] = t["id"]
            rec["name"] = t["name"]
            rec["description"] = t.get("description", "")
            rec["font"] = t.get("font", "sans")
            self.by_id[t["id"]] = rec
        self.default_theme = "graphite"
        self._font_cache: Dict[tuple, QFont] = {}
        self._mono_family = self._first_available(MONO_FALLBACKS)
        self._sans_family = self._first_available(SANS_FALLBACKS)

    @staticmethod
    def _first_available(families: List[str]) -> Optional[str]:
        try:
            available = set(QFontDatabase.families())
        except Exception:
            return None
        for name in families:
            if name in available:
                return name
        return None

    # ---- palettes -------------------------------------------------------
    def has(self, palette_id: str) -> bool:
        return palette_id in self.by_id

    def palette(self, palette_id: Optional[str]) -> dict:
        return self.by_id.get(palette_id or "", self.by_id[self.default_theme])

    def name(self, palette_id: Optional[str]) -> str:
        entry = self.by_id.get(palette_id or "")
        return entry["name"] if entry else "Graphite"

    def is_special(self, palette_id: Optional[str]) -> bool:
        return palette_id in TICKER_PALETTES_BY_ID

    def font_mode(self, palette_id: Optional[str]) -> str:
        entry = self.by_id.get(palette_id or "")
        return entry.get("font", "sans") if entry else "sans"

    # ---- typography -----------------------------------------------------
    def ui_font_family(self) -> str:
        return self._sans_family or "Sans Serif"

    def mono_font_family(self) -> str:
        return self._mono_family or "DejaVu Sans Mono"

    def font(self, palette_id: Optional[str], pixel_size: float, weight: int = 500,
             mono: bool = False) -> QFont:
        """Return a QFont for the active theme, honouring its typography role."""
        use_mono = mono or self.font_mode(palette_id) == "mono"
        px = max(6, int(round(pixel_size)))
        key = (use_mono, px, int(weight))
        cached = self._font_cache.get(key)
        if cached is not None:
            return QFont(cached)
        f = QFont()
        if use_mono:
            families = ([self._mono_family] if self._mono_family else []) + MONO_FALLBACKS
        else:
            families = ([self._sans_family] if self._sans_family else []) + SANS_FALLBACKS
        # De-duplicate while preserving priority.
        seen = set()
        ordered = []
        for fam in families:
            if fam and fam not in seen:
                seen.add(fam)
                ordered.append(fam)
        f.setFamilies(ordered)
        f.setPixelSize(px)
        try:
            f.setWeight(QFont.Weight(int(weight)))
        except Exception:
            f.setWeight(QFont.Weight.Medium)
        f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        self._font_cache[key] = QFont(f)
        return f
