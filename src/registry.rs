//! Central sensor registry: every metric has a stable ID and a uniform
//! shape, shared by CLI, JSON, Unix IPC, HTTP, WebSocket and the SDKs.
//!
//! ```json
//! {"id":"cpu.temperature","name":"CPU Temperature","device_id":"cpu0",
//!  "value":54.5,"unit":"celsius","available":true,
//!  "timestamp":1798410000,"source":"hwmon"}
//! ```
//! Unavailable sensors keep their entry with `"value":null,
//! "available":false` — values are never fabricated.

use serde_json::{json, Value};

fn sensor(id: &str, name: &str, device: &str, value: Option<f64>,
          unit: &str, ts: u64, source: &str) -> Value {
    json!({
        "id": id, "name": name, "device_id": device,
        "value": value, "unit": unit,
        "available": value.is_some(),
        "timestamp": ts, "source": source,
    })
}
fn f(snap: &Value, path: &str) -> Option<f64> {
    snap.pointer(path).and_then(|v| v.as_f64())
}

/// Build the full registry from one engine snapshot.
pub fn registry(snap: &Value) -> Vec<Value> {
    let ts = snap.get("ts").and_then(|v| v.as_u64()).unwrap_or(0) / 1000;
    let mut out = Vec::new();
    // CPU
    out.push(sensor("cpu.usage", "CPU Usage", "cpu0",
        f(snap, "/cpu/usage"), "percent", ts, "procfs"));
    out.push(sensor("cpu.temperature", "CPU Temperature", "cpu0",
        f(snap, "/cpu/temp"), "celsius", ts, "hwmon"));
    out.push(sensor("cpu.power", "CPU Package Power", "cpu0",
        f(snap, "/cpu/power_w"), "watt", ts, "hwmon"));
    out.push(sensor("cpu.frequency", "CPU Frequency", "cpu0",
        f(snap, "/cpu/freq_mhz"), "megahertz", ts, "sysfs"));
    out.push(sensor("cpu.voltage", "CPU Voltage", "cpu0",
        f(snap, "/cpu/voltage"), "volt", ts, "hwmon"));
    out.push(sensor("cpu.pl1", "CPU PL1 Power Limit", "cpu0",
        f(snap, "/cpu/pl1_w"), "watt", ts, "powercap"));
    out.push(sensor("cpu.pl2", "CPU PL2 Power Limit", "cpu0",
        f(snap, "/cpu/pl2_w"), "watt", ts, "powercap"));
    out.push(sensor("cpu.cores", "CPU Core Count", "cpu0",
        f(snap, "/cpu/count"), "count", ts, "procfs"));
    if let Some(cores) = snap.pointer("/cpu/cores").and_then(|v| v.as_array()) {
        for (i, c) in cores.iter().enumerate() {
            out.push(sensor(&format!("cpu.core{}.usage", i),
                &format!("CPU Core {} Usage", i), &format!("cpu{}", i),
                c.as_f64(), "percent", ts, "procfs"));
        }
    }
    // GPU (per device; gpu.* aliases point at gpu0 for convenience)
    let gpus = snap.get("gpu").and_then(|v| v.as_array()).cloned().unwrap_or_default();
    if gpus.is_empty() {
        for (id, name, unit) in [
            ("gpu.usage", "GPU Usage", "percent"),
            ("gpu.temperature", "GPU Temperature", "celsius"),
            ("gpu.hotspot", "GPU Hotspot", "celsius"),
            ("gpu.power", "GPU Power", "watt"),
            ("gpu.voltage", "GPU Voltage", "volt"),
            ("gpu.frequency", "GPU Frequency", "megahertz"),
            ("gpu.vram.used", "GPU VRAM Used", "bytes"),
            ("gpu.vram.total", "GPU VRAM Total", "bytes"),
            ("gpu.fan", "GPU Fan", "rpm"),
        ] {
            out.push(sensor(id, name, "gpu0", None, unit, ts, "none"));
        }
    }
    for (i, g) in gpus.iter().enumerate() {
        let dev = format!("gpu{}", i);
        let g_ = |k: &str| g.get(k).and_then(|v| v.as_f64());
        let fields: [(&str, &str, Option<f64>, &str); 9] = [
            ("usage", "GPU Usage", g_("usage"), "percent"),
            ("temperature", "GPU Temperature", g_("temp"), "celsius"),
            ("hotspot", "GPU Hotspot", g_("hotspot"), "celsius"),
            ("power", "GPU Power", g_("power_w"), "watt"),
            ("voltage", "GPU Voltage", g_("voltage"), "volt"),
            ("frequency", "GPU Frequency", g_("freq_mhz"), "megahertz"),
            ("vram.used", "GPU VRAM Used", g_("vram_used"), "bytes"),
            ("vram.total", "GPU VRAM Total", g_("vram_total"), "bytes"),
            ("fan", "GPU Fan", g_("fan_rpm"), "rpm"),
        ];
        for (suffix, name, value, unit) in fields {
            out.push(sensor(&format!("gpu{}.{}", i, suffix), name, &dev,
                value, unit, ts, "sysfs/nvidia-smi"));
            if i == 0 {
                out.push(sensor(&format!("gpu.{}", suffix), name, &dev,
                    value, unit, ts, "sysfs/nvidia-smi"));
            }
        }
    }
    // RAM
    let mem_total = f(snap, "/memory/total").unwrap_or(0.0);
    let mem_used = f(snap, "/memory/used").unwrap_or(0.0);
    out.push(sensor("ram.usage", "RAM Usage", "ram0",
        if mem_total > 0.0 { Some(mem_used / mem_total * 100.0) } else { None },
        "percent", ts, "procfs"));
    for (id, name, path) in [
        ("ram.total", "RAM Total", "/memory/total"),
        ("ram.used", "RAM Used", "/memory/used"),
        ("ram.free", "RAM Free", "/memory/free"),
        ("ram.available", "RAM Available", "/memory/available"),
        ("ram.cached", "RAM Cached", "/memory/cached"),
        ("ram.buffers", "RAM Buffers", "/memory/buffers"),
        ("ram.swap.total", "Swap Total", "/memory/swap_total"),
        ("ram.swap.used", "Swap Used", "/memory/swap_used"),
    ] {
        out.push(sensor(id, name, "ram0", f(snap, path), "bytes", ts, "procfs"));
    }
    out.push(sensor("ram.speed", "RAM Speed", "ram0",
        f(snap, "/memory/freq_mhz"), "megahertz", ts, "dmidecode"));
    // Disk
    out.push(sensor("disk.read", "Disk Read Throughput", "disk0",
        f(snap, "/disk/read_bps"), "bytes_per_second", ts, "procfs"));
    out.push(sensor("disk.write", "Disk Write Throughput", "disk0",
        f(snap, "/disk/write_bps"), "bytes_per_second", ts, "procfs"));
    out.push(sensor("disk.iops", "Disk IOPS", "disk0",
        f(snap, "/disk/iops"), "operations_per_second", ts, "procfs"));
    out.push(sensor("disk.active", "Disk Active Time", "disk0",
        f(snap, "/disk/devices/0/active_percent"), "percent", ts, "procfs"));
    out.push(sensor("disk.temperature", "Disk Temperature", "disk0",
        None, "celsius", ts, "none"));
    out.push(sensor("disk.health", "Disk Health", "disk0",
        None, "percent", ts, "none"));
    // Network
    out.push(sensor("network.download", "Network Download", "net0",
        f(snap, "/network/down_bps"), "bytes_per_second", ts, "procfs"));
    out.push(sensor("network.upload", "Network Upload", "net0",
        f(snap, "/network/up_bps"), "bytes_per_second", ts, "procfs"));
    out.push(sensor("network.total.rx", "Network Total Received", "net0",
        f(snap, "/network/rx_total"), "bytes", ts, "procfs"));
    out.push(sensor("network.total.tx", "Network Total Transmitted", "net0",
        f(snap, "/network/tx_total"), "bytes", ts, "procfs"));
    out.push(sensor("network.ping", "Network Ping", "net0",
        None, "milliseconds", ts, "on-demand"));
    out.push(sensor("network.packet_loss", "Network Packet Loss", "net0",
        None, "percent", ts, "on-demand"));
    // Battery / fan / temperature / power
    let bat = snap.get("battery").and_then(|b| b.get(0)).cloned().unwrap_or(Value::Null);
    let b_ = |k: &str| bat.get(k).and_then(|v| v.as_f64());
    out.push(sensor("battery.level", "Battery Level", "battery0",
        b_("percent"), "percent", ts, "sysfs"));
    out.push(sensor("battery.voltage", "Battery Voltage", "battery0",
        b_("voltage"), "volt", ts, "sysfs"));
    out.push(sensor("battery.power", "Battery Power", "battery0",
        b_("power_w"), "watt", ts, "sysfs"));
    let sensors = snap.get("sensors").and_then(|v| v.as_array())
        .cloned().unwrap_or_default();
    let max_fan = sensors.iter()
        .filter(|s| s.get("kind").and_then(|v| v.as_str()) == Some("fan"))
        .filter_map(|s| s.get("value").and_then(|v| v.as_f64()))
        .fold(None::<f64>, |a, v| Some(a.map_or(v, |a| a.max(v))));
    out.push(sensor("fan.rpm", "Fan Speed", "fan0", max_fan, "rpm", ts, "hwmon"));
    let max_temp = sensors.iter()
        .filter(|s| s.get("kind").and_then(|v| v.as_str()) == Some("temperature"))
        .filter_map(|s| s.get("value").and_then(|v| v.as_f64()))
        .fold(None::<f64>, |a, v| Some(a.map_or(v, |a| a.max(v))));
    out.push(sensor("temperature.max", "Maximum Temperature", "thermal0",
        max_temp, "celsius", ts, "hwmon"));
    out.push(sensor("power.total", "Total Power", "power0",
        f(snap, "/power_w"), "watt", ts, "hwmon"));
    out.push(sensor("system.uptime", "System Uptime", "system0",
        f(snap, "/uptime"), "seconds", ts, "procfs"));
    out.push(sensor("system.load1", "Load Average 1m", "system0",
        f(snap, "/load/0"), "load", ts, "procfs"));
    // every raw hwmon/thermal sensor, discoverable dynamically
    for (i, s) in sensors.iter().enumerate() {
        let name = s.get("name").and_then(|v| v.as_str()).unwrap_or("sensor");
        let kind = s.get("kind").and_then(|v| v.as_str()).unwrap_or("");
        let unit = match kind {
            "temperature" => "celsius", "fan" => "rpm",
            "power" => "watt", "voltage" => "volt", _ => "",
        };
        out.push(sensor(&format!("hwmon.{}", i), name, &format!("hwmon{}", i),
            s.get("value").and_then(|v| v.as_f64()), unit, ts, "hwmon"));
    }
    out
}

/// Look up selected sensor IDs; unknown IDs return an unavailable entry.
pub fn select(snap: &Value, ids: &[String]) -> Vec<Value> {
    let all = registry(snap);
    let ts = snap.get("ts").and_then(|v| v.as_u64()).unwrap_or(0) / 1000;
    ids.iter().map(|id| {
        all.iter().find(|s| s.get("id").and_then(|v| v.as_str()) == Some(id))
            .cloned()
            .unwrap_or_else(|| json!({
                "id": id, "name": id, "device_id": null, "value": null,
                "unit": null, "available": false, "timestamp": ts,
                "source": "none", "error": "unknown sensor id",
            }))
    }).collect()
}

/// Compact `{id: value}` map for IPC responses.
pub fn values_map(snap: &Value, ids: Option<&[String]>) -> Value {
    let list = match ids {
        Some(ids) => select(snap, ids),
        None => registry(snap),
    };
    let mut map = serde_json::Map::new();
    for s in list {
        if let Some(id) = s.get("id").and_then(|v| v.as_str()) {
            map.insert(id.to_string(),
                s.get("value").cloned().unwrap_or(Value::Null));
        }
    }
    Value::Object(map)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn registry_has_stable_ids_and_nulls() {
        let snap = json!({"ts": 1798410000000u64,
            "cpu": {"usage": 42.5, "cores": [10.0, 20.0], "count": 2},
            "memory": {"total": 1000, "used": 500},
            "gpu": [], "sensors": [], "battery": []});
        let reg = registry(&snap);
        let get = |id: &str| reg.iter()
            .find(|s| s["id"] == id).cloned().unwrap();
        assert_eq!(get("cpu.usage")["value"], 42.5);
        assert_eq!(get("cpu.usage")["available"], true);
        assert_eq!(get("cpu.temperature")["value"], Value::Null);
        assert_eq!(get("cpu.temperature")["available"], false);
        assert_eq!(get("gpu.usage")["available"], false);
        assert_eq!(get("gpu.voltage")["available"], false);
        assert_eq!(get("disk.active")["available"], false);
        assert_eq!(get("ram.usage")["value"], 50.0);
        assert_eq!(get("cpu.core1.usage")["value"], 20.0);

        let snap = json!({"ts": 1798410000000u64,
            "cpu": {"usage": 10.0, "cores": [10.0]},
            "memory": {"total": 1000, "used": 100, "type": "DDR4", "freq_mhz": 3200},
            "disk": {"devices": [{"name": "nvme0n1", "active_percent": 35.0}]},
            "gpu": [{"usage": 99.0, "voltage": 1.011}],
            "sensors": [], "battery": []});
        let reg = registry(&snap);
        let get = |id: &str| reg.iter()
            .find(|s| s["id"] == id).cloned().unwrap();
        assert_eq!(get("gpu.voltage")["value"], 1.011);
        assert_eq!(get("gpu0.voltage")["value"], 1.011);
        assert_eq!(get("disk.active")["value"], 35.0);
        assert_eq!(get("disk.active")["unit"], "percent");
        assert_eq!(get("ram.speed")["value"], 3200.0);
    }
}
