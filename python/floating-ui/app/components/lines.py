"""Single-line composition engine for Ticker Strip and inline layouts.

One horizontal line only: status → CPU → GPU → RAM → SWAP → Network →
Disk → PL1/PL2. Groups have clear gaps, compact key labels, prominent
values, secondary hardware models and optional subtle separators. Narrow
viewports scroll horizontally (handled by the widget surface).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QPen

from ..model import DesignData
from .primitives import ALIGN_CENTER, ALIGN_LEFT, ALIGN_RIGHT, Canvas, with_alpha


@dataclass
class Run:
    text: str
    size: float
    weight: int = 500
    color: str = "text"
    mono: bool = False
    alpha: float = 1.0
    value: bool = False
    gap: float = 0.0


@dataclass
class Group:
    key: str
    accent: str
    runs: List[Run] = field(default_factory=list)
    # measured
    width: float = 0.0
    ascent: float = 0.0
    descent: float = 0.0


DEFAULT_TICKER = {
    "bg": "card", "radius": 16.0, "border": True, "gradient": None, "glow": None,
    "sep": "line", "group_gap": 16.0, "pad_x": 14.0, "inner_gap": 5.0,
    "key_size": 10.0, "value_size": 12.4, "strong_size": 13.0,
    "minor_size": 11.0, "model_size": 9.0, "pair_label_size": 8.4,
    "status_size": 9.4, "status_pill": True, "status_dot_only": False,
    "capsules": False, "capsule_fill": "surface", "capsule_border": True,
    "underline": False, "centered": False, "short_labels": False,
    "top_rail": False, "unit_scale": 0.68, "height_hint": 44.0, "pad_y": 8.0,
}

TICKER_VARIANTS = {
    "classic": {},
    "pure": {
        "bg": "plain", "border": False, "sep": "none", "group_gap": 22.0, "pad_x": 14.0,
        "value_size": 12.6, "strong_size": 13.4, "height_hint": 38.0, "pad_y": 6.0,
    },
    "wide": {
        "sep": "dot", "group_gap": 30.0, "inner_gap": 6.0, "pad_x": 18.0,
        "height_hint": 46.0,
    },
    "ultra-compact": {
        "radius": 12.0, "sep": "dot", "group_gap": 11.0, "pad_x": 10.0,
        "inner_gap": 3.5, "key_size": 8.8, "value_size": 10.4, "strong_size": 11.0,
        "minor_size": 9.4, "model_size": 8.0, "pair_label_size": 7.4,
        "status_size": 8.2, "short_labels": True, "height_hint": 34.0, "pad_y": 5.0,
    },
    "large": {
        "sep": "line", "group_gap": 20.0, "inner_gap": 6.0, "pad_x": 16.0,
        "key_size": 11.4, "value_size": 14.2, "strong_size": 15.2,
        "minor_size": 12.4, "model_size": 10.0, "pair_label_size": 9.2,
        "status_size": 10.4, "height_hint": 52.0, "pad_y": 10.0,
    },
    "capsules": {
        "bg": "plain", "border": False, "sep": "none", "group_gap": 8.0, "pad_x": 12.0,
        "capsules": True, "capsule_fill": "surface", "capsule_border": True,
        "inner_gap": 4.0, "height_hint": 42.0, "pad_y": 6.0,
    },
    "underlined": {
        "sep": "none", "group_gap": 19.0, "pad_x": 14.0, "underline": True,
        "height_hint": 42.0,
    },
    "centered": {
        "sep": "line", "group_gap": 18.0, "centered": True,
    },
    "minimal-flat": {
        "bg": "plain", "border": False, "sep": "dot", "group_gap": 16.0,
        "pad_x": 14.0, "radius": 14.0,
    },
    "soft-panel": {
        "bg": "gradient", "gradient": ("bg2", "bg"), "border": True, "radius": 18.0,
        "sep": "line", "group_gap": 18.0, "pad_x": 16.0,
    },
    "glow": {
        "bg": "gradient", "gradient": ("bg2", "bg"), "border": False, "glow": "accent",
        "sep": "line", "group_gap": 18.0, "pad_x": 16.0,
    },
    "compact-status": {
        "sep": "dot", "group_gap": 12.0, "pad_x": 11.0, "status_pill": False,
        "status_size": 8.8, "inner_gap": 4.0, "height_hint": 36.0, "pad_y": 5.0,
    },
    "only": {
        "bg": "plain", "border": False, "sep": "dot", "group_gap": 21.0,
        "pad_x": 12.0, "status_pill": False, "status_dot_only": True,
        "status_size": 8.6, "height_hint": 34.0, "pad_y": 4.0,
    },
    "monochrome": {
        "radius": 12.0, "sep": "line", "group_gap": 16.0,
    },
    "deep-cyan": {
        "underline": True, "sep": "none", "group_gap": 19.0, "border": True,
    },
    "midnight-purple": {
        "capsules": True, "capsule_fill": "surface", "capsule_border": False,
        "sep": "none", "group_gap": 8.0, "bg": "plain", "border": False,
    },
    "forest-dark": {
        "radius": 8.0, "sep": "line", "group_gap": 18.0,
    },
    "amber-night": {
        "bg": "gradient", "gradient": ("bg2", "bg"), "sep": "dot",
        "group_gap": 24.0, "inner_gap": 6.0,
    },
    "rose-graphite": {
        "sep": "line", "group_gap": 18.0, "value_size": 13.2, "strong_size": 14.0,
    },
    "nord-night": {
        "radius": 14.0, "sep": "line", "group_gap": 20.0,
    },
    "dracula-night": {
        "bg": "gradient", "gradient": ("bg2", "bg"), "glow": "accent2",
        "sep": "dot", "group_gap": 18.0, "border": True,
    },
}

INLINE_STYLES = {
    "one-line": {
        "radius": 12.0, "sep": "slash", "group_gap": 15.0, "pad_x": 12.0,
        "inner_gap": 4.5, "value_size": 11.9, "strong_size": 12.5,
        "height_hint": 40.0, "pad_y": 7.0,
    },
    "ultra-compact": {
        "bg": "plain", "border": False, "radius": 10.0, "sep": "dot",
        "group_gap": 11.0, "pad_x": 9.0, "inner_gap": 3.5,
        "key_size": 8.8, "value_size": 10.4, "strong_size": 11.0,
        "minor_size": 9.4, "model_size": 8.0, "pair_label_size": 7.4,
        "status_size": 8.2, "status_pill": False, "short_labels": True,
        "height_hint": 34.0, "pad_y": 5.0,
    },
    "inline-rail": {
        "radius": 12.0, "sep": "line", "group_gap": 16.0, "top_rail": True,
        "pad_x": 13.0, "height_hint": 42.0, "pad_y": 7.0,
    },
    "ticker-strip-lab": {
        "radius": 12.0, "sep": "diamond", "group_gap": 14.0, "pad_x": 13.0,
        "value_size": 12.2, "strong_size": 12.8, "height_hint": 40.0, "pad_y": 7.0,
    },
}


def _style_for(variant: Optional[str], family: str) -> dict:
    st = dict(DEFAULT_TICKER)
    if family == "ticker":
        st.update(TICKER_VARIANTS.get(variant or "classic", {}))
    else:
        st.update(INLINE_STYLES.get(variant or "", {}))
        if variant not in INLINE_STYLES:
            st.update(INLINE_STYLES["one-line"])
    return st


def build_groups(c: Canvas, st: dict) -> List[Group]:
    d: DesignData = c.d
    vs = st["value_size"]
    strong = st["strong_size"]
    minor = st["minor_size"]
    ms = st["model_size"]
    pl = st["pair_label_size"]
    ks = st["key_size"]
    g = st["inner_gap"]

    def key(text: str, accent: str, gap: float = 0.0) -> Run:
        return Run(text, ks, 750, accent, gap=gap)

    def model(text: str, gap: float = 5.0) -> Run:
        return Run(text, ms, 520, "muted", gap=gap)

    def val(text: str, size: float = vs, weight: int = 650, color: str = "text",
            gap: float = g, alpha: float = 1.0) -> Run:
        return Run(text, size, weight, color, value=True, gap=gap, alpha=alpha)

    def strong_val(text: str, gap: float = g, weight: int = 720) -> Run:
        return Run(text, strong, weight, "text", value=True, gap=gap)

    def pair(label: str, value: str, gap: float = g, value_size: Optional[float] = None) -> List[Run]:
        return [
            Run(label, pl, 600, "muted", gap=gap),
            Run(value, value_size if value_size is not None else minor, 580, "text",
                value=True, gap=2.5),
        ]

    groups: List[Group] = []
    groups.append(Group("status", "good"))

    cpu = [key("CPU", "cpu"), model(d.cpu.model_short)]
    cpu += [
        strong_val(d.cpu.usage_text, gap=6),
        val(d.cpu.clock, minor, 560, "text"),
        val(d.cpu.temp, minor, 560, "text"),
        val(d.cpu.power, minor, 560, "text"),
        val(d.cpu.voltage, minor, 560, "text"),
    ]
    groups.append(Group("cpu", "cpu", cpu))

    gpu = [key("GPU", "gpu"), model(d.gpu.model_short)]
    gpu += [
        strong_val(d.gpu.usage_text, gap=6),
        val(d.gpu.clock, minor, 560, "text"),
        val(d.gpu.temp, minor, 560, "text"),
        val(d.gpu.power, minor, 560, "text"),
        val(d.gpu.voltage, minor, 560, "text"),
    ]
    groups.append(Group("gpu", "gpu", gpu))

    ram = [key("RAM", "ram"), strong_val(d.ram.used_total, gap=5),
           val(d.ram.pct_text, minor, 620, "text"), model(d.ram.type_freq, gap=5)]
    groups.append(Group("ram", "ram", ram))

    swap = [key("SWAP", "swap"), val(d.swap.used_total, minor, 600, "text", gap=5),
            strong_val(d.swap.pct_text)]
    groups.append(Group("swap", "swap", swap))

    net = [key("NET", "net"), strong_val("↑" + d.net.up, gap=5),
           strong_val("↓" + d.net.down, gap=5)]
    groups.append(Group("net", "net", net))

    if st["short_labels"]:
        labels = ("Act", "R", "W")
    else:
        labels = ("Active", "Read", "Write")
    disk = [key("DISK", "disk"), model(d.disk.model_short)]
    disk += pair(labels[0], d.disk.active, gap=6)
    disk += pair(labels[1], d.disk.read)
    disk += pair(labels[2], d.disk.write)
    groups.append(Group("disk", "disk", disk))

    pwr = [key("PWR", "power")]
    pwr += pair("PL1", d.power.pl1, gap=5)
    pwr += pair("PL2", d.power.pl2)
    groups.append(Group("pwr", "power", pwr))

    # Measure every group.
    status_w = c.status_width(st["status_size"], st["status_pill"], show_sample=True)
    if c.name:
        status_w += 8 + min(c.text_w(c.name, ms + 0.6, 600), c.w * 0.25)
    if st["status_dot_only"]:
        status_w = c.status_width(st["status_size"], False, show_sample=True)
        if c.name:
            status_w += 8 + c.text_w(c.name, ms, 600)
    sp = c.spacing_scale
    for grp in groups:
        if grp.key == "status":
            grp.width = status_w
            fm = c.fm(st["status_size"], 750)
            if st["status_pill"] and not st["status_dot_only"]:
                half = (fm.height() + 7.0) / 2.0
                grp.ascent = max(fm.ascent(), half)
                grp.descent = max(fm.descent(), half)
            else:
                grp.ascent = max(fm.ascent(), fm.height() / 2.0)
                grp.descent = max(fm.descent(), fm.height() / 2.0)
            continue
        w = 0.0
        asc = 0.0
        desc = 0.0
        for run in grp.runs:
            w += run.gap * sp
            if run.value:
                w += c.value_width(run.text, run.size, run.weight, run.mono, st["unit_scale"])
            else:
                w += c.text_w(run.text, run.size, run.weight, run.mono)
            fm = c.fm(run.size, run.weight, run.mono)
            asc = max(asc, fm.ascent())
            desc = max(desc, fm.descent())
        if st["capsules"]:
            w += 16.0 * c.padding_scale
        grp.width = w
        grp.ascent = asc
        grp.descent = desc
    return groups


def _draw_run(c: Canvas, run: Run, x: float, baseline: float, unit_scale: float) -> float:
    if run.value:
        return c.draw_value(x, baseline, run.text, run.size, run.color, run.weight,
                            run.mono, unit_scale, "left", unit_alpha=0.68 * run.alpha)
    w = c.text_bl(x, baseline, run.text, run.size, run.color, run.weight, run.mono,
                  alpha=run.alpha if run.alpha < 1.0 else None)
    return w


def _draw_status_group(c: Canvas, grp: Group, x: float, cy: float, st: dict) -> None:
    if st["status_dot_only"]:
        c.status(x, cy, st["status_size"], pill=False, show_sample=False, dot_only=True)
        px = x + c.status_width(st["status_size"], False, show_sample=False)
        if c.name:
            nm = c.elide(c.name, c.w * 0.25, st["model_size"], 600)
            c.text_bl(px + 7, cy + st["model_size"] * 0.35, nm, st["model_size"], "muted", 600)
        return
    end = c.status(x, cy, st["status_size"], pill=st["status_pill"], show_sample=True)
    if c.name:
        nm = c.elide(c.name, min(c.w * 0.25, 170.0), st["model_size"] + 0.6, 600)
        c.text_bl(end + 8, cy + (st["model_size"] + 0.6) * 0.35, nm,
                  st["model_size"] + 0.6, "muted", 600)


def line_content_width(c: Canvas, variant: Optional[str], family: str) -> float:
    st = _style_for(variant, family)
    groups = build_groups(c, st)
    total = sum(g.width for g in groups) + st["group_gap"] * c.spacing_scale * (len(groups) - 1)
    return total + st["pad_x"] * c.padding_scale * 2


def line_content_height(c: Canvas, variant: Optional[str], family: str) -> float:
    """Compact natural height of the single-row line from measured font metrics."""
    st = _style_for(variant, family)
    groups = build_groups(c, st)
    row_h = max((g.ascent + g.descent for g in groups), default=12.0)
    if st["capsules"]:
        row_h += 10.0 * c.padding_scale
    h = row_h + 2.0 * float(st.get("pad_y", 8.0)) * c.padding_scale
    if st["top_rail"]:
        h += 3.0
    if st["underline"]:
        h += 4.0
    return float(max(24.0, round(h)))


def draw_line(c: Canvas, variant: Optional[str], family: str) -> float:
    """Paint a single-line layout. Returns total content width in px."""
    st = _style_for(variant, family)
    # ---- background (stays fixed while content scrolls) ----------------
    if st["bg"] == "card":
        c.background(radius=st["radius"], color="bg", border=st["border"])
    elif st["bg"] == "gradient":
        g0, g1 = st["gradient"] or ("bg2", "bg")
        c.background(radius=st["radius"], color=g0, gradient_to=g1, border=st["border"],
                     glow=st.get("glow"))
    else:  # plain
        c.background(radius=st["radius"], color="bg", border=st["border"])
        if st.get("glow"):
            c.background(radius=st["radius"], color="bg", border=False, glow=st["glow"])
    if st["top_rail"]:
        # Colored accent segments along the top edge (Inline Rail).
        keys = ["cpu", "gpu", "ram", "swap", "net", "disk", "power"]
        seg_w = c.w / len(keys)
        c.p.save()
        from PySide6.QtGui import QPainterPath
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(c.x, c.y, c.w, c.h), st["radius"], st["radius"])
        c.p.setClipPath(clip, Qt.ClipOperation.IntersectClip)
        for i, k in enumerate(keys):
            c.p.fillRect(QRectF(c.x + i * seg_w, c.y, seg_w + 0.5, 3.0), c.col(k, 0.92))
        c.p.restore()

    groups = build_groups(c, st)
    sp = c.spacing_scale
    pad_x = st["pad_x"] * c.padding_scale
    gap = st["group_gap"] * sp
    total = sum(g.width for g in groups) + gap * (len(groups) - 1)
    content_w = total + pad_x * 2
    avail = c.w - pad_x * 2
    if st["centered"] and total <= avail:
        start = c.x + (c.w - total) / 2.0
    else:
        start = c.x + pad_x - c.scroll_x
    cy = c.y + c.h / 2.0
    sep = st["sep"]

    x = start
    for idx, grp in enumerate(groups):
        gx = x
        if grp.key == "status":
            _draw_status_group(c, grp, gx, cy, st)
        else:
            if st["capsules"]:
                pad_v = 5.0 * c.padding_scale
                cap_pad = 8.0 * c.padding_scale
                gh = max(grp.ascent + grp.descent + pad_v * 2, 26.0 * c.padding_scale)
                rect = QRectF(gx - cap_pad, cy - gh / 2.0, grp.width, gh)
                c.round_rect(rect, min(10.0, gh / 2.0), with_alpha(c.col(st["capsule_fill"]), 0.86),
                             with_alpha(c.col("border"), 0.75) if st["capsule_border"] else None,
                             1.0)
            base = cy + (grp.ascent - grp.descent) / 2.0
            rx = gx + ((8.0 * c.padding_scale) if st["capsules"] else 0.0)
            for run in grp.runs:
                rx += run.gap * sp
                rx += _draw_run(c, run, rx, base, st["unit_scale"])
            if st["underline"]:
                uy = cy + (grp.ascent + grp.descent) / 2.0 + 4.0
                c.line(gx, uy, gx + grp.width, uy, c.col(grp.accent), 1.4, 0.78)
        x += grp.width
        if idx < len(groups) - 1:
            mid = x + gap / 2.0
            if sep == "line":
                c.vsep(mid, cy - min(13.0, c.h * 0.24), min(26.0, c.h * 0.48), "border", 0.9)
            elif sep == "dot":
                c.dot(mid, cy, 1.6, "border", 0.95)
            elif sep == "slash":
                ss = st["key_size"] + 1.0
                fm = c.fm(ss, 500)
                c.text_bl(mid - fm.horizontalAdvance("/") / 2.0,
                          cy + (fm.ascent() - fm.descent()) / 2.0,
                          "/", ss, "muted", 500)
            elif sep == "diamond":
                r = 2.7
                c.polygon([(mid, cy - r), (mid + r, cy), (mid, cy + r), (mid - r, cy)],
                          c.col("accent2", 0.85))
            x += gap
    return content_w
