# Hardware Support

Sources: procfs (/proc/stat, meminfo, diskstats, net/dev, per-process),
sysfs (cpufreq, powercap RAPL PL1/PL2, drm/amdgpu gpu_busy_percent +
VRAM, device/vendor, power_supply battery, thermal zones), hwmon
(temperature, fan, power, voltage — including DRM GPU `in0_input` for
GPU voltage), dmidecode (`-t 17` SMBIOS memory type and configured
speed, cached and best effort), nvidia-smi when present
(usage/temp/power/VRAM/fan/driver). Intel/AMD CPU, NVIDIA/AMD/Intel
GPU, NVMe/SATA disks, wired/Wi-Fi interfaces, batteries, fans.

Known limitations, stated honestly:
- Disk temperature/health (SMART/NVMe) need privileged device access and
  are reported unavailable rather than guessed.
- Disk active-time percentage comes from `/proc/diskstats` field 12
  (`io_ms` deltas); it measures I/O-busy time, not queue depth.
- GPU hotspot/fan RPM appear only when hwmon exposes them; NVIDIA core
  voltage is not exposed by `nvidia-smi` and stays `null`.
- Memory type/speed need readable SMBIOS data via `dmidecode`; without
  it `memory.type` and `memory.freq_mhz` stay `null` (never guessed).
- Per-process network/GPU usage is not exposed by the kernel without
  eBPF/vendor tooling; process CPU/RAM/disk I/O are real.
- Ping uses the system ping utility against the configured host.
- ARM64 works the same; no discrete GPU is assumed.
