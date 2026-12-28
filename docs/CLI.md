# CLI

Sections: `--all --cpu --gpu [N] --ram --disk [DEV] --network --battery
--fans --temperature --processes --process PID --system --devices --sensors`

Individual metrics: `--cpu-usage --cpu-temp --cpu-power --cpu-frequency
--cpu-voltage --cpu-pl1 --cpu-pl2 --cpu-cores --cpu-core N --gpu-usage
--gpu-temp --gpu-hotspot --gpu-power --gpu-voltage --gpu-frequency
--gpu-vram --gpu-fan --ram-usage --ram-used --ram-free --ram-available
--ram-cached --ram-buffers --ram-speed --swap --disk-read --disk-write
--disk-iops --disk-active --disk-temp --disk-health
--network-download --network-upload --network-total --network-ping
--network-packet-loss --network-interface IFACE --fan-rpm
--battery-level --battery-voltage --battery-power --battery-status --uptime`

Output: human text by default; `--json` compact JSON; `--pretty` pretty
JSON; `--watch [--interval MS]` continuous (JSONL with `--json`).

Daemon: `--daemon [--socket PATH] [--web-on] [--host ADDR] [--port N]
[--config PATH] [--interval MS]`. With `--web-on`, the Widget Studio UI
is served at `/` (and `/assets/*`) next to `/api/v1/*`. Run
`amo-monitor --help` for the summary.
