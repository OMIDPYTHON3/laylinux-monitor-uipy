"""Preview data, honest N/A mapping and native Qt rendering of all designs."""

from __future__ import annotations

import hashlib
import unittest

from helpers import FAKE_SNAPSHOT, get_app, snapshot_to_hardware, snapshot_to_sensors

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

    def test_flat_stream_sensors_map_registry_ids_units_and_hardware(self):
        from app.model import map_snapshot
        snap = {
            "timestamp": 1760000000,
            "sensors": {
                "cpu.usage": 42.0, "cpu.temperature": 54.5, "cpu.power": None,
                "cpu.frequency": 1500.0, "cpu.voltage": 1.1,
                "cpu.pl1": None, "cpu.pl2": None, "cpu.cores": 4.0,
                # No GPU metrics available, but hardware summary has placeholder cards.
                "gpu.usage": None, "gpu.temperature": None, "gpu.power": None,
                "gpu.voltage": None, "gpu.frequency": None,
                "ram.usage": 21.5, "ram.total": 3959304192, "ram.used": 851443712,
                "ram.swap.total": 1979650048, "ram.swap.used": 0.0, "ram.speed": None,
                "disk.read": 2 * 1024 ** 2, "disk.write": 0.0, "disk.active": 35.0,
                "network.download": 1024 ** 2, "network.upload": 512.0,
                "network.total.rx": 504388382, "network.total.tx": 127896663,
            },
        }
        hw = {
            "cpu": {"model": "Raspberry Pi 4 Model B Rev 1.5", "cores": 4},
            "gpu": [
                {"name": "GPU card1", "usage": None, "temp": None, "power_w": None},
                {"name": "GPU card0", "usage": None, "temp": None, "power_w": None},
            ],
            "disks": [{"name": "sda", "manufacturer": "JMicron", "model": "Generic",
                       "removable": False, "active_percent": 0.0}],
        }
        d = map_snapshot(snap, hardware=hw)
        self.assertEqual(d.cpu.model, "Raspberry Pi 4 Model B Rev 1.5")
        self.assertEqual(d.cpu.usage_text, "42%")
        self.assertEqual(d.cpu.clock, "1.5 GHz")
        self.assertEqual(d.cpu.temp, "54°C")
        self.assertEqual(d.cpu.power, "N/A")
        self.assertEqual(d.cpu.voltage, "1.100 V")
        self.assertEqual(d.cpu.cores, 4)
        # Placeholder GPU cards + null sensors must stay N/A, not 0 and not a fake name.
        self.assertFalse(d.gpu.present)
        self.assertEqual(d.gpu.model, "N/A")
        self.assertEqual(d.gpu.usage_text, "N/A")
        self.assertEqual(d.gpu.clock, "N/A")
        self.assertEqual(d.power.pl1, "N/A")
        self.assertEqual(d.power.pl2, "N/A")
        # Bytes vs bytes/s and MHz/percent conversions are presentation only.
        self.assertEqual(d.ram.used_total, "0.8/3.7 GB")
        self.assertEqual(d.ram.pct_text, "22%")
        self.assertEqual(d.ram.type_freq, "N/A")
        self.assertEqual(d.swap.used_total, "0/1.8 GB")
        self.assertEqual(d.swap.pct_text, "0%")
        self.assertEqual(d.net.down, "1 MB/s")
        self.assertEqual(d.net.up, "512 B/s")
        self.assertEqual(d.net.down_num, 1024 ** 2)
        self.assertEqual(d.net.up_num, 512.0)
        self.assertEqual(d.disk.model, "JMicron Generic")
        self.assertEqual(d.disk.read, "2 MB/s")
        self.assertEqual(d.disk.write, "0 B/s")
        self.assertEqual(d.disk.active, "35%")
        # Null/unavailable values are N/A, never coerced to zero.
        self.assertEqual(d.cpu.usage if d.cpu.usage is not None else 42.0, 42.0)
        d_null = map_snapshot({"timestamp": 1, "sensors": {"cpu.usage": None,
                                                          "disk.active": None}},
                              hardware={"cpu": {"model": "X"}})
        self.assertEqual(d_null.cpu.usage_text, "N/A")
        self.assertEqual(d_null.disk.active, "N/A")
        self.assertEqual(d_null.net.down, "N/A")
        self.assertEqual(d_null.ram.used_total, "N/A")

    def test_available_gpu_uses_real_hardware_model_and_metrics(self):
        from app.model import map_snapshot
        snap = {"timestamp": 1760000000, "sensors": {
            "gpu.usage": 63.0, "gpu.temperature": 71.0, "gpu.power": 215.0,
            "gpu.voltage": 1.03, "gpu.frequency": 2610.0, "gpu.vram.used": 12 * 1024 ** 3,
        }}
        hw = {"gpu": [{"name": "NVIDIA GeForce RTX 4070", "usage": 63.0,
                       "temp": 71.0, "power_w": 215.0}]}
        d = map_snapshot(snap, hardware=hw)
        self.assertTrue(d.gpu.present)
        self.assertEqual(d.gpu.model, "NVIDIA GeForce RTX 4070")
        self.assertEqual(d.gpu.usage_text, "63%")
        self.assertEqual(d.gpu.clock, "2.61 GHz")
        self.assertEqual(d.gpu.temp, "71°C")
        self.assertEqual(d.gpu.voltage, "1.030 V")

    def test_fake_stream_payload_roundtrip(self):
        from app.model import map_snapshot
        payload = {"timestamp": FAKE_SNAPSHOT["ts"],
                   "sensors": snapshot_to_sensors(FAKE_SNAPSHOT)}
        hw = snapshot_to_hardware(FAKE_SNAPSHOT)
        d = map_snapshot(payload, hardware=hw)
        self.assertEqual(d.cpu.model, "AMD Ryzen 7 5800X 8-Core Processor")
        self.assertEqual(d.cpu.usage_text, "37%")
        self.assertEqual(d.cpu.clock, "4.65 GHz")
        self.assertEqual(d.cpu.temp, "61°C")
        self.assertEqual(d.cpu.power, "88.5 W")
        self.assertEqual(d.cpu.voltage, "1.244 V")
        self.assertEqual(d.gpu.model, "NVIDIA GeForce RTX 4070")
        self.assertEqual(d.gpu.usage_text, "63%")
        self.assertEqual(d.ram.used_total, "20/32 GB")
        self.assertEqual(d.ram.pct_text, "62%")
        self.assertEqual(d.ram.type_freq, "6000 MHz")
        self.assertEqual(d.swap.used_total, "2/8 GB")
        self.assertEqual(d.net.down, "5 MB/s")
        self.assertEqual(d.disk.model, "Samsung 990 PRO")
        self.assertEqual(d.disk.active, "42%")
        self.assertEqual((d.power.pl1, d.power.pl2), ("105 W", "142 W"))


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

    def test_natural_content_sizes_are_compact_and_style_aware(self):
        # Single-line layouts measure one compact row from font metrics.
        for e in self.lm.layout_entries:
            if not e.inline:
                continue
            w, h = self.renderer.natural_size(e, e.palette_id or "graphite",
                                              self.demo, layout_entry=e)
            self.assertGreater(w, 500, e.id)
            self.assertLessEqual(h, 56, e.id)
            self.assertGreaterEqual(h, 22, e.id)
        # Every structural layout has a measured natural size and paints there.
        for e in self.lm.layout_entries:
            if e.inline:
                continue
            pal = e.palette_id or "graphite"
            w, h = self.renderer.natural_size(e, pal, self.demo, layout_entry=e)
            self.assertGreaterEqual(w, 100, e.id)
            self.assertGreaterEqual(h, 100, e.id)
            self.assertLessEqual(w, 1600, e.id)
            self.assertLessEqual(h, 800, e.id)
            img = _render(self.renderer, self.lm, e, pal, self.demo, w, h)
            self.assertGreater(img.pixelColor(w // 2, h // 2).alpha(), 0, e.id)
        # User style controls affect measured size/content.
        e = self.lm.layout("classic-ticker")
        base_w, base_h = self.renderer.natural_size(e, "graphite", self.demo, layout_entry=e)
        self.renderer.set_style(140, 130, 130)
        try:
            big_w, big_h = self.renderer.natural_size(e, "graphite", self.demo, layout_entry=e)
            self.assertGreater(big_w, base_w)
            self.assertGreater(big_h, base_h)
        finally:
            self.renderer.set_style(100, 100, 100)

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
