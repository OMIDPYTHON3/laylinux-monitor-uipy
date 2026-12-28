"""Snapshot mapping and human-readable formatting shared by every design.

The Rust backend snapshot is the only source of live values. Preview data is
produced exclusively by :func:`demo_snapshot` and is never merged into a live
snapshot.
"""

from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

NA = "N/A"
GIB = 1024 ** 3


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def clamp(n: Any) -> float:
    if not is_num(n):
        return 0.0
    return max(0.0, min(100.0, float(n)))


def trim(n: float, digits: int) -> str:
    if not is_num(n):
        return NA
    s = f"{float(n):.{digits}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    if s in ("-0", ""):
        s = "0"
    return s


def fmt_rate(bps: Any) -> str:
    if not is_num(bps):
        return NA
    bps = float(bps)
    a = abs(bps)
    k = 1024.0
    for unit, size in (("GB/s", k * k * k), ("MB/s", k * k), ("KB/s", k), ("B/s", 1.0)):
        if a >= size or unit == "B/s":
            n = bps / size
            d = 0 if abs(n) >= 100 else 1 if abs(n) >= 10 else 2
            return f"{trim(n, d)} {unit}"
    return NA


def fmt_ghz(mhz: Any) -> str:
    if not is_num(mhz):
        return NA
    mhz = float(mhz)
    if mhz >= 1000:
        return f"{trim(mhz / 1000.0, 2)} GHz"
    return f"{int(round(mhz))} MHz"


def fmt_temp(c: Any) -> str:
    if not is_num(c):
        return NA
    return f"{int(round(float(c)))}°C"


def fmt_power(w: Any) -> str:
    if not is_num(w):
        return NA
    w = float(w)
    if abs(w) >= 100:
        return f"{int(round(w))} W"
    return f"{trim(w, 1)} W"


def fmt_volt(v: Any) -> str:
    if not is_num(v):
        return NA
    return f"{float(v):.3f} V"


def fmt_pct(v: Any) -> str:
    if not is_num(v):
        return NA
    return f"{int(round(clamp(v)))}%"


def gb_num(b: Any) -> str:
    if not is_num(b):
        return NA
    return trim(float(b) / GIB, 1)


def fmt_used_total(used: Any, total: Any) -> str:
    if not is_num(used) or not is_num(total):
        return NA
    return f"{gb_num(used)}/{gb_num(total)} GB"


def pct_of(used: Any, total: Any) -> Optional[float]:
    if is_num(used) and is_num(total) and float(total) > 0:
        return clamp(float(used) / float(total) * 100.0)
    return None


def short_cpu_model(name: Any) -> str:
    s = str(name or "").strip()
    if not s:
        return NA
    m = re.search(r"i[3579][- ]?\d{4,5}[A-Z]{0,3}", s, re.I)
    if m:
        return re.sub(r"\s+", "-", m.group(0))
    m = re.search(r"Ryzen\s+(?:AI\s+)?\d\s+\w+\s+\d{3,4}[A-Z]*", s, re.I)
    if m:
        return re.sub(r"\s+", " ", m.group(0))
    return s[:23] + "…" if len(s) > 24 else s


def short_gpu_model(name: Any) -> str:
    s = str(name or "").strip()
    if not s:
        return NA
    m = (re.search(r"(?:RTX|GTX|RX)\s*\d{3,4}(?:\s?(?:Ti|SUPER|XTX|XT))?", s, re.I)
         or re.search(r"(?:Arc|Quadro|Tesla)\s*[A-Z]?\d{3,4}", s, re.I))
    if m:
        out = re.sub(r"\s+", " ", m.group(0)).upper()
        out = re.sub(r"\bTI\b", "Ti", out)
        out = re.sub(r"\bSUPER\b", "Super", out)
        return out
    cleaned = re.sub(
        r"NVIDIA|GeForce|AMD|Intel\(R\)|Radeon(?:\(TM\))?|Graphics", "", s, flags=re.I
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    out = cleaned or s
    return out[:23] + "…" if len(out) > 24 else out


def combine_disk(dev: dict) -> str:
    man = str(dev.get("manufacturer") or dev.get("vendor") or "").strip()
    model = str(dev.get("model") or dev.get("name") or "").strip()
    if not model:
        return man or NA
    if not man or re.match(r"^(ata|nvme|scsi|usb)$", man, re.I) or man.lower() in model.lower():
        return model
    return f"{man} {model}"


def truncate(s: Any, n: int) -> str:
    s = str(s or "")
    if s == NA:
        return s
    return s[: n - 1] + "…" if len(s) > n else s


def time_label(ts: Any) -> str:
    if is_num(ts):
        sec = float(ts) / 1000.0 if float(ts) > 1e12 else float(ts)
    else:
        sec = time.time()
    try:
        return datetime.fromtimestamp(sec).strftime("%H:%M:%S")
    except (OverflowError, OSError, ValueError):
        return "--:--:--"


@dataclass(frozen=True)
class CpuData:
    model: str
    model_short: str
    usage: Optional[float]
    usage_pct: float
    usage_text: str
    clock: str
    temp: str
    power: str
    voltage: str
    cores: Optional[int]


@dataclass(frozen=True)
class GpuData:
    present: bool
    model: str
    model_short: str
    usage_pct: float
    usage_text: str
    clock: str
    temp: str
    power: str
    voltage: str


@dataclass(frozen=True)
class RamData:
    used_total: str
    pct_value: float
    pct_text: str
    type_freq: str


@dataclass(frozen=True)
class SwapData:
    used_total: str
    pct_value: float
    pct_text: str


@dataclass(frozen=True)
class NetData:
    up: str
    down: str
    up_num: Optional[float]
    down_num: Optional[float]


@dataclass(frozen=True)
class DiskData:
    model: str
    model_short: str
    active: str
    active_pct: float
    read: str
    write: str


@dataclass(frozen=True)
class PowerData:
    pl1: str
    pl2: str


@dataclass(frozen=True)
class DesignData:
    status: str
    updated_label: str
    updated_ts: Any
    cpu: CpuData
    gpu: GpuData
    ram: RamData
    swap: SwapData
    net: NetData
    disk: DiskData
    power: PowerData

    @property
    def online(self) -> bool:
        return self.status == "ONLINE"


def _num_map(sensors: dict, key: str) -> Optional[float]:
    value = sensors.get(key)
    return float(value) if is_num(value) else None


def _hardware_cpu_model(hardware: Optional[dict]) -> str:
    if not isinstance(hardware, dict):
        return NA
    cpu = hardware.get("cpu")
    if isinstance(cpu, dict):
        model = str(cpu.get("model") or "").strip()
        if model:
            return model
    system = hardware.get("system")
    if isinstance(system, dict):
        model = str(system.get("cpu_model") or "").strip()
        if model:
            return model
    return NA


def _hardware_gpu_model(hardware: Optional[dict]) -> str:
    """Return a real GPU model only; placeholder 'GPU cardN' entries are ignored."""
    if not isinstance(hardware, dict):
        return NA
    gpus = hardware.get("gpu")
    if not isinstance(gpus, list):
        return NA
    for gpu in gpus:
        if not isinstance(gpu, dict):
            continue
        name = str(gpu.get("name") or "").strip()
        if not name or re.match(r"^GPU\s*card\d*$", name, re.I):
            continue
        # Require at least one real hardware attribute besides the placeholder name.
        has_real = any(is_num(gpu.get(k)) for k in (
            "usage", "temp", "power_w", "voltage", "freq_mhz", "vram_total",
            "vram_used", "hotspot", "fan_rpm",
        ))
        if has_real:
            return name
    return NA


def _hardware_disk(hardware: Optional[dict]) -> str:
    if not isinstance(hardware, dict):
        return NA
    disks = hardware.get("disks")
    if not isinstance(disks, list):
        return NA
    real = [d for d in disks if isinstance(d, dict)]
    if not real:
        return NA
    dev = next((d for d in real if not d.get("removable")), real[0])
    return combine_disk(dev)


def _map_stream(snap: dict, sensors: dict, hardware: Optional[dict] = None) -> DesignData:
    """Map the flat ``{id: value|null}`` registry map from ``stream``/``get``."""
    cpu_usage = _num_map(sensors, "cpu.usage")
    cpu_freq = _num_map(sensors, "cpu.frequency")
    cpu_temp = _num_map(sensors, "cpu.temperature")
    cpu_power = _num_map(sensors, "cpu.power")
    cpu_volt = _num_map(sensors, "cpu.voltage")
    cpu_cores = _num_map(sensors, "cpu.cores")
    if cpu_cores is None and isinstance(hardware, dict):
        hc = hardware.get("cpu")
        if isinstance(hc, dict) and is_num(hc.get("cores")):
            cpu_cores = float(hc["cores"])

    cpu_model = _hardware_cpu_model(hardware)

    gpu_keys = ("usage", "temperature", "hotspot", "power", "voltage", "frequency",
                "vram.used", "vram.total", "fan")
    prefix = "gpu."
    if not any(k in sensors for k in (prefix + x for x in gpu_keys)):
        if any(("gpu0." + x) in sensors for x in gpu_keys):
            prefix = "gpu0."
    gpu_raw = {k: _num_map(sensors, prefix + k) for k in gpu_keys}
    has_gpu = any(v is not None for v in gpu_raw.values())
    gpu_model = _hardware_gpu_model(hardware) if has_gpu else NA

    ram_total = _num_map(sensors, "ram.total")
    ram_used = _num_map(sensors, "ram.used")
    ram_usage = _num_map(sensors, "ram.usage")
    if ram_usage is None:
        ram_usage = pct_of(ram_used, ram_total)
    ram_speed = _num_map(sensors, "ram.speed")
    type_freq = f"{int(round(ram_speed))} MHz" if ram_speed is not None else NA

    swap_total = _num_map(sensors, "ram.swap.total")
    swap_used = _num_map(sensors, "ram.swap.used")
    swap_pct = pct_of(swap_used, swap_total)

    net_down = _num_map(sensors, "network.download")
    net_up = _num_map(sensors, "network.upload")

    disk_read = _num_map(sensors, "disk.read")
    disk_write = _num_map(sensors, "disk.write")
    disk_active = _num_map(sensors, "disk.active")
    disk_model = _hardware_disk(hardware)

    ts = snap.get("timestamp")
    if ts is None:
        ts = snap.get("ts")
    return DesignData(
        status="ONLINE",
        updated_label=time_label(ts),
        updated_ts=ts,
        cpu=CpuData(
            model=cpu_model,
            model_short=short_cpu_model(cpu_model) if cpu_model != NA else NA,
            usage=cpu_usage,
            usage_pct=clamp(cpu_usage),
            usage_text=fmt_pct(cpu_usage),
            clock=fmt_ghz(cpu_freq),
            temp=fmt_temp(cpu_temp),
            power=fmt_power(cpu_power),
            voltage=fmt_volt(cpu_volt),
            cores=int(cpu_cores) if cpu_cores is not None else None,
        ),
        gpu=GpuData(
            present=has_gpu,
            model=gpu_model,
            model_short=short_gpu_model(gpu_model) if gpu_model != NA else NA,
            usage_pct=clamp(gpu_raw["usage"]) if has_gpu else 0.0,
            usage_text=fmt_pct(gpu_raw["usage"]) if has_gpu else NA,
            clock=fmt_ghz(gpu_raw["frequency"]) if has_gpu else NA,
            temp=fmt_temp(gpu_raw["temperature"]) if has_gpu else NA,
            power=fmt_power(gpu_raw["power"]) if has_gpu else NA,
            voltage=fmt_volt(gpu_raw["voltage"]) if has_gpu else NA,
        ),
        ram=RamData(
            used_total=fmt_used_total(ram_used, ram_total),
            pct_value=clamp(ram_usage),
            pct_text=fmt_pct(ram_usage),
            type_freq=type_freq,
        ),
        swap=SwapData(
            used_total=fmt_used_total(swap_used, swap_total),
            pct_value=clamp(swap_pct),
            pct_text=fmt_pct(swap_pct),
        ),
        net=NetData(
            up=fmt_rate(net_up),
            down=fmt_rate(net_down),
            up_num=net_up,
            down_num=net_down,
        ),
        disk=DiskData(
            model=disk_model,
            model_short=truncate(disk_model, 24),
            active=fmt_pct(disk_active),
            active_pct=clamp(disk_active),
            read=fmt_rate(disk_read),
            write=fmt_rate(disk_write),
        ),
        power=PowerData(
            pl1=fmt_power(_num_map(sensors, "cpu.pl1")),
            pl2=fmt_power(_num_map(sensors, "cpu.pl2")),
        ),
    )


def map_snapshot(snap: Optional[dict], online: bool = True,
                 hardware: Optional[dict] = None) -> DesignData:
    """Map a raw stream/registry payload or legacy snapshot to display values.

    The live Unix-socket stream yields ``{"timestamp": ..., "sensors": {id: value}}``;
    those registry IDs are mapped directly.  Missing or null fields become ``N/A``;
    nothing is fabricated.  ``hardware`` supplies model names from the existing
    hardware API and is optional.
    """
    if not isinstance(snap, dict) or not online:
        return _offline_data()

    sensors = snap.get("sensors")
    if isinstance(sensors, dict):
        return _map_stream(snap, sensors, hardware)

    cpu = snap.get("cpu") or {}
    mem = snap.get("memory") or {}
    gpus = snap.get("gpu") if isinstance(snap.get("gpu"), list) else []
    gpu = gpus[0] if gpus and isinstance(gpus[0], dict) else {}
    net = snap.get("network") or {}
    disk = snap.get("disk") or {}
    devices = disk.get("devices") if isinstance(disk.get("devices"), list) else []
    dev = next((x for x in devices if isinstance(x, dict) and not x.get("removable")), None)
    if dev is None and devices:
        dev = devices[0] if isinstance(devices[0], dict) else {}

    has_gpu = bool(gpus)
    cpu_model = str(cpu.get("model") or "").strip() or _hardware_cpu_model(hardware)
    gpu_model = (str(gpu.get("name") or "").strip() or NA) if has_gpu else NA

    ram_pct = pct_of(mem.get("used"), mem.get("total"))
    swap_pct = pct_of(mem.get("swap_used"), mem.get("swap_total"))
    mem_type = str(mem.get("type") or mem.get("memory_type") or "").strip()
    mem_freq = mem.get("freq_mhz") or mem.get("memory_freq_mhz") or mem.get("speed_mhz")
    type_parts = []
    if mem_type:
        type_parts.append(mem_type)
    if is_num(mem_freq):
        type_parts.append(f"{int(round(float(mem_freq)))} MHz")
    type_freq = " ".join(type_parts) if type_parts else NA

    disk_model = combine_disk(dev) if dev else _hardware_disk(hardware)
    if not isinstance(dev, dict):
        dev = {}

    ts = snap.get("ts")
    return DesignData(
        status="ONLINE",
        updated_label=time_label(ts),
        updated_ts=ts,
        cpu=CpuData(
            model=cpu_model,
            model_short=short_cpu_model(cpu_model) if cpu_model != NA else NA,
            usage=float(cpu["usage"]) if is_num(cpu.get("usage")) else None,
            usage_pct=clamp(cpu.get("usage")),
            usage_text=fmt_pct(cpu.get("usage")),
            clock=fmt_ghz(cpu.get("freq_mhz")),
            temp=fmt_temp(cpu.get("temp")),
            power=fmt_power(cpu.get("power_w")),
            voltage=fmt_volt(cpu.get("voltage")),
            cores=int(cpu["count"]) if is_num(cpu.get("count")) else None,
        ),
        gpu=GpuData(
            present=has_gpu,
            model=gpu_model,
            model_short=short_gpu_model(gpu_model) if gpu_model != NA else NA,
            usage_pct=clamp(gpu.get("usage")) if has_gpu else 0.0,
            usage_text=fmt_pct(gpu.get("usage")) if has_gpu else NA,
            clock=fmt_ghz(gpu.get("freq_mhz")) if has_gpu else NA,
            temp=fmt_temp(gpu.get("temp")) if has_gpu else NA,
            power=fmt_power(gpu.get("power_w")) if has_gpu else NA,
            voltage=fmt_volt(gpu.get("voltage")) if has_gpu else NA,
        ),
        ram=RamData(
            used_total=fmt_used_total(mem.get("used"), mem.get("total")),
            pct_value=clamp(ram_pct),
            pct_text=fmt_pct(ram_pct),
            type_freq=type_freq,
        ),
        swap=SwapData(
            used_total=fmt_used_total(mem.get("swap_used"), mem.get("swap_total")),
            pct_value=clamp(swap_pct),
            pct_text=fmt_pct(swap_pct),
        ),
        net=NetData(
            up=fmt_rate(net.get("up_bps")),
            down=fmt_rate(net.get("down_bps")),
            up_num=float(net["up_bps"]) if is_num(net.get("up_bps")) else None,
            down_num=float(net["down_bps"]) if is_num(net.get("down_bps")) else None,
        ),
        disk=DiskData(
            model=disk_model,
            model_short=truncate(disk_model, 24),
            active=fmt_pct(dev.get("active_percent")),
            active_pct=clamp(dev.get("active_percent")),
            read=fmt_rate(disk.get("read_bps")),
            write=fmt_rate(disk.get("write_bps")),
        ),
        power=PowerData(
            pl1=fmt_power(cpu.get("pl1_w")),
            pl2=fmt_power(cpu.get("pl2_w")),
        ),
    )


def _offline_data() -> DesignData:
    return DesignData(
        status="OFFLINE",
        updated_label=time_label(None),
        updated_ts=None,
        cpu=CpuData(NA, NA, None, 0.0, NA, NA, NA, NA, NA, None),
        gpu=GpuData(False, NA, NA, 0.0, NA, NA, NA, NA, NA),
        ram=RamData(NA, 0.0, NA, NA),
        swap=SwapData(NA, 0.0, NA),
        net=NetData(NA, NA, None, None),
        disk=DiskData(NA, NA, NA, 0.0, NA, NA),
        power=PowerData(NA, NA),
    )


def offline_data() -> DesignData:
    return _offline_data()


def demo_snapshot() -> dict:
    """Preview-only sample values from the design handoff.

    Never used to fill live data; every field matches the requested sample.
    """
    return {
        "ts": int(time.time() * 1000),
        "version": "preview",
        "cpu": {
            "model": "i5-12400", "usage": 50, "freq_mhz": 3800, "temp": 44,
            "power_w": 34, "voltage": 1.182, "pl1_w": 60, "pl2_w": 90, "count": 6,
        },
        "gpu": [{
            "name": "RTX 3080", "usage": 99, "freq_mhz": 2100, "temp": 66,
            "power_w": 77, "voltage": 1.011,
        }],
        "memory": {
            "total": 16 * GIB, "used": 12 * GIB,
            "swap_total": 2 * GIB, "swap_used": 1 * GIB,
            "type": "DDR4", "freq_mhz": 3200,
        },
        "network": {"up_bps": 108 * 1024, "down_bps": 451 * 1024},
        "disk": {
            "read_bps": 50 * 1048576, "write_bps": 10 * 1048576,
            "devices": [{
                "name": "nvme0n1", "manufacturer": "Samsung",
                "model": "980 PRO", "active_percent": 35,
            }],
        },
    }


def demo_data() -> DesignData:
    return map_snapshot(demo_snapshot(), online=True)


def map_stream_snapshot(snap: Optional[dict], online: bool = True,
                        hardware: Optional[dict] = None) -> DesignData:
    """Explicit alias used by the streaming worker path."""
    return map_snapshot(snap, online=online, hardware=hardware)
