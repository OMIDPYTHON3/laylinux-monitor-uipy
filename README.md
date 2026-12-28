# AMO Monitor

[![CI](https://github.com/OMIDPYTHON3/laylinux-monitor-uipy/actions/workflows/ci.yml/badge.svg)](https://github.com/OMIDPYTHON3/laylinux-monitor-uipy/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/OMIDPYTHON3/laylinux-monitor-uipy)](https://github.com/OMIDPYTHON3/laylinux-monitor-uipy/releases)
![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Platform: Linux amd64 + arm64](https://img.shields.io/badge/platform-Linux%20amd64%20%7C%20arm64-lightgrey.svg)

**Linux hardware monitoring engine in Rust, with an embedded Widget Studio.**
One monitoring engine, one central sensor registry, one shared cache,
consumed through a CLI, a Unix socket IPC interface, an optional
HTTP/WebSocket API, a Python SDK, and a Rust library. Built to power
desktop widgets, system panels, monitoring scripts, and external
applications — inspired by Argus Monitor, MSI Afterburner, and RivaTuner
Statistics Server. With `--web-on`, the same binary also serves a
dependency-free **Widget Studio** at `/` for browsing, previewing and
assigning 107 named system-monitor designs (no build step, no browser
required for the engine itself).

```bash
amo-monitor --all --json
amo-monitor --cpu-temp
amo-monitor --all --watch --json --interval 1000
amo-monitor --daemon                    # Unix socket IPC, no HTTP
amo-monitor --daemon --web-on           # + HTTP API and Widget Studio at http://127.0.0.1:8765/
```

## Features

- **CPU** — total and per-core usage, temperature, package power,
  frequency, voltage, PL1/PL2 power limits (Intel RAPL), model, core count
- **GPU** — NVIDIA (`nvidia-smi`), AMD and Intel (DRM/sysfs): usage,
  temperature, hotspot, power, voltage (DRM hwmon `in0_input`; `null` on
  NVIDIA), frequency, VRAM used/total, fan, driver; multiple GPUs supported
- **RAM** — total, used, free, available, cached, buffers, swap; memory
  type and configured speed from `dmidecode` when readable (best effort)
- **Storage** — read/write throughput, IOPS, per-disk manufacturer,
  model, size and active-time percentage (`/proc/diskstats` field 12),
  filesystems
- **Widget Studio UI** — embedded, dependency-free gallery of 107 named
  designs (20 themes, 10 original layouts, 36 Layout Lab, 21 Ticker Strip
  styles, 20 curated palette × layout pairs) with search, family filters,
  preview/apply, custom names, local persistence and a live-data mode
  that auto-detects the local daemon while defaulting to preview samples
- **Network** — download/upload throughput, totals, interfaces, ping,
  latency, packet loss (real measurement)
- **Sensors** — hwmon and thermal zones: temperature, fan RPM, power,
  voltage; battery level/status/voltage/power
- **Processes** — PID, name, user, CPU %, RSS, threads, disk I/O, command
- **System** — OS, kernel, architecture, hostname, uptime, load, systemd
  services, autostart applications
- **Honest data** — unavailable sensors report `value: null` with
  `available: false`. Values are never fabricated or guessed.

## Architecture

```
          Hardware Sensors (procfs / sysfs / hwmon / nvidia-smi)
                             |
                   Rust Monitoring Engine
                             |
                    Central Sensor Registry
                             |
                      Shared Data Cache
              +--------------+--------------+
              v              v              v
             CLI        Unix Socket IPC   HTTP/WebSocket (optional)
              |              |              |
           Scripts     Python SDK     External Applications
                       Rust / C / Go / any language
```

The daemon collects hardware data **once** per interval; every client
reads the cached snapshot, so N clients never cause N hardware reads.
HTTP is never mandatory and stays off unless `--web-on` is given. The
engine works headless; when HTTP is enabled, the static Widget Studio
page (`web/`, compiled into the binary via `src/web.rs`) is served at `/`
alongside `/api/v1/*`.

## Installation

### Debian package (amd64 / arm64)

Download from [Releases](https://github.com/OMIDPYTHON3/laylinux-monitor-uipy/releases):

```bash
sudo apt install ./amo-monitor_amd64.deb     # or amo-monitor_arm64.deb
sudo systemctl enable --now amo-monitor
amo-monitor --all --json
```

### From source

```bash
git clone https://github.com/OMIDPYTHON3/laylinux-monitor-uipy.git
cd laylinux-monitor
cargo build --release
sudo sh packaging/install.sh        # installs to /opt/amo/bin/amo-monitor
sudo systemctl enable --now amo-monitor
```

| Path | Purpose |
|---|---|
| `/opt/amo/bin/amo-monitor` | binary |
| `/etc/amo-monitor/config.toml` | configuration |
| `/run/amo-monitor/monitor.sock` | Unix IPC socket |
| `amo-monitor.service` | systemd unit (least privilege, DynamicUser) |

No root is required to run the engine itself.

## CLI

```bash
# Sections
amo-monitor --all
amo-monitor --cpu
amo-monitor --gpu            # or --gpu 1 for the second GPU
amo-monitor --ram
amo-monitor --disk           # or --disk nvme0
amo-monitor --network        # or --network-interface wlan0
amo-monitor --battery --fans --temperature
amo-monitor --processes      # or --process 1234
amo-monitor --system --devices --sensors

# Individual metrics
amo-monitor --cpu-usage --cpu-temp --cpu-power --cpu-frequency
amo-monitor --cpu-voltage --cpu-pl1 --cpu-pl2 --cpu-core 0
amo-monitor --gpu-usage --gpu-temp --gpu-hotspot --gpu-power
amo-monitor --gpu-voltage --gpu-frequency --gpu-vram --gpu-fan
amo-monitor --ram-usage --ram-used --ram-free --ram-available
amo-monitor --ram-cached --ram-buffers --ram-speed --swap
amo-monitor --disk-read --disk-write --disk-iops --disk-active
amo-monitor --network-download --network-upload --network-ping
amo-monitor --fan-rpm --battery-level --uptime

# Output formats
amo-monitor --all --json                 # compact JSON
amo-monitor --all --pretty               # pretty JSON
amo-monitor --cpu --watch                # continuous, human readable
amo-monitor --all --watch --json         # JSONL stream, one object/line
amo-monitor --all --watch --interval 500 # custom interval (ms)
```

Every metric uses a consistent sensor structure with a stable ID:

```json
{
  "id": "cpu.temperature",
  "name": "CPU Temperature",
  "device_id": "cpu0",
  "value": 54.5,
  "unit": "celsius",
  "available": true,
  "timestamp": 1798410000,
  "source": "hwmon"
}
```

Discover every sensor on the machine at runtime:

```bash
amo-monitor --sensors --json
```

Full reference: [docs/CLI.md](docs/CLI.md) ·
[docs/SENSOR_REGISTRY.md](docs/SENSOR_REGISTRY.md)

## Unix Socket IPC

The primary language-independent interface. Works without HTTP.

```bash
amo-monitor --daemon
# socket: /run/amo-monitor/monitor.sock (mode 0660)
```

Newline-delimited JSON, one request per line, multiple concurrent
clients:

```json
{"action":"get","metrics":["cpu.usage","cpu.temperature","gpu.usage","ram.usage"]}
```

```json
{"timestamp":1798410000,"sensors":{"cpu.usage":42.5,"cpu.temperature":54.5,"gpu.usage":68.0,"ram.usage":65.2}}
```

Actions: `get` (selected or all metrics), `list` (sensor discovery),
`snapshot`, `processes`, `system`, `hardware`, `services`, `ping`, and
`stream` (continuous, configurable interval). Any language with Unix
sockets and JSON can implement a client — see
[docs/IPC_PROTOCOL.md](docs/IPC_PROTOCOL.md) and `examples/`
(Python, C, Go, Rust).

## Optional HTTP / WebSocket API

Disabled by default. Enabled only when explicitly requested:

```bash
amo-monitor --daemon --web-on                          # 127.0.0.1:8765
amo-monitor --daemon --web-on --host 127.0.0.1 --port 9000
```

```bash
curl http://127.0.0.1:8765/api/v1/all
curl http://127.0.0.1:8765/api/v1/cpu
curl http://127.0.0.1:8765/api/v1/cpu/temperature
curl http://127.0.0.1:8765/api/v1/sensors
# WebSocket stream: ws://127.0.0.1:8765/api/v1/stream
```

Endpoints: `health`, `all`, `cpu`, `gpu`, `ram`, `disk`, `network`,
`battery`, `fans`, `temperatures`, `processes`, `system`, `devices`,
`sensors`, `services`, plus individual metrics such as
`/api/v1/cpu/usage`, `/api/v1/gpu/voltage`, `/api/v1/ram/speed`,
`/api/v1/disk/active`, and `/api/v1/network/ping`.

**Security:** localhost binding by default; LAN binding requires explicit
`--host`. Set `AMO_API_TOKEN` to require an `X-API-Key` header:

```bash
AMO_API_TOKEN=your-secret amo-monitor --daemon --web-on --host 0.0.0.0
curl -H "X-API-Key: your-secret" http://127.0.0.1:8765/api/v1/all
```

Full reference: [docs/API.md](docs/API.md) ·
[OpenAPI](docs/openapi.json)

## Widget Studio (optional, `--web-on`)

The same binary embeds a dependency-free UI (`web/`, compiled in through
`src/web.rs`) and serves it at `/` alongside the API. Nothing extra is
installed and `--web-on` is still required.

```bash
amo-monitor --daemon --web-on
# open http://127.0.0.1:8765/
```

- **107 named designs** in five families — 20 Themes, 10 Original Layouts,
  36 Layout Lab, 21 Ticker Strip styles, and 20 Curated Pairs (named
  palette × layout combinations that complete the brief's 107-entry total
  while keeping all 87 source designs unchanged).
- **Palette and layout are separate axes**: pick a theme to re-colour the
  active layout, or a layout/ticker style to change structure. Standalone
  Ticker styles keep their own special palette until a theme is chosen.
- **Preview, apply, rename**: preview any design without committing,
  apply it, and give every design a custom name. The selected theme,
  selected design and all custom names persist in `localStorage`
  (`amo-monitor.widget.v1`).
- **Preview vs live**: opens in preview mode with the brief's sample
  values (clearly badged). Click **Live** to poll the local daemon's
  `/api/v1/all`; a custom base URL and optional `X-API-Key` token can be
  set from the data-source popover (token kept in `sessionStorage`).
  Unavailable sensors stay `null`; no production values are hardcoded.
- **Ticker Strip** stays on one line with clear gaps, compact labels,
  prominent values, secondary hardware models and horizontal scrolling in
  narrow viewports.
- **Responsive** down to phone widths with a scrollable family-chip bar,
  keyboard shortcuts (`/` search, `Esc` clear), reduced-motion support,
  and no page-level horizontal overflow.

## Native Floating Widget (PySide6, single-file binary)

`python/floating-ui/` is a native Linux desktop floating widget and design
gallery built with Python + PySide6 (`QtCore` / `QtGui` / `QtWidgets` only,
`QPainter` custom rendering — no HTML/CSS/JS, WebView, Electron or browser).

- Frameless, always-on-top, translucent, draggable, resizable floating widget
  with adjustable opacity, optional click-through, hover controls, tray support
  and persisted position/size/visibility.
- **87 designs** in four families — 20 Themes, 10 Original Layouts, 36 Layout
  Lab, 21 genuine single-line Ticker Strip styles (no Curated Pairs in the
  native app). Any theme combines with any layout.
- Native gallery: search, category filters, cached high-DPI previews, large
  preview, activate/double-click, custom names with restore, favorites,
  active/selected indicators and a Preview/Live data switch.
- Preview sample values are isolated from live data; unavailable sensors show
  `N/A` and a disconnected backend shows `OFFLINE` with automatic reconnect.
- Live polling runs in a background `QThread` using the existing Python SDK
  (`python/amo_monitor/`), so the Rust engine stays the single data source.

### One-file executable (no Python or PySide6 install needed)

Download the single-file binary for your architecture from
[Releases](https://github.com/OMIDPYTHON3/laylinux-monitor-uipy/releases):

```bash
chmod +x amo-monitor-widget-linux-amd64      # or amo-monitor-widget-linux-arm64
./amo-monitor-widget-linux-amd64
```

Each release asset is one self-contained executable with Python and PySide6
bundled. Preview mode works out of the box. For live metrics, run the AMO
Monitor daemon (see Installation above); the widget connects to the default
Unix socket `/run/amo-monitor/monitor.sock` and reconnects automatically.
Useful flags: `--gallery`, `--mode live`, `--socket PATH`, `--http URL`,
`--config PATH`, `--reset-window`.

### Run from source

```bash
cd python/floating-ui
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

See [python/floating-ui/README.md](python/floating-ui/README.md) for the full
design catalogue, settings, architecture and tests.

## Python SDK

Zero dependencies, Unix socket or HTTP transport:

```python
import sys
sys.path.insert(0, "python")
from amo_monitor import AmoMonitor

monitor = AmoMonitor()                       # Unix socket
# monitor = AmoMonitor(http="http://127.0.0.1:8765", api_key="...")

print(monitor.cpu.usage)
print(monitor.cpu.temperature)               # None when unavailable
print(monitor.cpu.power, monitor.cpu.frequency)
print(monitor.gpu.usage, monitor.gpu.temperature, monitor.gpu.hotspot)
print(monitor.ram.used, monitor.ram.free)
print(monitor.network.download, monitor.network.upload)
print(monitor.all())                         # full snapshot
print(monitor.get(["cpu.usage", "ram.usage"]))
print(monitor.sensors())                     # discovery

for sample in monitor.stream(["cpu.usage"], interval_ms=1000):
    print(sample)
```

Full reference: [docs/PYTHON_SDK.md](docs/PYTHON_SDK.md)

## Rust library

Embed the engine directly, no daemon needed:

```toml
[dependencies]
amo-monitor = { git = "https://github.com/OMIDPYTHON3/laylinux-monitor-uipy" }
```

```rust
let mut engine = amo_backend::Engine::new();
let snap = engine.snapshot_value();
println!("CPU {}%", snap["cpu"]["usage"]);

let sensors = amo_backend::registry::registry(&snap);
```

## Configuration

`/etc/amo-monitor/config.toml` (command-line arguments override it):

```toml
interval_ms = 1000
socket_path = "/run/amo-monitor/monitor.sock"
http_host = "127.0.0.1"
http_port = 8765
ping_host = "1.1.1.1"
```

## Sensor IDs

Stable identifiers shared by CLI, JSON, IPC, HTTP, WebSocket, and SDKs:

```
cpu.usage  cpu.temperature  cpu.power  cpu.frequency  cpu.voltage
cpu.pl1  cpu.pl2  cpu.cores  cpu.core<N>.usage
gpu.usage  gpu.temperature  gpu.hotspot  gpu.power  gpu.voltage
gpu.frequency  gpu.vram.used  gpu.vram.total  gpu.fan   (per-device: gpu<N>.*)
ram.usage  ram.total  ram.used  ram.free  ram.available  ram.cached
ram.buffers  ram.swap.total  ram.swap.used  ram.speed
disk.read  disk.write  disk.iops  disk.active  disk.temperature  disk.health
network.download  network.upload  network.total.rx  network.total.tx
network.ping  network.packet_loss
battery.level  battery.voltage  battery.power
fan.rpm  temperature.max  power.total  system.uptime  system.load1
hwmon.<N>  — every raw hwmon/thermal sensor, dynamically discovered
```

## Hardware support

Data sources: procfs, sysfs, hwmon, the Linux thermal subsystem,
powercap (RAPL), DRM/amdgpu (including hwmon GPU voltage), `dmidecode`
for memory type/speed when readable, and `nvidia-smi` when present.
Intel and AMD CPUs; NVIDIA, AMD, and Intel GPUs; NVMe/SATA storage;
wired and Wi-Fi interfaces; batteries and fans. AMD64 and ARM64 are both built
and tested in CI; no discrete GPU is assumed on ARM64. Optional vendor
tools are probed at runtime and never required to compile or run.

Known limitations, stated honestly:

- Disk temperature/health (SMART/NVMe) need privileged device access and
  report unavailable rather than guessed values.
- GPU hotspot and fan RPM appear only when hwmon exposes them; NVIDIA
  voltage is not reported by `nvidia-smi` and stays `null`.
- Memory type and speed require readable SMBIOS data (`dmidecode`); they
  stay `null` otherwise.
- Per-process network/GPU usage is not exposed by the kernel without
  eBPF or vendor tooling; per-process CPU/RAM/disk I/O are real.
- Ping uses the system `ping` utility against the configured host.

Details: [docs/HARDWARE_SUPPORT.md](docs/HARDWARE_SUPPORT.md)

## Security

- Never runs as root by default; systemd unit uses `DynamicUser` and
  sandboxing (`NoNewPrivileges`, `ProtectSystem=strict`, …).
- Unix socket permissions `0660`; IPC requests validated and size-capped.
- HTTP binds localhost by default, LAN only when explicitly configured,
  token authentication supported for remote access.
- No credentials in source, config, or logs. No unauthenticated
  privileged operations.

## Development

```bash
cargo build --release
cargo test --release
python3 python/tests/test_sdk.py
```

CI builds and tests Linux **amd64** and **arm64** on every push
(Rust tests, CLI smoke tests, IPC + HTTP smoke tests, Python SDK
tests). Tagging `vX.Y.Z` publishes a release with both binaries, both
Debian packages, and `SHA256SUMS`:

```
amo-monitor-linux-amd64
amo-monitor-linux-arm64
amo-monitor_amd64.deb
amo-monitor_arm64.deb
SHA256SUMS
```

## Documentation

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) — engine, registry, cache design
- [CLI.md](docs/CLI.md) — every command-line argument
- [API.md](docs/API.md) — HTTP and WebSocket endpoints
- [IPC_PROTOCOL.md](docs/IPC_PROTOCOL.md) — Unix socket protocol
- [SENSOR_REGISTRY.md](docs/SENSOR_REGISTRY.md) — every sensor ID and unit
- [PYTHON_SDK.md](docs/PYTHON_SDK.md) — Python client reference
- [INSTALL.md](docs/INSTALL.md) — installation and systemd
- [BUILD.md](docs/BUILD.md) — building from source
- [HARDWARE_SUPPORT.md](docs/HARDWARE_SUPPORT.md) — supported hardware and limits
- [openapi.json](docs/openapi.json) — OpenAPI description

## Project structure

```
src/
├── engine.rs      hardware detection + monitoring (procfs/sysfs/hwmon)
├── registry.rs    central sensor registry, stable IDs
├── web.rs         embedded Widget Studio assets + static router
├── lib.rs         Rust library interface
└── main.rs        CLI + daemon (Unix IPC, optional HTTP/WebSocket)
web/                 dependency-free Widget Studio (HTML/CSS/JS, 107 designs)
python/amo_monitor/  Python SDK
python/floating-ui/  Native PySide6 floating widget + gallery (87 designs, one-file build)
examples/            Python, C, Go, Rust clients
packaging/           systemd unit, install/uninstall scripts
docs/                full documentation
config.toml          sample configuration
```

## License

MIT
