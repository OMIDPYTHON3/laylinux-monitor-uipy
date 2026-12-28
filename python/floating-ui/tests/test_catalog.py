"""Catalog integrity: exact 87 entries, names, order, themes, layouts, tickers."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from helpers import ROOT, get_app

THEME_NAMES = [
    "Obsidian", "Midnight Blue", "Graphite", "Catppuccin", "Nord", "Dracula", "Matrix",
    "Amber", "Crimson", "Ocean", "Violet", "Paper Dark", "Slate", "Cyber", "Forest", "Ice",
    "Minimal Mono", "Rose Gold", "Solarized", "Compact Neon",
]
ORIGINAL_NAMES = [
    "One-Line", "Ultra Compact", "Big Readout", "Horizontal", "Vertical Stack",
    "Card Split", "Terminal", "Side Rail", "Meter Focus", "Flat Minimal",
]
LAB_NAMES = [
    "Hero Split", "Inline Rail", "Vertical Compact", "Soft Cards", "Dual Gauges",
    "Accent Rails", "Big Number", "Iconless Tiles", "Right Readout", "Split Columns",
    "Load Bars", "Stacked Rows", "Ticker Strip", "Glass Panels", "Activity Lines",
    "Oversized", "Terminal View", "Four Stats", "Top Accent", "Side Metrics",
    "Split Number", "Mini Blocks", "Horizontal Rows", "Ring Focus", "Memory First",
    "Double Cards", "Centered", "Grid Data", "Offset", "Outline Pills", "Bold Contrast",
    "Corner Detail", "Reverse Stack", "Flat Lines", "Micro Panel", "Sharp Blocks",
]
TICKER_NAMES = [
    "Classic Ticker", "Pure Inline", "Wide Spacing", "Ultra Compact", "Large Readout",
    "Soft Capsules", "Underlined Ticker", "Centered Strip", "Minimal Flat",
    "Soft Dark Panel", "Subtle Glow", "Compact Status", "Ticker Only",
    "Monochrome Dark", "Deep Cyan", "Midnight Purple", "Forest Dark", "Amber Night",
    "Rose Graphite", "Nord Night", "Dracula Night",
]
TICKER_PALETTE_MAP = {
    "monochrome-dark": "ticker-monochrome-dark",
    "deep-cyan": "ticker-deep-cyan",
    "midnight-purple": "ticker-midnight-purple",
    "forest-dark": "ticker-forest-dark",
    "amber-night": "ticker-amber-night",
    "rose-graphite": "ticker-rose-graphite",
    "nord-night": "ticker-nord-night",
    "dracula-night": "ticker-dracula-night",
}


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = get_app()
        from app.layout_manager import LayoutManager
        from app.theme_manager import ThemeManager
        from app.renderer import DesignRenderer
        cls.tm = ThemeManager()
        cls.lm = LayoutManager()
        cls.renderer = DesignRenderer(cls.tm, cls.lm)

    # ---- counts and order -------------------------------------------------
    def test_total_is_exactly_87_with_no_curated_pairs(self):
        self.assertEqual(len(self.lm.all_entries), 87)
        self.assertEqual(len(self.lm.layout_entries), 67)
        self.assertEqual(len(self.lm.theme_entries), 20)
        families = [e.family for e in self.lm.all_entries]
        self.assertEqual(families.count("themes"), 20)
        self.assertEqual(families.count("original"), 10)
        self.assertEqual(families.count("layout-lab"), 36)
        self.assertEqual(families.count("ticker-strip"), 21)
        for e in self.lm.all_entries:
            self.assertNotIn("curated", e.id.lower())
            self.assertNotIn("pair", e.id.lower())
            self.assertNotIn("Curated", e.family_label)
        self.assertEqual(len({e.id for e in self.lm.all_entries}), 87)

    def test_theme_names_and_order(self):
        self.assertEqual([e.name for e in self.lm.theme_entries], THEME_NAMES)
        self.assertEqual([t["name"] for t in self.tm.themes], THEME_NAMES)
        for e in self.lm.theme_entries:
            self.assertEqual(e.kind, "theme")
            self.assertEqual(e.family, "themes")
            self.assertTrue(self.tm.has(e.id))

    def test_original_layout_names_and_order(self):
        self.assertEqual([e.name for e in self.lm.original_entries], ORIGINAL_NAMES)
        for e in self.lm.original_entries:
            self.assertEqual(e.kind, "layout")
            self.assertEqual(e.family, "original")
            self.assertTrue(e.description)

    def test_layout_lab_names_and_order(self):
        self.assertEqual([e.name for e in self.lm.lab_entries], LAB_NAMES)
        for e in self.lm.lab_entries:
            self.assertEqual(e.kind, "layout")
            self.assertEqual(e.family, "layout-lab")
            self.assertTrue(e.description)

    def test_ticker_names_and_order(self):
        self.assertEqual([e.name for e in self.lm.ticker_entries], TICKER_NAMES)
        for e in self.lm.ticker_entries:
            self.assertEqual(e.kind, "ticker")
            self.assertEqual(e.family, "ticker-strip")
            self.assertTrue(e.render == "ticker")
            self.assertTrue(e.inline)

    def test_all_entries_sequence_is_groups_in_order(self):
        ids = [e.id for e in self.lm.all_entries]
        self.assertEqual(ids[:20], [e.id for e in self.lm.theme_entries])
        self.assertEqual(ids[20:30], [e.id for e in self.lm.original_entries])
        self.assertEqual(ids[30:66], [e.id for e in self.lm.lab_entries])
        self.assertEqual(ids[66:], [e.id for e in self.lm.ticker_entries])
        # "Ultra Compact" and "Ticker Strip" appear in multiple families with unique ids.
        self.assertIn("ultra-compact", ids)
        self.assertIn("ticker-ultra-compact", ids)
        self.assertIn("ticker-strip-lab", ids)
        self.assertIn("classic-ticker", ids)

    # ---- themes -----------------------------------------------------------
    def test_20_themes_have_valid_palettes(self):
        self.assertEqual(len(self.tm.themes), 20)
        self.assertEqual(len(self.tm.by_id), 28)
        hex_re = re.compile(r"^#[0-9a-fA-F]{6}$")
        required = ["bg", "bg2", "surface", "surface2", "border", "text", "muted",
                    "accent", "accent2", "good", "cpu", "gpu", "ram", "swap", "net", "disk", "power"]
        for t in self.tm.themes:
            pal = self.tm.palette(t["id"])
            for key in required:
                self.assertIn(key, pal, f"{t['id']} missing {key}")
                self.assertRegex(pal[key], hex_re, f"{t['id']}.{key}")
            self.assertIn(pal["font"], ("sans", "mono"))
            self.assertEqual(self.tm.name(t["id"]), t["name"])
            self.assertFalse(self.tm.is_special(t["id"]))
        # A few known palettes from the handoff.
        self.assertEqual(self.tm.palette("obsidian")["bg"], "#090a0d")
        self.assertEqual(self.tm.palette("nord")["bg"], "#242933")
        self.assertEqual(self.tm.palette("graphite")["bg"], "#101215")
        self.assertEqual(self.tm.font_mode("matrix"), "mono")
        self.assertEqual(self.tm.font_mode("nord"), "sans")
        self.assertEqual(self.lm.default_theme, "graphite")

    def test_ticker_palette_variations_are_separate_from_the_20_themes(self):
        self.assertEqual(len(self.tm.ticker_palettes), 8)
        names = [p["name"] for p in self.tm.ticker_palettes]
        self.assertEqual(names, ["Monochrome Dark", "Deep Cyan", "Midnight Purple", "Forest Dark",
                                 "Amber Night", "Rose Graphite", "Nord Night", "Dracula Night"])
        theme_ids = {t["id"] for t in self.tm.themes}
        for p in self.tm.ticker_palettes:
            self.assertNotIn(p["id"], theme_ids)
            self.assertTrue(self.tm.is_special(p["id"]))
            self.assertTrue(self.tm.has(p["id"]))
            self.assertRegex(self.tm.palette(p["id"])["bg"], r"^#[0-9a-fA-F]{6}$")
        for e in self.lm.ticker_entries:
            if e.id in TICKER_PALETTE_MAP:
                self.assertEqual(e.palette_id, TICKER_PALETTE_MAP[e.id])
            else:
                self.assertIsNone(e.palette_id)
        self.assertEqual(sum(1 for e in self.lm.ticker_entries if e.palette_id), 8)

    # ---- layouts / tickers -------------------------------------------------
    def test_67_layouts_and_inline_classification(self):
        self.assertEqual(len(self.lm.layout_entries), 67)
        inline = [e for e in self.lm.layout_entries if e.inline]
        self.assertEqual(len(inline), 25)
        self.assertEqual({e.id for e in inline if e.kind != "ticker"},
                         {"one-line", "ultra-compact", "inline-rail", "ticker-strip-lab"})
        self.assertEqual(sum(1 for e in inline if e.kind == "ticker"), 21)
        # All ticker styles are genuine single-line designs.
        for e in self.lm.ticker_entries:
            self.assertTrue(e.inline)
            self.assertEqual(e.kind, "ticker")
        self.assertEqual(self.lm.default_layout, "classic-ticker")
        self.assertEqual(self.lm.require_entry(self.lm.default_layout).name, "Classic Ticker")
        # Narrow hint only for Micro Panel.
        narrow = [e.id for e in self.lm.layout_entries if e.narrow]
        self.assertEqual(narrow, ["micro-panel"])

    def test_renderer_coverage_for_all_67_layouts(self):
        funcs, inline = self.renderer.validate()
        self.assertEqual(funcs, 42)
        self.assertEqual(inline, 25)
        self.assertEqual(funcs + inline, 67)
        for e in self.lm.layout_entries:
            if not e.inline:
                self.assertIn(e.render, self.renderer.layouts, e.id)
        self.assertEqual(len(self.renderer.layouts), 42)

    # ---- lookups / filtering ------------------------------------------------
    def test_theme_and_layout_lookups_are_independent(self):
        for i, th in enumerate(self.lm.theme_entries):
            for j, lay in enumerate(self.lm.layout_entries):
                if (i * 67 + j) % 13 != 0:
                    continue
                # resolve() combines any palette theme with any layout id
                layout, palette = self.renderer.resolve(lay, layout_entry=lay)
                self.assertEqual(layout.id, lay.id)
                self.assertEqual(palette, lay.id)
        # layout() falls back safely; theme entries never render as a layout
        self.assertEqual(self.lm.layout("not-a-layout").id, "classic-ticker")
        self.assertEqual(self.lm.layout("nord").id, "classic-ticker")
        self.assertEqual(self.lm.layout("hero-split").id, "hero-split")
        self.assertEqual(self.lm.require_entry("hero-split").name, "Hero Split")
        with self.assertRaises(KeyError):
            self.lm.require_entry("nope")

    def test_filter_by_family_search_favorites_and_custom_names(self):
        lm = self.lm
        self.assertEqual(len(lm.filter_entries("all")), 87)
        self.assertEqual([e.name for e in lm.filter_entries("themes")], THEME_NAMES)
        self.assertEqual([e.name for e in lm.filter_entries("original")], ORIGINAL_NAMES)
        self.assertEqual([e.name for e in lm.filter_entries("layout-lab")], LAB_NAMES)
        self.assertEqual([e.name for e in lm.filter_entries("ticker-strip")], TICKER_NAMES)
        # family counts used by the gallery combo
        counts = lm.family_counts()
        self.assertEqual([(k, n) for k, _l, n in counts],
                         [("all", 87), ("themes", 20), ("original", 10), ("layout-lab", 36), ("ticker-strip", 21)])
        # search
        # "terminal" matches Terminal and Terminal View by name; Matrix also
        # mentions "terminal" in its description, which search intentionally covers.
        self.assertEqual([e.id for e in lm.filter_entries("all", "terminal")],
                         ["matrix", "terminal", "terminal-view"])
        self.assertEqual([e.id for e in lm.filter_entries("all", "dracula")],
                         ["dracula", "dracula-night"])
        # "night" also matches Midnight Purple by id/name substring.
        self.assertEqual([e.id for e in lm.filter_entries("ticker-strip", "night")],
                         ["midnight-purple", "amber-night", "nord-night", "dracula-night"])
        self.assertEqual(lm.filter_entries("all", "zzz-no-match"), [])
        # multi-token search
        ids = [e.id for e in lm.filter_entries("original", "big readout")]
        self.assertEqual(ids, ["big-readout"])
        self.assertEqual(lm.filter_entries("layout-lab", "big readout"), [])
        # favorites
        favs = {"hero-split", "nord", "classic-ticker"}
        self.assertEqual([e.id for e in lm.filter_entries("favorites", favorites=favs)],
                         ["nord", "hero-split", "classic-ticker"])
        self.assertEqual([e.id for e in lm.filter_entries("favorites", "ticker", favorites=favs)],
                         ["classic-ticker"])
        self.assertEqual(lm.filter_entries("favorites", favorites=set()), [])
        # custom names are searchable and never replace original names
        renamed = {"hero-split": "Desk Rig Alpha"}
        self.assertEqual([e.id for e in lm.filter_entries("all", "desk rig", custom_names=renamed)],
                         ["hero-split"])
        self.assertEqual(lm.require_entry("hero-split").name, "Hero Split")
        self.assertEqual(lm.filter_entries("themes", "desk rig", custom_names=renamed), [])

    def test_preferred_sizes_are_sensible(self):
        for e in self.lm.layout_entries:
            w, h = self.lm.preferred_size(e)
            if e.inline:
                self.assertGreaterEqual(w, 800)
                self.assertLessEqual(h, 100)
            elif e.narrow:
                self.assertLessEqual(w, 460)
                self.assertGreaterEqual(h, 280)
            else:
                self.assertGreaterEqual(w, 680)
                self.assertGreaterEqual(h, 300)

    # ---- native-only guard --------------------------------------------------
    def test_sources_are_native_qt_only(self):
        files = [ROOT / "main.py"] + sorted((ROOT / "app").rglob("*.py")) + \
                sorted((ROOT / "designs").rglob("*.py"))
        forbidden = ["QtWebEngine", "QWebEngine", "QtWebView", "QWebView", "WebView", "electron",
                     "playwright", "selenium", "Flask", "aiohttp", "fastapi", "http.server",
                     "requests.get", "subprocess.Popen", "node_modules"]
        for f in files:
            src = f.read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, src, f"{token} found in {f.relative_to(ROOT)}")
        # Only QtCore/QtGui/QtWidgets imports from PySide6 in application code.
        import_re = re.compile(r"^\s*(?:from|import)\s+PySide6\.([A-Za-z0-9_]+)", re.M)
        for f in files:
            for mod in import_re.findall(f.read_text(encoding="utf-8")):
                self.assertIn(mod, {"QtCore", "QtGui", "QtWidgets"}, f"{f.relative_to(ROOT)} imports {mod}")
        # HTML markup is not part of any native widget source (QSS strings are).
        for f in [ROOT / "main.py"] + sorted((ROOT / "app").rglob("*.py")):
            src = f.read_text(encoding="utf-8")
            self.assertNotRegex(src, r"<html|<div|<span|<canvas|document\.|innerHTML", str(f))
        req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("PySide6", req)
        for bad in ("flask", "django", "electron", "playwright", "pywebview"):
            self.assertNotIn(bad, req.lower())


if __name__ == "__main__":
    unittest.main()
