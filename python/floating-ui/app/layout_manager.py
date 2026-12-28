"""Layout manager: the 67 structural entries and 20 theme entries (87 total)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

from designs.layout_lab import LAYOUT_LAB
from designs.original_layouts import ORIGINAL_LAYOUTS
from designs.themes import THEMES
from designs.ticker_styles import TICKER_STYLES

FAMILY_ORDER = ["themes", "original", "layout-lab", "ticker-strip"]
FAMILY_LABELS = {
    "all": "All designs",
    "themes": "Themes",
    "original": "Original Layouts",
    "layout-lab": "Layout Lab",
    "ticker-strip": "Ticker Strip",
    "favorites": "Favorites",
}


@dataclass(frozen=True)
class DesignEntry:
    id: str
    name: str
    description: str
    family: str
    family_label: str
    kind: str  # "theme" | "layout" | "ticker"
    render: str  # palette theme name or layout renderer key
    inline: bool = False
    narrow: bool = False
    variant: Optional[str] = None
    palette_id: Optional[str] = None


def _to_entry(d: dict) -> DesignEntry:
    return DesignEntry(
        id=d["id"],
        name=d["name"],
        description=d.get("description", ""),
        family=d["family"],
        family_label=d["family_label"],
        kind=d["kind"],
        render=d.get("render", d["id"]),
        inline=bool(d.get("inline", False)),
        narrow=bool(d.get("narrow", False)),
        variant=d.get("variant"),
        palette_id=d.get("palette_id"),
    )


class LayoutManager:
    """Complete, fixed catalogue of the 87 named designs."""

    def __init__(self) -> None:
        self.theme_entries: List[DesignEntry] = [
            DesignEntry(
                id=t["id"], name=t["name"], description=t.get("description", ""),
                family="themes", family_label="Themes", kind="theme", render="theme",
            )
            for t in THEMES
        ]
        self.original_entries: List[DesignEntry] = [_to_entry(d) for d in ORIGINAL_LAYOUTS]
        self.lab_entries: List[DesignEntry] = [_to_entry(d) for d in LAYOUT_LAB]
        self.ticker_entries: List[DesignEntry] = [_to_entry(d) for d in TICKER_STYLES]
        self.layout_entries: List[DesignEntry] = (
            self.original_entries + self.lab_entries + self.ticker_entries
        )
        self.all_entries: List[DesignEntry] = self.theme_entries + self.layout_entries

        self.by_id: Dict[str, DesignEntry] = {e.id: e for e in self.all_entries}
        assert len(self.by_id) == len(self.all_entries), "duplicate design ids"
        self.theme_entry_by_palette: Dict[str, DesignEntry] = {
            e.id: e for e in self.theme_entries
        }
        self.default_theme = "graphite"
        self.default_layout = "classic-ticker"

    # ---- lookups --------------------------------------------------------
    def entry(self, entry_id: str) -> Optional[DesignEntry]:
        return self.by_id.get(entry_id)

    def require_entry(self, entry_id: str) -> DesignEntry:
        e = self.by_id.get(entry_id)
        if e is None:
            raise KeyError(f"unknown design entry: {entry_id}")
        return e

    def layout(self, layout_id: str) -> DesignEntry:
        e = self.by_id.get(layout_id)
        if e is None or e.kind == "theme":
            e = self.require_entry(self.default_layout)
        return e

    def theme_entry(self, palette_id: str) -> Optional[DesignEntry]:
        return self.theme_entry_by_palette.get(palette_id)

    def entries_for_family(self, family: str) -> List[DesignEntry]:
        if family == "themes":
            return list(self.theme_entries)
        if family == "original":
            return list(self.original_entries)
        if family == "layout-lab":
            return list(self.lab_entries)
        if family == "ticker-strip":
            return list(self.ticker_entries)
        return list(self.all_entries)

    def family_counts(self) -> List[Tuple[str, str, int]]:
        return [
            ("all", FAMILY_LABELS["all"], len(self.all_entries)),
            ("themes", FAMILY_LABELS["themes"], len(self.theme_entries)),
            ("original", FAMILY_LABELS["original"], len(self.original_entries)),
            ("layout-lab", FAMILY_LABELS["layout-lab"], len(self.lab_entries)),
            ("ticker-strip", FAMILY_LABELS["ticker-strip"], len(self.ticker_entries)),
        ]

    def filter_entries(self, family: str = "all", query: str = "",
                       favorites: Optional[Iterable[str]] = None,
                       custom_names: Optional[Dict[str, str]] = None) -> List[DesignEntry]:
        favs = set(favorites or [])
        names = custom_names or {}
        q = (query or "").strip().casefold()
        out: List[DesignEntry] = []
        for e in self.entries_for_family(family if family in FAMILY_ORDER else "all"):
            if family == "favorites" and e.id not in favs:
                continue
            if q:
                hay = " ".join([
                    e.id, e.name, e.description, e.family_label,
                    names.get(e.id, ""), e.variant or "",
                ]).casefold()
                if not all(tok in hay for tok in q.split()):
                    continue
            out.append(e)
        return out

    # ---- sizing hints ---------------------------------------------------
    @staticmethod
    def preferred_size(entry: DesignEntry) -> Tuple[int, int]:
        if entry.kind == "theme":
            return (720, 320)
        if entry.inline:
            variant = entry.variant or ""
            if entry.kind == "ticker" and variant in ("ultra-compact", "compact-status", "only"):
                return (920, 54)
            if entry.kind == "ticker" and variant in ("large", "wide"):
                return (1040, 92)
            return (920, 74)
        if entry.narrow:
            return (420, 320)
        return (720, 330)
