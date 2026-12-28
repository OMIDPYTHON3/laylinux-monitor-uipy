//! Hardware detection + monitoring engine (procfs/sysfs/hwmon).
//! Typed entry point: [`Engine::snapshot`] returns a JSON string;
//! [`Engine::snapshot_value`] returns `serde_json::Value` for Rust apps.
//! Unavailable sensors are `null`, never fabricated.


use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::OnceLock;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

pub const VERSION: &str = env!("CARGO_PKG_VERSION");

// ---------- small helpers ----------
fn read(p: &str) -> String { fs::read_to_string(p).unwrap_or_default() }
fn read_path(p: &Path) -> String { fs::read_to_string(p).unwrap_or_default() }
fn now_ms() -> u128 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis()).unwrap_or(0)
}
fn esc(s: &str) -> String {
    let mut o = String::with_capacity(s.len() + 8);
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            '\r' => o.push_str("\\r"),
            '\t' => o.push_str("\\t"),
            c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c => o.push(c),
        }
    }
    o
}
fn num(v: f64) -> String {
    if v.is_finite() { format!("{:.2}", v) } else { "null".into() }
}
fn opt_num(v: Option<f64>) -> String { v.map(num).unwrap_or_else(|| "null".into()) }
fn run(cmd: &str, args: &[&str]) -> Option<String> {
    let out = Command::new(cmd).args(args).output().ok()?;
    if out.status.success() {
        Some(String::from_utf8_lossy(&out.stdout).into_owned())
    } else { None }
}

// ---------- CPU ----------
#[derive(Clone, Default)]
struct CpuTimes { total: u64, idle: u64 }
fn cpu_times() -> Vec<CpuTimes> {
    let mut v = Vec::new();
    for line in read("/proc/stat").lines() {
        if line.starts_with("cpu") {
            let parts: Vec<&str> = line.split_whitespace().collect();
            if parts.len() < 5 { continue; }
            let vals: Vec<u64> = parts[1..].iter().map(|x| x.parse().unwrap_or(0)).collect();
            let total: u64 = vals.iter().sum();
            let idle = vals.get(3).copied().unwrap_or(0) + vals.get(4).copied().unwrap_or(0);
            v.push(CpuTimes { total, idle });
        }
    }
    v
}
fn cpu_percent(prev: &[CpuTimes], cur: &[CpuTimes]) -> Vec<f64> {
    cur.iter().zip(prev.iter()).map(|(c, p)| {
        let dt = c.total.saturating_sub(p.total) as f64;
        let di = c.idle.saturating_sub(p.idle) as f64;
        if dt <= 0.0 { 0.0 } else { ((dt - di) / dt * 100.0).clamp(0.0, 100.0) }
    }).collect()
}
fn cpu_model() -> String {
    for line in read("/proc/cpuinfo").lines() {
        if let Some((k, v)) = line.split_once(':') {
            if k.trim() == "model name" || k.trim() == "Model" || k.trim() == "Hardware" {
                return v.trim().to_string();
            }
        }
    }
    std::env::consts::ARCH.to_string()
}
fn cpu_freq_mhz() -> Option<f64> {
    let khz: f64 = read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq")
        .trim().parse().ok()?;
    Some(khz / 1000.0)
}

// ---------- memory ----------
fn meminfo() -> HashMap<String, u64> {
    let mut m = HashMap::new();
    for line in read("/proc/meminfo").lines() {
        if let Some((k, v)) = line.split_once(':') {
            let kb: u64 = v.split_whitespace().next().and_then(|x| x.parse().ok()).unwrap_or(0);
            m.insert(k.trim().to_string(), kb * 1024);
        }
    }
    m
}
/// Memory type (e.g. DDR4/DDR5) and configured speed in MHz via dmidecode.
/// Static hardware facts, so resolved at most once per process. Best effort:
/// returns `(None, None)` when dmidecode is missing or lacks permission.
fn memory_info() -> (Option<String>, Option<f64>) {
    static CACHE: OnceLock<(Option<String>, Option<f64>)> = OnceLock::new();
    CACHE.get_or_init(|| {
        let Some(out) = run("dmidecode", &["-t", "17"]) else {
            return (None, None);
        };
        let (mut ty, mut configured, mut speed) = (None, None, None);
        for line in out.lines() {
            let Some((k, v)) = line.trim().split_once(':') else { continue };
            let (k, v) = (k.trim(), v.trim());
            if k == "Type" && ty.is_none() && v.contains("DDR") && !v.contains("Unknown") {
                ty = Some(v.to_string());
            } else if k == "Configured Memory Speed" && configured.is_none() {
                configured = parse_mts(v);
            } else if k == "Speed" && speed.is_none() {
                speed = parse_mts(v);
            }
        }
        (ty, configured.or(speed))
    }).clone()
}
fn parse_mts(v: &str) -> Option<f64> {
    let n = v.split_whitespace().next()?.parse::<f64>().ok()?;
    if n > 0.0 { Some(n) } else { None }
}

// ---------- hwmon / thermal / battery / fans ----------
struct Sensor { name: String, kind: String, value: f64, unit: String }
fn hwmon_sensors() -> Vec<Sensor> {
    let mut out = Vec::new();
    let base = Path::new("/sys/class/hwmon");
    if let Ok(entries) = fs::read_dir(base) {
        for e in entries.flatten() {
            let dir = e.path();
            let chip = read_path(&dir.join("name")).trim().to_string();
            if let Ok(files) = fs::read_dir(&dir) {
                for f in files.flatten() {
                    let fname = f.file_name().to_string_lossy().into_owned();
                    let raw: f64 = match read_path(&f.path()).trim().parse() {
                        Ok(v) => v, Err(_) => continue,
                    };
                    let label = read_path(&dir.join(fname.replace("_input", "_label")));
                    let label = label.trim();
                    let name = if label.is_empty() {
                        format!("{} {}", chip, fname.trim_end_matches("_input"))
                    } else { format!("{} {}", chip, label) };
                    if fname.starts_with("temp") && fname.ends_with("_input") {
                        out.push(Sensor { name, kind: "temperature".into(), value: raw / 1000.0, unit: "°C".into() });
                    } else if fname.starts_with("fan") && fname.ends_with("_input") {
                        out.push(Sensor { name, kind: "fan".into(), value: raw, unit: "RPM".into() });
                    } else if fname.starts_with("power") && fname.ends_with("_input") {
                        out.push(Sensor { name, kind: "power".into(), value: raw / 1_000_000.0, unit: "W".into() });
                    } else if fname.starts_with("in") && fname.ends_with("_input") {
                        out.push(Sensor { name, kind: "voltage".into(), value: raw / 1000.0, unit: "V".into() });
                    }
                }
            }
        }
    }
    // thermal zones (common on ARM64 / Raspberry Pi)
    if let Ok(entries) = fs::read_dir("/sys/class/thermal") {
        for e in entries.flatten() {
            let dir = e.path();
            if !e.file_name().to_string_lossy().starts_with("thermal_zone") { continue; }
            if let Ok(raw) = read_path(&dir.join("temp")).trim().parse::<f64>() {
                let ty = read_path(&dir.join("type")).trim().to_string();
                out.push(Sensor {
                    name: if ty.is_empty() { "thermal".into() } else { ty },
                    kind: "temperature".into(), value: raw / 1000.0, unit: "°C".into(),
                });
            }
        }
    }
    out
}
fn battery_json() -> String {
    let mut items = Vec::new();
    if let Ok(entries) = fs::read_dir("/sys/class/power_supply") {
        for e in entries.flatten() {
            let dir = e.path();
            let ty = read_path(&dir.join("type")).trim().to_string();
            if ty != "Battery" { continue; }
            let cap = read_path(&dir.join("capacity")).trim().to_string();
            let status = read_path(&dir.join("status")).trim().to_string();
            let volt: Option<f64> = read_path(&dir.join("voltage_now")).trim().parse::<f64>().ok().map(|v| v / 1e6);
            let power: Option<f64> = read_path(&dir.join("power_now")).trim().parse::<f64>().ok().map(|v| v / 1e6);
            items.push(format!(
                "{{\"name\":\"{}\",\"percent\":{},\"status\":\"{}\",\"voltage\":{},\"power_w\":{}}}",
                esc(&e.file_name().to_string_lossy()),
                cap.parse::<f64>().map(num).unwrap_or_else(|_| "null".into()),
                esc(&status), opt_num(volt), opt_num(power)
            ));
        }
    }
    format!("[{}]", items.join(","))
}

// ---------- GPU (amdgpu sysfs, Intel freq, NVIDIA via nvidia-smi) ----------
fn gpu_json() -> String {
    let mut items = Vec::new();
    if let Some(out) = run("nvidia-smi", &[
        "--query-gpu=name,utilization.gpu,temperature.gpu,power.draw,clocks.sm,memory.used,memory.total,fan.speed,driver_version",
        "--format=csv,noheader,nounits",
    ]) {
        for line in out.lines() {
            let p: Vec<&str> = line.split(',').map(|x| x.trim()).collect();
            if p.len() >= 9 {
                let f = |i: usize| p[i].parse::<f64>().map(num).unwrap_or_else(|_| "null".into());
                items.push(format!(
                    "{{\"name\":\"{}\",\"vendor\":\"NVIDIA\",\"usage\":{},\"temp\":{},\"power_w\":{},\"freq_mhz\":{},\"vram_used\":{},\"vram_total\":{},\"fan_percent\":{},\"fan_rpm\":null,\"hotspot\":null,\"voltage\":null,\"driver\":\"{}\"}}",
                    esc(p[0]), f(1), f(2), f(3), f(4),
                    p[5].parse::<f64>().map(|v| num(v * 1048576.0)).unwrap_or_else(|_| "null".into()),
                    p[6].parse::<f64>().map(|v| num(v * 1048576.0)).unwrap_or_else(|_| "null".into()),
                    f(7), esc(p[8])
                ));
            }
        }
    }
    if let Ok(entries) = fs::read_dir("/sys/class/drm") {
        for e in entries.flatten() {
            let name = e.file_name().to_string_lossy().into_owned();
            if !name.starts_with("card") || name.contains('-') { continue; }
            let dev = e.path().join("device");
            let vendor = read_path(&dev.join("vendor")).trim().to_string();
            let usage: Option<f64> = read_path(&dev.join("gpu_busy_percent")).trim().parse().ok();
            let vram_used: Option<f64> = read_path(&dev.join("mem_info_vram_used")).trim().parse().ok();
            let vram_total: Option<f64> = read_path(&dev.join("mem_info_vram_total")).trim().parse().ok();
            let freq: Option<f64> = read_path(&dev.join("pp_dpm_sclk")).lines()
                .find(|l| l.contains('*'))
                .and_then(|l| l.split_whitespace().nth(1))
                .and_then(|s| s.trim_end_matches("Mhz").trim_end_matches("MHz").parse().ok());
            // hwmon under the GPU device
            let (mut temp, mut power, mut hotspot, mut fan_rpm, mut voltage) =
                (None, None, None, None, None);
            if let Ok(hw) = fs::read_dir(dev.join("hwmon")) {
                for h in hw.flatten() {
                    if let Ok(v) = read_path(&h.path().join("temp1_input")).trim().parse::<f64>() {
                        temp = Some(v / 1000.0);
                    }
                    if let Ok(v) = read_path(&h.path().join("power1_average")).trim().parse::<f64>() {
                        power = Some(v / 1e6);
                    }
                    if let Ok(v) = read_path(&h.path().join("temp2_input")).trim().parse::<f64>() {
                        hotspot = Some(v / 1000.0);
                    }
                    if let Ok(v) = read_path(&h.path().join("fan1_input")).trim().parse::<f64>() {
                        fan_rpm = Some(v);
                    }
                    if let Ok(v) = read_path(&h.path().join("in0_input")).trim().parse::<f64>() {
                        voltage = Some(v / 1000.0);
                    }
                }
            }
            let vendor_name = match vendor.as_str() {
                "0x1002" => "AMD", "0x8086" => "Intel", "0x10de" => "NVIDIA", _ => "GPU",
            };
            if vendor_name == "NVIDIA" && !items.is_empty() { continue; }
            items.push(format!(
                "{{\"name\":\"{} {}\",\"vendor\":\"{}\",\"usage\":{},\"temp\":{},\"power_w\":{},\"freq_mhz\":{},\"vram_used\":{},\"vram_total\":{},\"fan_percent\":null,\"fan_rpm\":{},\"hotspot\":{},\"voltage\":{},\"driver\":null}}",
                vendor_name, name, vendor_name, opt_num(usage), opt_num(temp),
                opt_num(power), opt_num(freq), opt_num(vram_used), opt_num(vram_total),
                opt_num(fan_rpm), opt_num(hotspot), opt_num(voltage)
            ));
        }
    }
    format!("[{}]", items.join(","))
}

// ---------- disk & network counters ----------
#[derive(Clone, Default)]
struct Counters {
    cpu: Vec<CpuTimes>,
    disk_read: u64, disk_write: u64, disk_ops: u64,
    disk_io: HashMap<String, u64>,
    net_rx: u64, net_tx: u64,
    at: Option<Instant>,
    proc_ticks: HashMap<i32, u64>,
}
#[derive(Clone, Default)]
struct DiskStat {
    name: String, model: String, manufacturer: String,
    size: u64, removable: bool,
    sectors_read: u64, sectors_written: u64, ops: u64, io_ms: u64,
}
fn disk_stats() -> Vec<DiskStat> {
    let mut out = Vec::new();
    for line in read("/proc/diskstats").lines() {
        let p: Vec<&str> = line.split_whitespace().collect();
        if p.len() < 14 { continue; }
        let name = p[2];
        // whole disks only (skip partitions / loop / ram)
        let whole = (name.starts_with("sd") && name.len() == 3)
            || (name.starts_with("nvme") && name.contains('n') && !name.contains('p'))
            || (name.starts_with("mmcblk") && !name.contains('p'))
            || name.starts_with("vd") && name.len() == 3;
        if !whole { continue; }
        let sys = format!("/sys/block/{}", name);
        let vendor = read(&format!("{}/device/vendor", sys)).trim().to_string();
        out.push(DiskStat {
            name: name.to_string(),
            model: read(&format!("{}/device/model", sys)).trim().to_string(),
            manufacturer: vendor,
            size: read(&format!("{}/size", sys)).trim().parse::<u64>().unwrap_or(0) * 512,
            removable: read(&format!("{}/removable", sys)).trim() == "1",
            sectors_read: p[5].parse().unwrap_or(0),
            sectors_written: p[9].parse().unwrap_or(0),
            ops: p[3].parse::<u64>().unwrap_or(0) + p[7].parse::<u64>().unwrap_or(0),
            // field 12 (1-based): time spent doing I/Os, milliseconds
            io_ms: p[12].parse::<u64>().unwrap_or(0),
        });
    }
    out
}
fn net_totals() -> (u64, u64, Vec<String>) {
    let (mut rx, mut tx) = (0u64, 0u64);
    let mut ifaces = Vec::new();
    for line in read("/proc/net/dev").lines().skip(2) {
        if let Some((name, rest)) = line.split_once(':') {
            let name = name.trim();
            let p: Vec<u64> = rest.split_whitespace().map(|x| x.parse().unwrap_or(0)).collect();
            if p.len() < 16 { continue; }
            if name != "lo" { rx += p[0]; tx += p[8]; }
            let state = read(&format!("/sys/class/net/{}/operstate", name)).trim().to_string();
            ifaces.push(format!(
                "{{\"name\":\"{}\",\"rx\":{},\"tx\":{},\"state\":\"{}\"}}",
                esc(name), p[0], p[8], esc(&state)
            ));
        }
    }
    (rx, tx, ifaces)
}
fn filesystems_json() -> String {
    let mut items = Vec::new();
    if let Some(out) = run("df", &["-kP", "-x", "tmpfs", "-x", "devtmpfs", "-x", "squashfs", "-x", "overlay"]) {
        for line in out.lines().skip(1) {
            let p: Vec<&str> = line.split_whitespace().collect();
            if p.len() >= 6 {
                let total: u64 = p[1].parse::<u64>().unwrap_or(0) * 1024;
                let used: u64 = p[2].parse::<u64>().unwrap_or(0) * 1024;
                let avail: u64 = p[3].parse::<u64>().unwrap_or(0) * 1024;
                items.push(format!(
                    "{{\"device\":\"{}\",\"mount\":\"{}\",\"total\":{},\"used\":{},\"available\":{}}}",
                    esc(p[0]), esc(p[5]), total, used, avail
                ));
            }
        }
    }
    format!("[{}]", items.join(","))
}

/// Intel RAPL power limits (PL1/PL2) from powercap, when exposed.
fn power_limits() -> (Option<f64>, Option<f64>) {
    let mut pl = (None, None);
    if let Ok(entries) = fs::read_dir("/sys/class/powercap") {
        for e in entries.flatten() {
            let dir = e.path();
            for i in 0..4 {
                let name = read_path(&dir.join(format!("constraint_{}_name", i)));
                let uw: Option<f64> = read_path(
                    &dir.join(format!("constraint_{}_power_limit_uw", i)))
                    .trim().parse::<f64>().ok().map(|v| v / 1e6);
                match name.trim() {
                    "long_term" => pl.0 = uw,
                    "short_term" => pl.1 = uw,
                    _ => {}
                }
            }
        }
    }
    pl
}

/// Ping a host once; returns (latency_ms, packet_loss_percent).
/// Real measurement via the system ping utility; None when unreachable.
pub fn ping(host: &str) -> (Option<f64>, Option<f64>) {
    let out = match Command::new("ping")
        .args(["-c", "1", "-W", "2", host]).output() {
        Ok(o) => String::from_utf8_lossy(&o.stdout).into_owned(),
        Err(_) => return (None, None),
    };
    let latency = out.split("time=").nth(1)
        .and_then(|r| r.split_whitespace().next())
        .and_then(|v| v.parse::<f64>().ok());
    let loss = out.split("% packet loss").next()
        .and_then(|r| r.rsplit(',').next())
        .and_then(|v| v.trim().parse::<f64>().ok());
    (latency, loss)
}

// ---------- snapshot ----------
pub struct Engine { prev: Counters, history: Vec<String> }
impl Engine {
    pub fn new() -> Self { Engine { prev: Counters::default(), history: Vec::new() } }
    pub fn snapshot(&mut self) -> String {
        let cur_cpu = cpu_times();
        let percents = if self.prev.cpu.len() == cur_cpu.len() && !cur_cpu.is_empty() {
            cpu_percent(&self.prev.cpu, &cur_cpu)
        } else { vec![0.0; cur_cpu.len()] };
        let disks = disk_stats();
        let (mut dr, mut dw, mut dops) = (0u64, 0u64, 0u64);
        for d in &disks {
            dr += d.sectors_read * 512;
            dw += d.sectors_written * 512;
            dops += d.ops;
        }
        let (rx, tx, ifaces) = net_totals();
        let dt = self.prev.at.map(|t| t.elapsed().as_secs_f64()).unwrap_or(1.0).max(0.05);
        let rate = |cur: u64, prev: u64| -> f64 {
            if self.prev.at.is_none() { 0.0 } else { cur.saturating_sub(prev) as f64 / dt }
        };
        // Per-disk busy percentage from /proc/diskstats field 12 (io_ms).
        let disk_json: Vec<String> = disks.iter().map(|d| {
            let active: Option<f64> = if self.prev.at.is_some() {
                self.prev.disk_io.get(&d.name).map(|prev_io| {
                    let delta = d.io_ms.saturating_sub(*prev_io) as f64;
                    (delta / (dt * 1000.0) * 100.0).clamp(0.0, 100.0)
                })
            } else { None };
            format!(
                "{{\"name\":\"{}\",\"model\":\"{}\",\"manufacturer\":\"{}\",\"size\":{},\"removable\":{},\"active_percent\":{}}}",
                esc(&d.name), esc(&d.model), esc(&d.manufacturer), d.size,
                d.removable, opt_num(active)
            )
        }).collect();
        let (mem_type, mem_freq) = memory_info();
        let mem_type_json = mem_type.map(|t| format!("\"{}\"", esc(&t)))
            .unwrap_or_else(|| "null".into());
        let mem = meminfo();
        let g = |k: &str| *mem.get(k).unwrap_or(&0);
        let (total, avail) = (g("MemTotal"), g("MemAvailable"));
        let used = total.saturating_sub(avail);
        let sensors = hwmon_sensors();
        let cpu_temp = sensors.iter()
            .filter(|s| s.kind == "temperature")
            .max_by(|a, b| a.value.partial_cmp(&b.value).unwrap_or(std::cmp::Ordering::Equal))
            .map(|s| s.value);
        let power_w: f64 = sensors.iter().filter(|s| s.kind == "power").map(|s| s.value).sum();
        let cpu_voltage = sensors.iter().filter(|s| s.kind == "voltage")
            .map(|s| s.value).next();
        let (pl1_w, pl2_w) = power_limits();
        let sensor_json: Vec<String> = sensors.iter().map(|s| format!(
            "{{\"name\":\"{}\",\"kind\":\"{}\",\"value\":{},\"unit\":\"{}\"}}",
            esc(&s.name), s.kind, num(s.value), esc(&s.unit)
        )).collect();
        let uptime: f64 = read("/proc/uptime").split_whitespace().next()
            .and_then(|x| x.parse().ok()).unwrap_or(0.0);
        let load: Vec<f64> = read("/proc/loadavg").split_whitespace().take(3)
            .map(|x| x.parse().unwrap_or(0.0)).collect();
        let cores: Vec<String> = percents.iter().skip(1).map(|v| num(*v)).collect();
        let json = format!(
            "{{\"ts\":{},\"version\":\"{}\",\"cpu\":{{\"usage\":{},\"cores\":[{}],\"model\":\"{}\",\"freq_mhz\":{},\"temp\":{},\"power_w\":{},\"voltage\":{},\"pl1_w\":{},\"pl2_w\":{},\"count\":{}}},\
             \"memory\":{{\"total\":{},\"used\":{},\"available\":{},\"free\":{},\"cached\":{},\"buffers\":{},\"swap_total\":{},\"swap_used\":{},\"type\":{},\"freq_mhz\":{}}},\
             \"disk\":{{\"read_bps\":{},\"write_bps\":{},\"iops\":{},\"devices\":[{}],\"filesystems\":{}}},\
             \"network\":{{\"down_bps\":{},\"up_bps\":{},\"rx_total\":{},\"tx_total\":{},\"interfaces\":[{}]}},\
             \"gpu\":{},\"sensors\":[{}],\"battery\":{},\"power_w\":{},\"uptime\":{},\"load\":[{},{},{}]}}",
            now_ms(), VERSION,
            num(percents.first().copied().unwrap_or(0.0)), cores.join(","),
            esc(&cpu_model()), opt_num(cpu_freq_mhz()), opt_num(cpu_temp),
            if power_w > 0.0 { num(power_w) } else { "null".into() },
            opt_num(cpu_voltage), opt_num(pl1_w), opt_num(pl2_w),
            percents.len().saturating_sub(1),
            total, used, avail, g("MemFree"), g("Cached"), g("Buffers"),
            g("SwapTotal"), g("SwapTotal").saturating_sub(g("SwapFree")),
            mem_type_json, opt_num(mem_freq),
            num(rate(dr, self.prev.disk_read)), num(rate(dw, self.prev.disk_write)),
            num(rate(dops, self.prev.disk_ops)), disk_json.join(","), filesystems_json(),
            num(rate(rx, self.prev.net_rx)), num(rate(tx, self.prev.net_tx)),
            rx, tx, ifaces.join(","),
            gpu_json(), sensor_json.join(","), battery_json(),
            if power_w > 0.0 { num(power_w) } else { "null".into() },
            num(uptime),
            num(load.first().copied().unwrap_or(0.0)),
            num(load.get(1).copied().unwrap_or(0.0)),
            num(load.get(2).copied().unwrap_or(0.0)),
        );
        // compact history point for graphs
        let point = format!(
            "{{\"ts\":{},\"cpu\":{},\"mem\":{},\"down\":{},\"up\":{},\"read\":{},\"write\":{}}}",
            now_ms(), num(percents.first().copied().unwrap_or(0.0)),
            num(if total > 0 { used as f64 / total as f64 * 100.0 } else { 0.0 }),
            num(rate(rx, self.prev.net_rx)), num(rate(tx, self.prev.net_tx)),
            num(rate(dr, self.prev.disk_read)), num(rate(dw, self.prev.disk_write))
        );
        self.history.push(point);
        if self.history.len() > 180 { self.history.remove(0); }
        self.prev = Counters {
            cpu: cur_cpu, disk_read: dr, disk_write: dw, disk_ops: dops,
            disk_io: disks.iter().map(|d| (d.name.clone(), d.io_ms)).collect(),
            net_rx: rx, net_tx: tx, at: Some(Instant::now()),
            proc_ticks: std::mem::take(&mut self.prev.proc_ticks),
        };
        json
    }
}

// ---------- processes ----------
fn passwd_map() -> HashMap<u32, String> {
    let mut m = HashMap::new();
    for line in read("/etc/passwd").lines() {
        let p: Vec<&str> = line.split(':').collect();
        if p.len() >= 3 {
            if let Ok(uid) = p[2].parse::<u32>() { m.insert(uid, p[0].to_string()); }
        }
    }
    m
}
pub fn processes_json(engine: &mut Engine) -> String {
    let users = passwd_map();
    let page_size = 4096u64;
    let clk_tck = 100.0f64; // USER_HZ on Linux x86_64/aarch64
    let dt = engine.prev.at.map(|t| t.elapsed().as_secs_f64()).unwrap_or(1.0).max(0.05);
    let mut new_ticks: HashMap<i32, u64> = HashMap::new();
    let mut items: Vec<(f64, String)> = Vec::new();
    if let Ok(entries) = fs::read_dir("/proc") {
        for e in entries.flatten() {
            let pid: i32 = match e.file_name().to_string_lossy().parse() {
                Ok(v) => v, Err(_) => continue,
            };
            let base = format!("/proc/{}", pid);
            let stat = read(&format!("{}/stat", base));
            let (l, r) = match (stat.find('('), stat.rfind(')')) {
                (Some(l), Some(r)) if r > l => (l, r), _ => continue,
            };
            let name = stat[l + 1..r].to_string();
            let rest: Vec<&str> = stat[r + 2..].split_whitespace().collect();
            if rest.len() < 22 { continue; }
            let state = rest[0];
            let ppid: i32 = rest[1].parse().unwrap_or(0);
            let utime: u64 = rest[11].parse().unwrap_or(0);
            let stime: u64 = rest[12].parse().unwrap_or(0);
            let threads: u64 = rest[17].parse().unwrap_or(0);
            let rss_pages: i64 = rest[21].parse().unwrap_or(0);
            let ticks = utime + stime;
            new_ticks.insert(pid, ticks);
            let cpu = engine.prev.proc_ticks.get(&pid)
                .map(|prev| (ticks.saturating_sub(*prev) as f64 / clk_tck) / dt * 100.0)
                .unwrap_or(0.0);
            let status = read(&format!("{}/status", base));
            let uid: u32 = status.lines()
                .find(|l| l.starts_with("Uid:"))
                .and_then(|l| l.split_whitespace().nth(1))
                .and_then(|x| x.parse().ok()).unwrap_or(0);
            let cmdline = read(&format!("{}/cmdline", base))
                .replace('\0', " ").trim().to_string();
            let io = read(&format!("{}/io", base));
            let io_val = |key: &str| -> u64 {
                io.lines().find(|l| l.starts_with(key))
                    .and_then(|l| l.split_whitespace().nth(1))
                    .and_then(|x| x.parse().ok()).unwrap_or(0)
            };
            items.push((cpu, format!(
                "{{\"pid\":{},\"ppid\":{},\"name\":\"{}\",\"user\":\"{}\",\"state\":\"{}\",\"cpu\":{},\"rss\":{},\"threads\":{},\"read_bytes\":{},\"write_bytes\":{},\"cmd\":\"{}\"}}",
                pid, ppid, esc(&name),
                esc(users.get(&uid).map(|s| s.as_str()).unwrap_or("?")),
                state, num(cpu), (rss_pages.max(0) as u64) * page_size, threads,
                io_val("read_bytes:"), io_val("write_bytes:"),
                esc(&cmdline.chars().take(240).collect::<String>())
            )));
        }
    }
    engine.prev.proc_ticks = new_ticks;
    items.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap_or(std::cmp::Ordering::Equal));
    let list: Vec<String> = items.into_iter().map(|(_, s)| s).collect();
    format!("{{\"count\":{},\"processes\":[{}]}}", list.len(), list.join(","))
}

// ---------- system / services / startup ----------
pub fn system_json() -> String {
    let os = read("/etc/os-release");
    let field = |key: &str| -> String {
        os.lines().find(|l| l.starts_with(&format!("{}=", key)))
            .map(|l| l.split_once('=').map(|(_, v)| v.trim().trim_matches('"').to_string()).unwrap_or_default())
            .unwrap_or_default()
    };
    let hostname = read("/proc/sys/kernel/hostname").trim().to_string();
    let kernel = read("/proc/sys/kernel/osrelease").trim().to_string();
    let session = std::env::var("XDG_SESSION_TYPE").unwrap_or_else(|_| "unknown".into());
    let desktop = std::env::var("XDG_CURRENT_DESKTOP").unwrap_or_else(|_| "unknown".into());
    format!(
        "{{\"hostname\":\"{}\",\"os\":\"{}\",\"os_version\":\"{}\",\"kernel\":\"{}\",\"arch\":\"{}\",\"cpu_model\":\"{}\",\"session\":\"{}\",\"desktop\":\"{}\",\"version\":\"{}\"}}",
        esc(&hostname), esc(&field("NAME")), esc(&field("VERSION_ID")),
        esc(&kernel), std::env::consts::ARCH, esc(&cpu_model()),
        esc(&session), esc(&desktop), VERSION
    )
}
pub fn services_json() -> String {
    let mut items = Vec::new();
    let mut note = "";
    match run("systemctl", &["list-units", "--type=service", "--no-pager", "--plain", "--no-legend"]) {
        Some(out) => {
            for line in out.lines().take(300) {
                let p: Vec<&str> = line.split_whitespace().collect();
                if p.len() >= 4 {
                    items.push(format!(
                        "{{\"name\":\"{}\",\"load\":\"{}\",\"active\":\"{}\",\"sub\":\"{}\",\"description\":\"{}\"}}",
                        esc(p[0]), esc(p[1]), esc(p[2]), esc(p[3]),
                        esc(&p[4..].join(" "))
                    ));
                }
            }
        }
        None => note = "systemctl unavailable in this environment",
    }
    // startup apps
    let mut startup = Vec::new();
    let home = std::env::var("HOME").unwrap_or_default();
    for dir in [format!("{}/.config/autostart", home), "/etc/xdg/autostart".to_string()] {
        if let Ok(entries) = fs::read_dir(&dir) {
            for e in entries.flatten() {
                let fname = e.file_name().to_string_lossy().into_owned();
                if fname.ends_with(".desktop") {
                    let content = read_path(&e.path());
                    let name = content.lines().find(|l| l.starts_with("Name="))
                        .map(|l| l[5..].to_string()).unwrap_or_else(|| fname.clone());
                    startup.push(format!("{{\"file\":\"{}\",\"name\":\"{}\"}}", esc(&fname), esc(&name)));
                }
            }
        }
    }
    format!("{{\"services\":[{}],\"startup\":[{}],\"note\":\"{}\"}}",
        items.join(","), startup.join(","), note)
}


impl Engine {
    /// Snapshot as a parsed JSON value, for embedding in other Rust apps.
    pub fn snapshot_value(&mut self) -> serde_json::Value {
        serde_json::from_str(&self.snapshot()).unwrap_or(serde_json::Value::Null)
    }
    /// Process list as a parsed JSON value.
    pub fn processes_value(&mut self) -> serde_json::Value {
        serde_json::from_str(&processes_json(self)).unwrap_or(serde_json::Value::Null)
    }
}
/// System information as a parsed JSON value.
pub fn system_value() -> serde_json::Value {
    serde_json::from_str(&system_json()).unwrap_or(serde_json::Value::Null)
}
/// systemd services + autostart apps as a parsed JSON value.
pub fn services_value() -> serde_json::Value {
    serde_json::from_str(&services_json()).unwrap_or(serde_json::Value::Null)
}
