# Sensor Registry

Stable IDs (discover all at runtime: `amo-monitor --sensors --json`):

cpu.usage, cpu.temperature, cpu.power, cpu.frequency, cpu.voltage,
cpu.pl1, cpu.pl2, cpu.cores, cpu.core<N>.usage
gpu.usage, gpu.temperature, gpu.hotspot, gpu.power, gpu.voltage,
gpu.frequency, gpu.vram.used, gpu.vram.total, gpu.fan
(per-device: gpu<N>.*; gpu.* aliases gpu0)
ram.usage, ram.total, ram.used, ram.free, ram.available, ram.cached,
ram.buffers, ram.swap.total, ram.swap.used, ram.speed
disk.read, disk.write, disk.iops, disk.active, disk.temperature,
disk.health
network.download, network.upload, network.total.rx, network.total.tx,
network.ping, network.packet_loss
battery.level, battery.voltage, battery.power
fan.rpm, temperature.max, power.total, system.uptime, system.load1
hwmon.<N> — every raw hwmon/thermal sensor, dynamically discovered

Every entry: id, name, device_id, value, unit, available, timestamp,
source. Unavailable = value null + available false. Units: percent,
celsius, watt, megahertz, volt, bytes, bytes_per_second, rpm,
milliseconds, seconds, count, operations_per_second.

Notes on newer sensors:

- `gpu.voltage` — from DRM hwmon (`in0_input`, millivolts scaled to
  volts). NVIDIA's `nvidia-smi` does not expose core voltage, so the
  value is `null`/unavailable for those GPUs rather than guessed.
- `ram.speed` — configured memory speed in MHz from SMBIOS via
  `dmidecode -t 17` (cached after first readable call); `null` when
  SMBIOS is not readable or the machine exposes no DIMM entries.
  The full snapshot also carries `memory.type` (e.g. `DDR4`) and
  `memory.freq_mhz`.
- `disk.active` — percentage of wall time the first disk had I/O in
  flight, derived from `/proc/diskstats` field 12 (`io_ms`) deltas.
  Each entry in `disk.devices[]` carries `manufacturer` (from sysfs
  `device/vendor` when available) and `active_percent`.
