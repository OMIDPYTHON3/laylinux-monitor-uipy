# HTTP API (optional, --web-on)

Off by default. `amo-monitor --daemon --web-on [--host 127.0.0.1] [--port 8765]`
If `AMO_API_TOKEN` is set, `/api/*` requires header `X-API-Key: <token>`.
Static Widget Studio assets (`/`, `/index.html`, `/widget`, `/widget/`,
`/widget.html`, `/styles.css`, `/assets/*`) are not token-protected.

| Endpoint | Description |
|---|---|
| GET / | Widget Studio UI (embedded, standalone HTML/CSS/JS) |
| GET /assets/* | Widget Studio scripts and styles (embedded) |
| GET /api/v1/health | service status |
| GET /api/v1/all | full snapshot |
| GET /api/v1/cpu /gpu /ram /disk /network /battery /fans /temperatures | section |
| GET /api/v1/processes /system /devices /sensors /services | lists/info |
| GET /api/v1/cpu/usage (temperature, power, frequency, voltage, pl1, pl2) | single sensor object |
| GET /api/v1/gpu/usage (temperature, hotspot, power, voltage, frequency, vram) | single sensor |
| GET /api/v1/ram/usage (free, available, cached, speed) | single sensor |
| GET /api/v1/disk/active (read, write, iops) | single sensor |
| GET /api/v1/network/download (upload, ping) | single sensor |
| GET /api/v1/stream | WebSocket stream (SSE fallback without upgrade) |

Single-sensor responses use the registry shape:
`{"id":"cpu.temperature","name":"CPU Temperature","device_id":"cpu0","value":54.5,"unit":"celsius","available":true,"timestamp":1798410000,"source":"hwmon"}`
Unavailable sensors: `"value":null,"available":false`. Never fake values.
WebSocket: connect to `ws://127.0.0.1:8765/api/v1/stream`; server pushes
one snapshot JSON text frame per collection interval.

Snapshot additions used by the widgets:

- `gpu[].voltage` — GPU core voltage in volts (DRM hwmon, `null` if
  unavailable or on NVIDIA).
- `memory.type` and `memory.freq_mhz` — SMBIOS memory type string and
  configured speed in MHz (`null` when `dmidecode` is unreadable).
- `disk.devices[].manufacturer` and `disk.devices[].active_percent` —
  sysfs vendor string and I/O-active time percentage for each disk.

The embedded Widget Studio calls `/api/v1/all` from the browser when the
user switches from Preview to Live; it also supports a custom base URL
and optional API token entered in the UI.
