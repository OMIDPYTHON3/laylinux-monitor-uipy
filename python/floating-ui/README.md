# AMO Monitor — Native Floating Widget & Design Gallery

A native Linux desktop floating widget and design gallery for AMO Monitor, built
entirely with **Python + PySide6 (Qt Widgets / QPainter / QSS)**.

- No HTML, CSS, JavaScript, WebView, Electron, browser or embedded web server.
- The Rust backend (`src/`, `target/`) and the existing Python SDK
  (`python/amo_monitor/`) are **not modified**; the app only consumes the SDK.
- Compact dark-first, always-on-top, frameless, translucent, draggable,
  resizable floating widget with adjustable opacity and optional click-through.
- Native gallery covering **87 designs** with search, category filters, live
  thumbnails, large preview, favorites, custom names and preview/live data.

## One-file executable (no Python install needed)

Download one self-contained binary from
[Releases](https://github.com/OMIDPYTHON3/laylinux-monitor-uipy/releases):

```sh
chmod +x amo-monitor-widget-linux-amd64     # or amo-monitor-widget-linux-arm64
./amo-monitor-widget-linux-amd64
```

The executable bundles Python and PySide6 (one file per architecture; no
virtualenv, pip or Qt installation required). Preview mode runs standalone.
Live mode connects to the AMO Monitor daemon over the default Unix socket
`/run/amo-monitor/monitor.sock` (or `--socket PATH` / `--http URL`) and
auto-reconnects; start the daemon separately with the engine installer.

Build the one-file executable yourself:

```sh
cd python/floating-ui
python3 -m pip install -r requirements.txt "pyinstaller==6.22.3"
python3 -m PyInstaller --noconfirm --clean packaging/amo-monitor-widget.spec
./dist/amo-monitor-widget --gallery
```

GitHub Actions builds `amo-monitor-widget-linux-amd64` and
`amo-monitor-widget-linux-arm64` and publishes them when a `ui-v*` tag is
pushed (`.github/workflows/ui-release.yml`).

## Install and run from source

Standard Linux (pip wheel from PySide6):

```sh
cd python/floating-ui
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

Alpine Linux / system-provided Qt (used in this repository's test environment):

```sh
apk add --no-cache py3-pyside6          # provides PySide6 6.12.x for python3
cd python/floating-ui
python3 main.py
```

`requirements.txt` pins `PySide6>=6.8,<7`. The widget only needs `PySide6` plus
the repository's dependency-free SDK at `python/amo_monitor/`.

### Common launches

```sh
python3 main.py                              # floating widget, preview sample data
python3 main.py --mode live                  # live data from the AMO Monitor daemon
python3 main.py --mode live --socket /run/amo-monitor/monitor.sock
python3 main.py --mode live --http http://127.0.0.1:8787 --api-key SECRET
python3 main.py --gallery                    # open the Design Gallery on start
python3 main.py --select nord --mode live    # activate a design id on start
python3 main.py --config /path/settings.json # use an alternate settings file
python3 main.py --reset-window               # forget saved position/visibility/click-through
python3 main.py --help
```

The existing backend service is untouched. Start the daemon the usual way (for
example `amo-monitor --daemon --socket /run/amo-monitor/monitor.sock`) or use
HTTP mode.

## Floating widget

- Frameless, always-on-top, translucent (`WA_TranslucentBackground`) tool
  window painted with `QPainter`; **no application name is drawn in the widget
  header** — only the design, status (`ONLINE` / `OFFLINE`) and optional custom
  name.
- Drag anywhere on the surface to move; drag any edge or corner to resize
  (minimum 320 × 48; corner/edge cursor feedback).
- Opacity is applied with `setWindowOpacity` and persisted.
- Hover reveals small native overlay controls: **Design Gallery**, **Settings**,
  **Minimize**, **Hide**.
- Right-click context menu: Open Design Gallery, Settings, Data Mode
  (Preview / Live), Click-through, Always on top, Reset widget size, Hide, Quit.
- Double-click opens the gallery.
- **Single-line tickers** scroll horizontally when narrower than their content
  (soft wrap-around marquee, pauses on hover, wheel horizontal/vertical scroll,
  drag near the bottom edge or with Shift, thin hover scroll indicator). Wide
  widgets show the full line without scrolling. No wrapping, stacking, cards or
  progress-bar dashboards are used for any of the 21 ticker styles.
- Hiding the widget keeps it in the system tray when a tray is available; if the
  tray is unavailable, the app refuses to start hidden. `--reset-window`
  recovers a hidden/click-through widget from the command line.
- Toggling Click-through sets `Qt.WindowTransparentForInput`; disable it from
  the tray menu (or Settings via the tray) or run with `--reset-window`.

## Metrics and honesty rules

Displayed fields: CPU model, usage, clock, temperature, power, voltage, PL1, PL2;
GPU model, usage, clock, temperature, power, voltage; RAM used/total/percent plus
type/frequency if the backend provides it; SWAP used/total/percent; network
upload/download; disk manufacturer/model, active %, read/write; and ONLINE/OFFLINE
status.

- Any missing, null or unavailable metric is shown as **`N/A`** — values are
  never guessed or fabricated.
- On hosts without a sensor (for example the Raspberry Pi test host with no
  GPU metrics, no PL1/PL2 and no memory type/frequency), live mode shows `N/A`.
- Disconnecting from the backend immediately shows **`OFFLINE`** with all metric
  values `N/A`; the worker keeps polling and reconnects automatically when the
  daemon returns.

### Preview sample data (never mixed into live mode)

| Metric | Preview value |
| --- | --- |
| CPU | i5-12400 · 50% · 3.8 GHz · 44°C · 34 W · 1.182 V · PL1 60 W · PL2 90 W |
| GPU | RTX 3080 · 99% · 2.1 GHz · 66°C · 77 W · 1.011 V |
| RAM | 12/16 GB · 75% · DDR4 3200 MHz |
| SWAP | 1/2 GB · 50% |
| Network | ↑ 108 KB/s · ↓ 451 KB/s |
| Disk | Samsung 980 PRO · Active 35% · Read 50 MB/s · Write 10 MB/s |

Preview mode and live mode are separate data paths: preview uses
`app.model.demo_data()`, live uses `map_snapshot(snapshot)` from the SDK. Live
mode never falls back to sample values, and preview mode never consumes or
overwrites live data.

## Design Gallery (native PySide6)

- Shows every one of the **87** designs as a native-painted card with a cached
  high-DPI preview thumbnail rendered by the same `DesignRenderer` as the widget.
- Search by design name, id, description, family or custom name.
- Category filter: All designs (87), Themes (20), Original Layouts (10),
  Layout Lab (36), Ticker Strip (21), Favorites.
- Select a card to preview it large on the detail pane; double-click or press
  **Activate design** to apply it to the floating widget.
- **Custom name** per design (shown in place of the design name in the widget
  header and gallery; original name remains preserved) with **Restore** for one
  design and **Restore all names**.
- Favorite star on each card and detail panel, with a Favorites category.
- Active design indicator badge + outline, and a selected/preview indicator.
- **Preview data / Live data** switch in the gallery controls the preview pane,
  thumbnails and widget data source; in live mode the preview shows the same
  `ONLINE`/`OFFLINE` stream as the widget.
- Thumbnails are generated lazily for the visible viewport and reused from cache;
  the 87 cards are created once and only visibility/state is updated on filter
  changes. Live-mode thumbnails refresh on a gentle 2.6 s timer, never per poll.

## Themes and layouts are independent

- 20 themes provide the colour palette (and a monospace font flag for Matrix,
  Paper Dark and Minimal Mono). Any theme can be combined with any of the 67
  layouts. Choosing a theme re-colours the active layout/ticker.
- 67 layouts = 10 Original Layouts + 36 Layout Lab + 21 Ticker Strip Lab.
  Choosing a layout never changes your theme, except the 8 ticker palette
  variants below which intentionally select their own palette.
- Layout Lab entries are structural designs; Original Layouts are structural too.
  Some layouts live inside one horizontal line family (One-Line, Ultra Compact,
  Inline Rail, Ticker Strip, and all 21 ticker styles) and share the single-line
  horizontal scrolling engine.
- Ticker palette variants (8 of the 21 ticker styles) own a dedicated palette:
  Monochrome Dark → `ticker-monochrome-dark`, Deep Cyan → `ticker-deep-cyan`,
  Midnight Purple → `ticker-midnight-purple`, Forest Dark → `ticker-forest-dark`,
  Amber Night → `ticker-amber-night`, Rose Graphite → `ticker-rose-graphite`,
  Nord Night → `ticker-nord-night`, Dracula Night → `ticker-dracula-night`.
  Activating one selects that palette; picking a regular theme afterwards
  re-colours the same ticker.
- Default design: theme **Graphite**, layout **Classic Ticker** (preferred ticker
  style; **Pure Inline** is the other minimal alternative).
- Ticker metric order: `ONLINE → CPU → GPU → RAM → SWAP → Network → Disk → PL1/PL2`,
  with small secondary hardware labels, prominent values, subtle separators and
  clear group gaps.

## Implemented designs (87)

### Themes — 20 (palette variants)

Obsidian, Midnight Blue, Graphite, Catppuccin, Nord, Dracula, Matrix, Amber,
Crimson, Ocean, Violet, Paper Dark, Slate, Cyber, Forest, Ice, Minimal Mono,
Rose Gold, Solarized, Compact Neon.

### Original Layouts — 10

One-Line (single line), Ultra Compact (single line), Big Readout, Horizontal,
Vertical Stack, Card Split, Terminal, Side Rail, Meter Focus, Flat Minimal.

### Layout Lab — 36

Hero Split, Inline Rail (single line), Vertical Compact, Soft Cards, Dual Gauges,
Accent Rails, Big Number, Iconless Tiles, Right Readout, Split Columns, Load Bars,
Stacked Rows, Ticker Strip (single line), Glass Panels, Activity Lines, Oversized,
Terminal View, Four Stats, Top Accent, Side Metrics, Split Number, Mini Blocks,
Horizontal Rows, Ring Focus, Memory First, Double Cards, Centered, Grid Data,
Offset, Outline Pills, Bold Contrast, Corner Detail, Reverse Stack, Flat Lines,
Micro Panel, Sharp Blocks.

### Ticker Strip Lab — 21 (all genuine single-line ticker designs)

Classic Ticker, Pure Inline, Wide Spacing, Ultra Compact, Large Readout,
Soft Capsules, Underlined Ticker, Centered Strip, Minimal Flat, Soft Dark Panel,
Subtle Glow, Compact Status, Ticker Only, Monochrome Dark, Deep Cyan,
Midnight Purple, Forest Dark, Amber Night, Rose Graphite, Nord Night,
Dracula Night.

**Total: 20 + 10 + 36 + 21 = 87 designs** — no Curated Pairs entries exist in
this native app (the earlier web Widget Studio in `web/` is a separate app).

## Architecture

```text
python/floating-ui/
├── main.py                     # QApplication, CLI, AppController, tray, wiring
├── requirements.txt            # PySide6>=6.8,<7
├── README.md
├── assets/icon.png             # generated native QPainter app icon
├── app/
│   ├── model.py                # snapshot mapping, formatters, demo/offline data
│   ├── theme_manager.py        # 20 themes + 8 ticker palettes, font selection
│   ├── layout_manager.py       # 87 DesignEntry catalogue, search/filter/sizes
│   ├── renderer.py             # DesignRenderer paint dispatch + icon painter
│   ├── widget.py               # WidgetSurface: state, ticker scroll, gestures
│   ├── window.py               # FloatingWindow, overlay controls, SettingsDialog
│   ├── gallery.py              # native gallery, cards, FlowLayout, PreviewPane
│   ├── settings.py             # JSON persistence + XDG autostart .desktop
│   ├── backend_client.py       # BackendWorker(QThread) using amo_monitor SDK
│   └── components/
│       ├── primitives.py       # Canvas primitives (cards, text, bars, rings)
│       ├── lines.py            # single-line engine (21 tickers + 4 inline)
│       ├── layouts_common.py   # shared drawing helpers
│       ├── layouts_original.py # 8 non-inline Original Layouts
│       └── layouts_lab.py      # 34 non-inline Layout Lab paint functions
├── designs/
│   ├── themes.py               # 20 themes + 8 ticker palettes
│   ├── original_layouts.py     # 10 definitions
│   ├── layout_lab.py           # 36 definitions
│   └── ticker_styles.py        # 21 definitions
├── packaging/
│   └── amo-monitor-widget.spec # PyInstaller one-file executable build
└── tests/                      # unittest suite (64 tests, offscreen Qt)
```

### Threading & performance

- `BackendWorker` is a single `QThread` that polls `AmoMonitor.all()` via the
  existing SDK. The GUI thread never performs socket/HTTP I/O. Snapshots,
  connection changes and poll errors cross threads via Qt signals.
- Only one worker and one SDK client exist; in preview mode the worker is idle
  (no polling, no connections). Backend configuration changes (socket, HTTP,
  interval, API key) rebuild the client inside the worker, not duplicate threads.
- Widget/design state is updated in place; the renderer uses cached fonts and
  `QPainter` primitives, does not recreate widgets, and skips repaints when the
  mapped `DesignData` is unchanged.
- Configurable refresh interval (250 ms – 60 s via Settings/CLI settings file).

## Settings persistence

Stored atomically as JSON at
`~/.config/amo-monitor-floating-ui/settings.json` (or `$XDG_CONFIG_HOME/amo-monitor-floating-ui/settings.json`,
or `--config PATH`):

- `selected_theme`, `selected_layout`
- `custom_names` (per design id), `favorites`
- `window_x`, `window_y`, `window_width`, `window_height`, `window_visible`
- `opacity`, `always_on_top`, `click_through`
- `refresh_interval_ms`, `startup_enabled`
- `data_mode` (`preview` / `live`), `socket_path`, `http_url`, `api_key`

Invalid/unknown ids and out-of-range values are sanitized on load; corrupt files
fall back to defaults.

**Startup on login**: the Settings dialog checkbox creates/removes
`$XDG_CONFIG_HOME/autostart/amo-monitor-widget.desktop` (default
`~/.config/autostart/amo-monitor-widget.desktop`) with an `Exec` line pointing at
the current Python interpreter and `main.py`. No system service files are touched.

## Tests

Run the native test suite from `python/floating-ui/` with Qt's offscreen
platform (no display needed):

```sh
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -t tests -v
```

The suite covers:

- **Catalog**: exactly 87 entries, exact names and order for 20 themes, 10
  Original Layouts, 36 Layout Lab and 21 Ticker Strip styles; 20 theme palettes
  and 8 ticker palette variations; 67 layouts (42 painted + 25 single-line);
  default theme/layout; independent theme × layout lookup; search/favorites/
  custom name filtering; no curated pairs; source guard for native-only Qt
  imports (QtCore/QtGui/QtWidgets) and absence of web/HTML/JS/Electron/browser
  frameworks or extra dependencies.
- **Model**: all preview sample values match the required values exactly;
  offline/None snapshots produce only `N/A`; partial snapshots never invent
  values; no preview values leak into live data.
- **Rendering**: every layout renders demo and offline data; every theme paints;
  all 67 layouts are pixel-distinct, all 20 themes are pixel-distinct; the full
  20 × 67 theme × layout matrix renders without error; ticker palette entries use
  their own background; all 25 inline designs overflow narrow widths for
  horizontal scrolling while staying a single line tall; thumbnails scale
  natively; optional custom name renders.
- **Settings**: defaults, atomic save/load roundtrip, sanitization, corrupt file
  fallback, custom name truncation/reset, favorites, XDG autostart `.desktop`
  creation/removal, invalid stored ids fallback.
- **UI / controller**: preview default, all 87 entries activated in sequence,
  themes/layouts combine independently, ticker palette selection and later theme
  re-colour, custom names/favorites persistence across controller reload,
  opacity, click-through flag, always-on-top flag, simulated drag/resize,
  geometry and visibility persistence, reset size, preview/live switching,
  refresh interval/backend configuration, settings dialog values/apply, ticker
  marquee/wheel scrolling in narrow/wide widgets, gallery open/close.
- **Gallery**: 87 cards, category filter counts, search by name/id/description/
  custom name, favorites filter + card star click, card preview selection,
  activate button/double-click, active/selected indicators, custom name
  apply/restore/restore-all, preview/live switch with offline `N/A`, gallery
  native paint snapshot, all 87 cards produce cached 2× thumbnails, single
  worker/window reuse.
- **Backend (fake Unix-socket daemon)**: live mapping of every metric section,
  live polling updates, single worker thread distinct from the GUI thread, single
  request per poll, disconnect → `OFFLINE` + `N/A`, auto-reconnect → `ONLINE`,
  preview mode stops polling without leaking sample data, GUI timer continues
  ticking while the backend errors.
- **Backend (real release daemon)**: starts `target/release/amo-monitor --daemon`
  on a private temporary socket, verifies the widget data matches the existing
  `AmoMonitor` SDK mapping (including honest `N/A` for unavailable Pi sensors),
  kills the daemon → `OFFLINE`, restarts it → automatic `ONLINE`, and confirms
  preview/live isolation. Skipped only if the release binary is not built.

### Verification results in this environment

- `QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -t tests`:
  **64 tests, OK** (Alpine Linux musl aarch64, Python 3.14, PySide6 6.12.1).
- Real X11 run under `Xvfb` with the `xcb` platform: frameless/always-on-top/
  translucent window shown, drag moved and persisted geometry, ticker overflow
  scrolling active, gallery 1220×800 rendered with 87 cards and visible cached
  thumbnails, click-through flag toggled, minimize/restore worked, state saved.
- CLI process (`main.py --mode live --socket … --gallery`) connected to the real
  backend, handled SIGTERM cleanly with exit code 0, and persisted settings.
- No vision-capable screenshot review was possible in the build environment;
  visual verification used native `grab()` renders, pixel assertions, geometry
  and state checks instead.

## CLI options

| Option | Meaning |
| --- | --- |
| `--config PATH` | Settings JSON path |
| `--socket PATH` | Unix socket of the AMO Monitor daemon |
| `--http URL` | HTTP API endpoint (takes precedence over socket) |
| `--api-key KEY` | Optional HTTP API key |
| `--mode preview\|live` | Data source (default `preview`) |
| `--gallery` | Open the Design Gallery on start |
| `--select ID` | Activate design id on start (`graphite`, `hero-split`, `classic-ticker`, …) |
| `--reset-window` | Ignore stored position/visibility/click-through, restore default size |

## Notes and constraints

- Everything on screen is native Qt: `QWidget`/`QPainter` for the widget, cards,
  thumbnails and previews; Qt layouts and QSS only for gallery/dialog chrome.
- No changes were made to the Rust backend or `python/amo_monitor/`; the app only
  imports the SDK and reads snapshots.
- `PySide6` is the sole third-party dependency.
