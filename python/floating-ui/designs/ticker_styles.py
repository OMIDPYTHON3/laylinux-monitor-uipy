"""Ticker Strip Lab — 21 named single-line styles.

Eight entries own a dedicated palette variation. Selecting one of those
styles switches the active palette to its variation; picking any of the 20
themes afterwards re-colours the same ticker structure.
"""

FAMILY = "ticker-strip"
FAMILY_LABEL = "Ticker Strip"


def _T(entry_id, name, description, variant, palette_id=None):
    entry = {
        "id": entry_id,
        "name": name,
        "description": description,
        "family": FAMILY,
        "family_label": FAMILY_LABEL,
        "kind": "ticker",
        "render": "ticker",
        "variant": variant,
        "inline": True,
        "narrow": False,
    }
    if palette_id:
        entry["palette_id"] = palette_id
    return entry


TICKER_STYLES = [
    _T("classic-ticker", "Classic Ticker", "Clean separators, balanced spacing", "classic"),
    _T("pure-inline", "Pure Inline", "No bars or boxes, spaced values", "pure"),
    _T("wide-spacing", "Wide Spacing", "Extra breathing room", "wide"),
    _T("ticker-ultra-compact", "Ultra Compact", "Small type, readable density", "ultra-compact"),
    _T("large-readout", "Large Readout", "Larger values and labels", "large"),
    _T("soft-capsules", "Soft Capsules", "Subtle rounded metric groups", "capsules"),
    _T("underlined-ticker", "Underlined Ticker", "Fine accent beneath each metric", "underlined"),
    _T("centered-strip", "Centered Strip", "Centered single-line composition", "centered"),
    _T("minimal-flat", "Minimal Flat", "No outer card or decoration", "minimal-flat"),
    _T("soft-dark-panel", "Soft Dark Panel", "Soft gradient dark surface", "soft-panel"),
    _T("subtle-glow", "Subtle Glow", "Low-key colored edge glow", "glow"),
    _T("compact-status", "Compact Status", "Short status header", "compact-status"),
    _T("ticker-only", "Ticker Only", "Data line without a header", "only"),
    _T("monochrome-dark", "Monochrome Dark", "Neutral grayscale palette", "monochrome",
       palette_id="ticker-monochrome-dark"),
    _T("deep-cyan", "Deep Cyan", "Cool cyan and blue accents", "deep-cyan",
       palette_id="ticker-deep-cyan"),
    _T("midnight-purple", "Midnight Purple", "Violet hardware accents", "midnight-purple",
       palette_id="ticker-midnight-purple"),
    _T("forest-dark", "Forest Dark", "Muted green palette", "forest-dark",
       palette_id="ticker-forest-dark"),
    _T("amber-night", "Amber Night", "Warm amber highlights", "amber-night",
       palette_id="ticker-amber-night"),
    _T("rose-graphite", "Rose Graphite", "Soft rose and graphite", "rose-graphite",
       palette_id="ticker-rose-graphite"),
    _T("nord-night", "Nord Night", "Cool Nord-inspired palette", "nord-night",
       palette_id="ticker-nord-night"),
    _T("dracula-night", "Dracula Night", "Purple and cyan contrast", "dracula-night",
       palette_id="ticker-dracula-night"),
]
