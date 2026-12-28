"""Original 10 layout variations (structural entries)."""

FAMILY = "original"
FAMILY_LABEL = "Original Layouts"


def _L(entry_id, name, description, render=None, inline=False, narrow=False, **extra):
    entry = {
        "id": entry_id,
        "name": name,
        "description": description,
        "family": FAMILY,
        "family_label": FAMILY_LABEL,
        "kind": "layout",
        "render": render or entry_id,
        "inline": inline,
        "narrow": narrow,
    }
    entry.update(extra)
    return entry


ORIGINAL_LAYOUTS = [
    _L("one-line", "One-Line", "All information in one line", inline=True),
    _L("ultra-compact", "Ultra Compact", "Minimum height", inline=True),
    _L("big-readout", "Big Readout", "Large, readable values"),
    _L("horizontal", "Horizontal", "CPU and GPU side by side"),
    _L("vertical-stack", "Vertical Stack", "CPU and GPU stacked"),
    _L("card-split", "Card Split", "Separate cards"),
    _L("terminal", "Terminal", "Terminal-inspired appearance"),
    _L("side-rail", "Side Rail", "Main information plus side rail"),
    _L("meter-focus", "Meter Focus", "Emphasis on utilization meters"),
    _L("flat-minimal", "Flat Minimal", "No frame or decoration"),
]
