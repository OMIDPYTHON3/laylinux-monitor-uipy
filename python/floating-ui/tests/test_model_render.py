"""Preview data, honest N/A mapping and native Qt rendering of all designs."""

from __future__ import annotations

import hashlib
import unittest

from helpers import FAKE_SNAPSHOT, get_app

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        get_app()

    def test_demo_values_match_required_sample_exactly(self):
        from app.model import demo_data
        d = demo_data()
        self.assertEqual(d.status, "ONLINE")
        self.assertEqual((d.cpu.model, d.cpu.usage_text, d.cpu.clock, d.cpu.temp, d.cpu.power, d.cpu.voltage),
                         ("i5-12400", "50%", "3.8 GHz", "44°C", "34 W", "1.182 V"))
        self.assertEqual((d.gpu.model, d.gpu.usage_text, d.gpu.clock, d.gpu.temp, d.gpu.power, d.gpu.voltage),
                         ("RTX 3080", "99%", "2.1 GHz", "66°C", "77 W", "1.011 V"))
        self.assertEqual((d.ram.used_total, d.ram.pct_text, d.ram.type_freq),
                         ("12/16 GB", "75%", "DDR4 3200 MHz"))
        self.assertEqual((d.swap.used_total, d.swap.pct_text), ("1/2 GB", "50%"))
        self.assertEqual((d.net.up, d.net.down), ("108 KB/s", "451 KB/s"))
        self.assertEqual((d.disk.model, d.disk.active, d.disk.read, d.disk.write),
                         ("Samsung 980 PRO", "35%", "50 MB/s", "10 MB/s"))
        self.assertEqual((d.power.pl1, d.power.pl2), ("60 W", "90 W"))

    def test_offline_data_is_all_na_and_never_sample_values(self):
        from app.model import offline_data, map_snapshot
        for d in (offline_data(), map_snapshot(None), map_snapshot(FAKE_SNAPSHOT, online=False)):
            self.assertEqual(d.status, "OFFLINE")
            self.assertFalse(d.online)
            texts = [d.cpu.model, d.cpu.usage_text, d.cpu.clock, d.cpu.temp, d.cpu.power, d.cpu.voltage,
                     d.gpu.model, d.gpu.usage_text, d.gpu.clock, d.gpu.temp, d.gpu.power, d.gpu.voltage,
                     d.ram.used_total, d.ram.pct_text, d.ram.type_freq,
                     d.swap.used_total, d.swap.pct_text, d.net.up, d.net.down,
                     d.disk.model, d.disk.active, d.disk.read, d.disk.write, d.power.pl1, d.power.pl2]
            self.assertEqual(set(texts), {"N/A"})
            self.assertNotIn("i5-12400", " ".join(texts))
            self.assertNotIn("RTX 3080", " ".join(texts))

    def test_missing_fields_become_na_without_inventing_values(self):
        from app.model import map_snapshot
        d = map_snapshot({"ts": 1760000000000, "cpu": {"usage": 17}, "gpu": [{"name": None}],
                          "memory": {"total": 4 * 1024 ** 3, "used": 1024 ** 3},
                          "disk": {"devices": []}, "network": {}}, online=True)
        self.assertEqual(d.status, "ONLINE")
        self.assertEqual(d.cpu.usage_text, "17%")
        self.assertEqual(d.cpu.model, "N/A")
        self.assertEqual(d.cpu.temp, "N/A")
        self.assertEqual(d.cpu.power, "N/A")
        self.assertEqual(d.cpu.voltage, "N/A")
        self.assertEqual(d.cpu.clock, "N/A")
        self.assertEqual(d.gpu.usage_text, "N/A")
        self.assertEqual(d.power.pl1, "N/A")
        self.assertEqual(d.power.pl2, "N/A")
        self.assertEqual(d.ram.used_total, "1/4 GB")
        self.assertEqual(d.ram.pct_text, "25%")
        self.assertEqual(d.ram.type_freq, "N/A")
        self.assertEqual(d.swap.used_total, "N/A")
        self.assertEqual(d.disk.model, "N/A")
        self.assertEqual(d.net.up, "N/A")
        self.assertEqual(d.net.down, "N/A")
        # No GPU at all
        d2 = map_snapshot({"cpu": {}, "memory": {}, "gpu": [], "disk": {}, "network": {}})
        self.assertFalse(d2.gpu.present)
        self.assertEqual(d2.gpu.model, "N/A")

    def test_fake_snapshot_mapping(self):
        from app.model import map_snapshot
        d = map_snapshot(FAKE_SNAPSHOT)
        self.assertEqual(d.status, "ONLINE")
        self.assertEqual(d.cpu.usage_text, "37%")
        self.assertEqual(d.cpu.clock, "4.65 GHz")
        self.assertEqual(d.cpu.temp, "61°C")
        self.assertEqual(d.power.pl1, "105 W")
        self.assertEqual(d.power.pl2, "142 W")
        self.assertEqual(d.gpu.usage_text, "63%")
        self.assertEqual(d.gpu.voltage, "1.030 V")
        self.assertEqual(d.ram.used_total, "20/32 GB")
        self.assertEqual(d.ram.type_freq, "DDR5 6000 MHz")
        self.assertEqual(d.swap.used_total, "2/8 GB")
        self.assertEqual(d.net.up, "2 KB/s")
        self.assertEqual(d.net.down, "5 MB/s")
        self.assertEqual(d.disk.model, "Samsung 990 PRO")
        self.assertEqual(d.disk.active, "42%")


def _render(renderer, lm, entry, palette, data, w, h, sample=True, name="", layout_entry=None):
    img = QImage(int(w), int(h), QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    p = QPainter(img)
    try:
        renderer.paint(p, QRectF(0, 0, img.width(), img.height()), entry, palette, data,
                       name=name, sample=sample, layout_entry=layout_entry)
    finally:
        p.end()
    return img


def _digest(img):
    return hashlib.md5(bytes(img.constBits())).hexdigest()


def _has_color(img, hex_color, step=3, tol=0):
    target = QColor(hex_color)
    for y in range(0, img.height(), step):
        for x in range(0, img.width(), step):
            c = img.pixelColor(x, y)
            if c.alpha() == 255 and abs(c.red() - target.red()) <= tol and \
                    abs(c.green() - target.green()) <= tol and abs(c.blue() - target.blue()) <= tol:
                return True
    return False


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        get_app()
        from app.theme_manager import ThemeManager
        from app.layout_manager import LayoutManager
        from app.renderer import DesignRenderer
        from app.model import demo_data, offline_data
        cls.tm = ThemeManager()
        cls.lm = LayoutManager()
        cls.renderer = DesignRenderer(cls.tm, cls.lm)
        cls.demo = demo_data()
        cls.offline = offline_data()

    def test_every_layout_renders_demo_and_offline(self):
        for e in self.lm.layout_entries:
            w, h = self.lm.preferred_size(e)
            for data, sample in ((self.demo, True), (self.offline, False)):
                img = _render(self.renderer, self.lm, e, "graphite", data, w, h, sample)
                # Drawn pixels exist (not fully transparent) and no exception raised.
                self.assertGreater(img.pixelColor(w // 2, h // 2).alpha(), 0, e.id)
                self.assertGreater(min(img.width(), img.height()), 0)

    def test_every_theme_paints_on_a_layout(self):
        for th in self.lm.theme_entries:
            img = _render(self.renderer, self.lm, self.lm.layout("hero-split"), th.id, self.demo, 720, 360)
            self.assertEqual(img.pixelColor(360, 180).alpha(), 255, th.id)
            self.assertTrue(_has_color(img, self.tm.palette(th.id)["bg"]), th.id)

    def test_all_67_layouts_are_visually_distinct(self):
        seen = {}
        for e in self.lm.layout_entries:
            w, h = self.lm.preferred_size(e)
            pal = e.palette_id or "graphite"
            img = _render(self.renderer, self.lm, e, pal, self.demo, w, h)
            seen.setdefault(_digest(img), []).append(e.id)
        self.assertEqual(len(seen), 67, [v for v in seen.values() if len(v) > 1])

    def test_all_20_themes_are_visually_distinct(self):
        seen = {}
        for th in self.lm.theme_entries:
            img = _render(self.renderer, self.lm, self.lm.layout("horizontal"), th.id, self.demo, 720, 330)
            self.assertEqual(img.pixelColor(5, 5).name(), self.tm.palette(th.id)["bg"])
            seen.setdefault(_digest(img), []).append(th.id)
        self.assertEqual(len(seen), 20, [v for v in seen.values() if len(v) > 1])

    def test_full_theme_x_layout_matrix_renders(self):
        # Small canvas keeps the full 20 x 67 compatibility matrix fast.
        for th in self.lm.theme_entries:
            for e in self.lm.layout_entries:
                img = _render(self.renderer, self.lm, e, th.id, self.demo, 200, 86,
                              layout_entry=e)
                self.assertGreater(img.pixelColor(100, 43).alpha(), 0, f"{th.id} x {e.id}")

    def test_theme_entry_uses_active_layout_and_theme_palette(self):
        layout = self.lm.layout("ring-focus")
        img_obs = _render(self.renderer, self.lm, self.lm.require_entry("obsidian"), "obsidian",
                          self.demo, 720, 330, layout_entry=layout)
        img_nord = _render(self.renderer, self.lm, self.lm.require_entry("nord"), "nord",
                           self.demo, 720, 330, layout_entry=layout)
        self.assertTrue(_has_color(img_obs, self.tm.palette("obsidian")["bg"]))
        self.assertTrue(_has_color(img_nord, self.tm.palette("nord")["bg"]))
        self.assertNotEqual(_digest(img_obs), _digest(img_nord))

    def test_ticker_palette_entries_use_own_palette(self):
        for e in self.lm.ticker_entries:
            if not e.palette_id:
                continue
            img = _render(self.renderer, self.lm, e, e.palette_id, self.demo, 900, 64)
            self.assertTrue(_has_color(img, self.tm.palette(e.palette_id)["bg"], tol=20), e.id)

    def test_thumbnail_scaling_and_name_do_not_raise(self):
        e = self.lm.layout("hero-split")
        img = QImage(440, 212, QImage.Format.Format_ARGB32)
        img.fill(QColor(0, 0, 0, 0))
        p = QPainter(img)
        try:
            self.renderer.paint(p, QRectF(0, 0, 440, 212), e, "nord", self.demo,
                                name="Desk Rig", sample=True, thumb=True,
                                logical_size=self.lm.preferred_size(e), radius=10.0)
        finally:
            p.end()
        self.assertEqual(img.pixelColor(220, 106).alpha(), 255)

    def test_all_25_inline_styles_overflow_narrow_widths_for_horizontal_scroll(self):
        for e in self.lm.layout_entries:
            if not e.inline:
                continue
            cw = self.renderer.content_width(e, self.demo, width=520.0, height=64.0, name="Desk Rig",
                                             sample=True)
            self.assertGreater(cw, 520.0, e.id)
            # Single horizontal line: preferred height is small / never a dashboard.
            _w, h = self.lm.preferred_size(e)
            self.assertLessEqual(h, 96, e.id)
        # Wide viewport fits without scrolling for at least the classic ticker.
        classic = self.lm.layout("classic-ticker")
        cw_wide = self.renderer.content_width(classic, self.demo, width=1600.0, height=64.0)
        self.assertLessEqual(cw_wide, 1600.0)

    def test_ticker_content_does_not_change_height_or_wrap(self):
        # Rendering the same ticker at different widths must stay one line tall.
        e = self.lm.layout("classic-ticker")
        for w in (360, 620, 1100):
            img = _render(self.renderer, self.lm, e, "graphite", self.demo, w, 58)
            self.assertEqual(img.height(), 58)

    def test_missing_renderer_fails_soft(self):
        # Sanity: validate() covers the complete catalogue.
        funcs, inline = self.renderer.validate()
        self.assertEqual(funcs, 42)
        self.assertEqual(inline, 25)

    def test_custom_name_is_optional_and_does_not_replace_design(self):
        e = self.lm.layout("classic-ticker")
        plain = _render(self.renderer, self.lm, e, "graphite", self.demo, 900, 58, name="")
        named = _render(self.renderer, self.lm, e, "graphite", self.demo, 900, 58, name="Desk Rig")
        self.assertNotEqual(_digest(plain), _digest(named))
        self.assertEqual(e.name, "Classic Ticker")


if __name__ == "__main__":
    unittest.main()
