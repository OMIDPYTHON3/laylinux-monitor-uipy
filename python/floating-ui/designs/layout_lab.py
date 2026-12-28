"""Layout Lab — 36 distinct structural layouts."""

FAMILY = "layout-lab"
FAMILY_LABEL = "Layout Lab"


def _L(entry_id, name, description, inline=False, narrow=False, **extra):
    entry = {
        "id": entry_id,
        "name": name,
        "description": description,
        "family": FAMILY,
        "family_label": FAMILY_LABEL,
        "kind": "layout",
        "render": entry_id,
        "inline": inline,
        "narrow": narrow,
    }
    entry.update(extra)
    return entry


LAYOUT_LAB = [
    _L("hero-split", "Hero Split", "Two large central readouts"),
    _L("inline-rail", "Inline Rail", "Horizontal row with separators", inline=True),
    _L("vertical-compact", "Vertical Compact", "Two compact rows"),
    _L("soft-cards", "Soft Cards", "Soft elevated cards"),
    _L("dual-gauges", "Dual Gauges", "Dual circular gauges"),
    _L("accent-rails", "Accent Rails", "Colored accent rails"),
    _L("big-number", "Big Number", "Focus on the primary value"),
    _L("iconless-tiles", "Iconless Tiles", "Compact metric tiles"),
    _L("right-readout", "Right Readout", "Value on the right, details on the left"),
    _L("split-columns", "Split Columns", "Simple two-column layout"),
    _L("load-bars", "Load Bars", "Prominent utilization bars"),
    _L("stacked-rows", "Stacked Rows", "CPU and GPU in separate rows"),
    _L("ticker-strip-lab", "Ticker Strip", "Continuous information ticker", inline=True),
    _L("glass-panels", "Glass Panels", "Layered panels"),
    _L("activity-lines", "Activity Lines", "Activity line beneath each component"),
    _L("oversized", "Oversized", "Larger utilization values"),
    _L("terminal-view", "Terminal View", "Terminal-inspired view"),
    _L("four-stats", "Four Stats", "Four compact metrics"),
    _L("top-accent", "Top Accent", "Cards with colored top edges"),
    _L("side-metrics", "Side Metrics", "Value beside hardware details"),
    _L("split-number", "Split Number", "Separated value and description"),
    _L("mini-blocks", "Mini Blocks", "Small metric blocks"),
    _L("horizontal-rows", "Horizontal Rows", "One full-width row per component"),
    _L("ring-focus", "Ring Focus", "Large circular gauges"),
    _L("memory-first", "Memory First", "RAM and SWAP first"),
    _L("double-cards", "Double Cards", "Paired cards"),
    _L("centered", "Centered", "Centered and symmetrical"),
    _L("grid-data", "Grid Data", "Metric grid"),
    _L("offset", "Offset", "Asymmetrical layout"),
    _L("outline-pills", "Outline Pills", "Thin rounded outlines"),
    _L("bold-contrast", "Bold Contrast", "High contrast and bold values"),
    _L("corner-detail", "Corner Detail", "Decorative corner details"),
    _L("reverse-stack", "Reverse Stack", "Reversed information order"),
    _L("flat-lines", "Flat Lines", "Flat rows without cards"),
    _L("micro-panel", "Micro Panel", "Ultra-compact panel", narrow=True),
    _L("sharp-blocks", "Sharp Blocks", "Sharp-edged blocks"),
]
