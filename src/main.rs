//! amo-monitor — Linux hardware monitoring engine (backend only, no GUI).
//!
//! Interfaces over one central engine + sensor registry + shared cache:
//!   CLI (this binary) · Unix socket IPC (daemon) · optional HTTP/WebSocket
//!   (--web-on, off by default) · Python SDK · Rust library.
//!
//! Examples:
//!   amo-monitor --all --json
//!   amo-monitor --cpu-temp
//!   amo-monitor --all --watch --json --interval 1000
//!   amo-monitor --daemon
//!   amo-monitor --daemon --web-on --port 8765

use amo_backend::registry;
use amo_backend::{services_value, system_value, Engine, VERSION};
use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::TcpListener;
use std::os::unix::net::{UnixListener, UnixStream};
use std::sync::{Arc, Mutex, RwLock};
use std::time::Duration;

mod web;

// ---------------- configuration ----------------
#[derive(Clone)]
struct Config {
    interval_ms: u64,
    socket_path: String,
    http_host: String,
    http_port: u16,
    ping_host: String,
}
impl Default for Config {
    fn default() -> Self {
        Config {
            interval_ms: 1000,
            socket_path: "/run/amo-monitor/monitor.sock".into(),
            http_host: "127.0.0.1".into(),
            http_port: 8765,
            ping_host: "1.1.1.1".into(),
        }
    }
}
/// Minimal TOML subset: `key = value` lines, `#` comments, [sections] ignored
/// except [http]/[ipc] prefixes are accepted for readability.
fn load_config(path: Option<&str>) -> Config {
    let mut cfg = Config::default();
    let candidates: Vec<String> = match path {
        Some(p) => vec![p.to_string()],
        None => vec![
            "/etc/amo-monitor/config.toml".into(),
            format!("{}/.config/amo-monitor/config.toml",
                std::env::var("HOME").unwrap_or_default()),
        ],
    };
    for cand in candidates {
        let Ok(text) = std::fs::read_to_string(&cand) else { continue };
        for line in text.lines() {
            let line = line.split('#').next().unwrap_or("").trim();
            let Some((k, v)) = line.split_once('=') else { continue };
            let (k, v) = (k.trim(), v.trim().trim_matches('"'));
            match k {
                "interval_ms" | "collection_interval_ms" =>
                    cfg.interval_ms = v.parse().unwrap_or(cfg.interval_ms),
                "socket_path" => cfg.socket_path = v.into(),
                "http_host" | "host" => cfg.http_host = v.into(),
                "http_port" | "port" =>
                    cfg.http_port = v.parse().unwrap_or(cfg.http_port),
                "ping_host" => cfg.ping_host = v.into(),
                _ => {}
            }
        }
        break;
    }
    cfg
}

// ---------------- shared cache ----------------
struct Shared {
    cache: RwLock<Value>,
    engine: Mutex<Engine>,
}
impl Shared {
    fn new() -> Arc<Self> {
        Arc::new(Shared {
            cache: RwLock::new(Value::Null),
            engine: Mutex::new(Engine::new()),
        })
    }
    fn refresh(&self) {
        let snap = self.engine.lock().unwrap().snapshot_value();
        *self.cache.write().unwrap() = snap;
    }
    fn snapshot(&self) -> Value {
        let cached = self.cache.read().unwrap().clone();
        if cached.is_null() {
            self.refresh();
            self.cache.read().unwrap().clone()
        } else { cached }
    }
    fn processes(&self) -> Value {
        self.engine.lock().unwrap().processes_value()
    }
    fn start_sampler(self: &Arc<Self>, interval_ms: u64) {
        let shared = Arc::clone(self);
        std::thread::spawn(move || loop {
            shared.refresh();
            std::thread::sleep(Duration::from_millis(interval_ms.max(100)));
        });
    }
}

// ---------------- CLI ----------------
#[derive(Default)]
struct Cli {
    metrics: Vec<String>,   // sensor IDs requested individually
    section: Option<String>, // all/cpu/gpu/ram/disk/network/...
    json: bool,
    pretty: bool,
    watch: bool,
    interval_ms: Option<u64>,
    daemon: bool,
    web_on: bool,
    host: Option<String>,
    port: Option<u16>,
    socket: Option<String>,
    config: Option<String>,
    process_pid: Option<i64>,
    device: Option<String>, // gpu index / disk name / interface
    ping: bool,
}

fn metric_flag(flag: &str) -> Option<&'static str> {
    Some(match flag {
        "--cpu-usage" => "cpu.usage",
        "--cpu-temp" => "cpu.temperature",
        "--cpu-power" => "cpu.power",
        "--cpu-frequency" => "cpu.frequency",
        "--cpu-voltage" => "cpu.voltage",
        "--cpu-pl1" => "cpu.pl1",
        "--cpu-pl2" => "cpu.pl2",
        "--cpu-cores" | "--cpu-threads" => "cpu.cores",
        "--gpu-usage" => "gpu.usage",
        "--gpu-temp" => "gpu.temperature",
        "--gpu-hotspot" => "gpu.hotspot",
        "--gpu-power" => "gpu.power",
        "--gpu-voltage" => "gpu.voltage",
        "--gpu-frequency" => "gpu.frequency",
        "--gpu-vram" => "gpu.vram.used",
        "--gpu-fan" => "gpu.fan",
        "--ram-usage" => "ram.usage",
        "--ram-used" => "ram.used",
        "--ram-free" => "ram.free",
        "--ram-available" => "ram.available",
        "--ram-cached" => "ram.cached",
        "--ram-buffers" => "ram.buffers",
        "--ram-speed" => "ram.speed",
        "--swap" => "ram.swap.used",
        "--disk-usage" => "disk.read",
        "--disk-read" => "disk.read",
        "--disk-write" => "disk.write",
        "--disk-iops" => "disk.iops",
        "--disk-active" => "disk.active",
        "--disk-temp" => "disk.temperature",
        "--disk-health" => "disk.health",
        "--network-download" => "network.download",
        "--network-upload" => "network.upload",
        "--network-total" => "network.total.rx",
        "--fan-rpm" => "fan.rpm",
        "--battery-level" => "battery.level",
        "--battery-voltage" => "battery.voltage",
        "--battery-power" => "battery.power",
        "--uptime" => "system.uptime",
        _ => return None,
    })
}

fn parse_cli(args: &[String]) -> Result<Cli, String> {
    let mut cli = Cli::default();
    let mut i = 1;
    while i < args.len() {
        let a = args[i].as_str();
        let next = |i: &usize| args.get(i + 1).cloned();
        match a {
            "--json" => cli.json = true,
            "--pretty" => { cli.json = true; cli.pretty = true; }
            "--watch" => cli.watch = true,
            "--daemon" => cli.daemon = true,
            "--web-on" => cli.web_on = true,
            "--interval" => {
                cli.interval_ms = next(&i).and_then(|v| v.parse().ok());
                i += 1;
            }
            "--host" => { cli.host = next(&i); i += 1; }
            "--port" => { cli.port = next(&i).and_then(|v| v.parse().ok()); i += 1; }
            "--socket" => { cli.socket = next(&i); i += 1; }
            "--config" => { cli.config = next(&i); i += 1; }
            "--cpu-core" => {
                let n = next(&i).ok_or("--cpu-core needs a core number")?;
                cli.metrics.push(format!("cpu.core{}.usage", n));
                i += 1;
            }
            "--gpu" | "--disk" | "--network-interface" => {
                // bare section, or with a device selector value
                let section = match a {
                    "--gpu" => "gpu", "--disk" => "disk",
                    _ => "network",
                };
                cli.section = Some(section.into());
                if let Some(v) = next(&i) {
                    if !v.starts_with("--") {
                        cli.device = Some(v);
                        i += 1;
                    }
                }
            }
            "--process" => {
                cli.process_pid = next(&i).and_then(|v| v.parse().ok());
                cli.section = Some("processes".into());
                i += 1;
            }
            "--network-ping" | "--network-latency" | "--network-packet-loss" => {
                cli.ping = true;
                cli.metrics.push(if a == "--network-packet-loss" {
                    "network.packet_loss".into()
                } else { "network.ping".into() });
            }
            "--battery-status" => cli.section = Some("battery".into()),
            "--all" => cli.section = Some("all".into()),
            "--cpu" => cli.section = Some("cpu".into()),
            "--ram" => cli.section = Some("ram".into()),
            "--network" => cli.section = Some("network".into()),
            "--battery" => cli.section = Some("battery".into()),
            "--fans" => cli.section = Some("fans".into()),
            "--temperature" | "--temperatures" =>
                cli.section = Some("temperatures".into()),
            "--processes" | "--process-cpu" | "--process-memory"
            | "--process-disk" | "--process-network" =>
                cli.section = Some("processes".into()),
            "--system" | "--os" | "--kernel" | "--architecture"
            | "--hostname" | "--hardware" =>
                cli.section = Some("system".into()),
            "--devices" => cli.section = Some("devices".into()),
            "--sensors" => cli.section = Some("sensors".into()),
            "--version" | "-V" => {
                println!("amo-monitor {}", VERSION);
                std::process::exit(0);
            }
            "--help" | "-h" => {
                print!("{}", HELP);
                std::process::exit(0);
            }
            other => {
                if let Some(id) = metric_flag(other) {
                    cli.metrics.push(id.to_string());
                } else {
                    return Err(format!("unknown argument: {} (try --help)", other));
                }
            }
        }
        i += 1;
    }
    Ok(cli)
}

const HELP: &str = "\
amo-monitor — Linux hardware monitoring engine (backend only, no GUI)

SECTIONS
  --all --cpu --gpu [N] --ram --disk [DEV] --network --battery --fans
  --temperature --processes --process PID --system --devices --sensors

INDIVIDUAL METRICS
  --cpu-usage --cpu-temp --cpu-power --cpu-frequency --cpu-voltage
  --cpu-pl1 --cpu-pl2 --cpu-cores --cpu-core N
  --gpu-usage --gpu-temp --gpu-hotspot --gpu-power --gpu-voltage
  --gpu-frequency --gpu-vram --gpu-fan
  --ram-usage --ram-used --ram-free --ram-available --ram-cached
  --ram-buffers --ram-speed --swap
  --disk-read --disk-write --disk-iops --disk-active
  --disk-temp --disk-health
  --network-download --network-upload --network-total
  --network-ping --network-packet-loss --network-interface IFACE
  --fan-rpm --battery-level --battery-voltage --battery-power --uptime

OUTPUT
  --json            machine-readable JSON (compact)
  --pretty          pretty-printed JSON
  --watch           continuous output
  --interval MS     watch / collection interval (default 1000)

DAEMON / INTERFACES
  --daemon          Unix socket IPC daemon (default /run/amo-monitor/monitor.sock)
  --socket PATH     IPC socket path
  --web-on          also start optional HTTP/WebSocket API (off by default)
  --host ADDR       HTTP bind address (default 127.0.0.1)
  --port N          HTTP port (default 8765)
  --config PATH     config file (default /etc/amo-monitor/config.toml)

ENV
  AMO_API_TOKEN     if set, HTTP /api/* requires X-API-Key header
";

fn hardware_summary(snap: &Value) -> Value {
    json!({
        "cpu": {"model": snap.pointer("/cpu/model"),
                "cores": snap.pointer("/cpu/count")},
        "memory_total": snap.pointer("/memory/total"),
        "gpu": snap.get("gpu"),
        "disks": snap.pointer("/disk/devices"),
        "network_interfaces": snap.pointer("/network/interfaces"),
        "battery": snap.get("battery"),
        "sensors": snap.get("sensors"),
        "system": system_value(),
    })
}

/// Build the JSON document for one CLI/IPC/HTTP request from a snapshot.
fn build_output(cli: &Cli, shared: &Shared, cfg: &Config) -> Value {
    let snap = shared.snapshot();
    if !cli.metrics.is_empty() {
        let mut list = registry::select(&snap, &cli.metrics);
        if cli.ping {
            let (latency, loss) = amo_backend::engine::ping(&cfg.ping_host);
            for s in list.iter_mut() {
                let id = s.get("id").and_then(|v| v.as_str()).unwrap_or("").to_string();
                let value = if id == "network.packet_loss" { loss } else { latency };
                s["value"] = json!(value);
                s["available"] = json!(value.is_some());
                s["source"] = json!("ping");
            }
        }
        if list.len() == 1 && cli.section.is_none() {
            return list.into_iter().next().unwrap();
        }
        return json!({"timestamp": snap.get("ts").and_then(|v| v.as_u64()).unwrap_or(0) / 1000,
                      "sensors": list});
    }
    match cli.section.as_deref() {
        Some("all") | None => snap,
        Some("cpu") => snap.get("cpu").cloned().unwrap_or(Value::Null),
        Some("gpu") => {
            let gpus = snap.get("gpu").cloned().unwrap_or(json!([]));
            match cli.device.as_deref().and_then(|d| d.parse::<usize>().ok()) {
                Some(idx) => gpus.get(idx).cloned()
                    .unwrap_or_else(|| json!({"error": "no such gpu", "index": idx})),
                None => gpus,
            }
        }
        Some("ram") => snap.get("memory").cloned().unwrap_or(Value::Null),
        Some("disk") => {
            let disk = snap.get("disk").cloned().unwrap_or(Value::Null);
            match &cli.device {
                Some(dev) => json!({
                    "device": disk.pointer("/devices").and_then(|d| d.as_array())
                        .and_then(|list| list.iter()
                            .find(|d| d.get("name").and_then(|v| v.as_str())
                                == Some(dev.as_str())).cloned())
                        .unwrap_or_else(|| json!({"error": "no such device", "name": dev})),
                    "read_bps": disk.get("read_bps"),
                    "write_bps": disk.get("write_bps"),
                    "iops": disk.get("iops"),
                }),
                None => disk,
            }
        }
        Some("network") => {
            let net = snap.get("network").cloned().unwrap_or(Value::Null);
            match &cli.device {
                Some(iface) => json!({
                    "interface": net.pointer("/interfaces")
                        .and_then(|d| d.as_array())
                        .and_then(|list| list.iter()
                            .find(|d| d.get("name").and_then(|v| v.as_str())
                                == Some(iface.as_str())).cloned())
                        .unwrap_or_else(|| json!({"error": "no such interface", "name": iface})),
                    "down_bps": net.get("down_bps"),
                    "up_bps": net.get("up_bps"),
                }),
                None => net,
            }
        }
        Some("battery") => snap.get("battery").cloned().unwrap_or(json!([])),
        Some("fans") => json!(snap.get("sensors").and_then(|v| v.as_array())
            .map(|list| list.iter()
                .filter(|s| s.get("kind").and_then(|v| v.as_str()) == Some("fan"))
                .cloned().collect::<Vec<_>>()).unwrap_or_default()),
        Some("temperatures") => json!(snap.get("sensors").and_then(|v| v.as_array())
            .map(|list| list.iter()
                .filter(|s| s.get("kind").and_then(|v| v.as_str()) == Some("temperature"))
                .cloned().collect::<Vec<_>>()).unwrap_or_default()),
        Some("processes") => {
            let procs = shared.processes();
            match cli.process_pid {
                Some(pid) => procs.pointer("/processes")
                    .and_then(|v| v.as_array())
                    .and_then(|list| list.iter()
                        .find(|p| p.get("pid").and_then(|v| v.as_i64()) == Some(pid))
                        .cloned())
                    .unwrap_or_else(|| json!({"error": "no such process", "pid": pid})),
                None => procs,
            }
        }
        Some("system") => {
            let mut sys = system_value();
            sys["uptime"] = snap.get("uptime").cloned().unwrap_or(Value::Null);
            sys["load"] = snap.get("load").cloned().unwrap_or(Value::Null);
            sys
        }
        Some("devices") => hardware_summary(&snap),
        Some("sensors") => json!(registry::registry(&snap)),
        Some(other) => json!({"error": "unknown section", "section": other}),
    }
}

fn human(value: &Value, indent: usize) -> String {
    let pad = "  ".repeat(indent);
    match value {
        Value::Object(map) => {
            // single sensor object: one friendly line
            if map.contains_key("id") && map.contains_key("available") {
                let name = map.get("name").and_then(|v| v.as_str()).unwrap_or("");
                return match map.get("value") {
                    Some(Value::Null) | None =>
                        format!("{}: unavailable\n", name),
                    Some(v) => format!("{}: {} {}\n", name, v,
                        map.get("unit").and_then(|v| v.as_str()).unwrap_or("")),
                };
            }
            let mut out = String::new();
            for (k, v) in map {
                match v {
                    Value::Object(_) | Value::Array(_) => {
                        out.push_str(&format!("{}{}:\n{}", pad, k, human(v, indent + 1)));
                    }
                    Value::Null => out.push_str(&format!("{}{}: unavailable\n", pad, k)),
                    other => out.push_str(&format!("{}{}: {}\n", pad, k, other)),
                }
            }
            out
        }
        Value::Array(list) => {
            let mut out = String::new();
            for item in list.iter().take(50) {
                match item {
                    Value::Object(_) | Value::Array(_) =>
                        out.push_str(&format!("{}- {}", pad, human(item, indent + 1)
                            .trim_start())),
                    other => out.push_str(&format!("{}- {}\n", pad, other)),
                }
            }
            if list.len() > 50 {
                out.push_str(&format!("{}… {} more\n", pad, list.len() - 50));
            }
            out
        }
        other => format!("{}{}\n", pad, other),
    }
}

fn print_output(cli: &Cli, value: &Value) {
    if cli.pretty {
        println!("{}", serde_json::to_string_pretty(value).unwrap());
    } else if cli.json {
        println!("{}", value);
    } else {
        print!("{}", human(value, 0));
    }
    let _ = std::io::stdout().flush();
}

// ---------------- Unix socket IPC ----------------
// Newline-delimited JSON. Requests:
//   {"action":"get","metrics":["cpu.usage","cpu.temperature"]}
//   {"action":"get"}                      -> all sensor values
//   {"action":"list"}                     -> full sensor registry
//   {"action":"snapshot"}                 -> full snapshot document
//   {"action":"processes"} / {"action":"system"} / {"action":"hardware"}
//   {"action":"stream","metrics":[...],"interval_ms":1000}
// Responses are one JSON object per line.
fn ipc_handle(stream: UnixStream, shared: Arc<Shared>, cfg: Config) {
    let mut writer = match stream.try_clone() { Ok(w) => w, Err(_) => return };
    let reader = BufReader::new(stream);
    for line in reader.lines() {
        let Ok(line) = line else { break };
        if line.len() > 65536 {
            let _ = writeln!(writer, "{{\"error\":\"request too large\"}}");
            break;
        }
        let req: Value = match serde_json::from_str(&line) {
            Ok(v) => v,
            Err(_) => {
                let _ = writeln!(writer, "{{\"error\":\"invalid json\"}}");
                continue;
            }
        };
        let action = req.get("action").and_then(|v| v.as_str()).unwrap_or("get");
        let metrics: Option<Vec<String>> = req.get("metrics")
            .and_then(|v| v.as_array())
            .map(|list| list.iter()
                .filter_map(|v| v.as_str().map(|s| s.to_string())).collect());
        let interval = req.get("interval_ms").and_then(|v| v.as_u64())
            .unwrap_or(cfg.interval_ms).max(100);
        match action {
            "stream" => loop {
                let snap = shared.snapshot();
                let resp = json!({
                    "timestamp": snap.get("ts").and_then(|v| v.as_u64()).unwrap_or(0) / 1000,
                    "sensors": registry::values_map(&snap, metrics.as_deref()),
                });
                if writeln!(writer, "{}", resp).is_err() { return; }
                let _ = writer.flush();
                std::thread::sleep(Duration::from_millis(interval));
            },
            "list" | "sensors" => {
                let snap = shared.snapshot();
                let _ = writeln!(writer, "{}",
                    json!({"sensors": registry::registry(&snap)}));
            }
            "snapshot" | "all" => {
                let _ = writeln!(writer, "{}", shared.snapshot());
            }
            "processes" => {
                let _ = writeln!(writer, "{}", shared.processes());
            }
            "system" => {
                let _ = writeln!(writer, "{}", system_value());
            }
            "services" => {
                let _ = writeln!(writer, "{}", services_value());
            }
            "hardware" | "devices" => {
                let _ = writeln!(writer, "{}", hardware_summary(&shared.snapshot()));
            }
            "ping" => {
                let (latency, loss) = amo_backend::engine::ping(&cfg.ping_host);
                let _ = writeln!(writer, "{}",
                    json!({"latency_ms": latency, "packet_loss_percent": loss}));
            }
            "get" => {
                let snap = shared.snapshot();
                let resp = json!({
                    "timestamp": snap.get("ts").and_then(|v| v.as_u64()).unwrap_or(0) / 1000,
                    "sensors": registry::values_map(&snap, metrics.as_deref()),
                });
                let _ = writeln!(writer, "{}", resp);
            }
            other => {
                let _ = writeln!(writer, "{}",
                    json!({"error": "unknown action", "action": other}));
            }
        }
        let _ = writer.flush();
    }
}

fn run_ipc(shared: Arc<Shared>, cfg: Config) -> std::io::Result<()> {
    let path = std::path::Path::new(&cfg.socket_path);
    if let Some(parent) = path.parent() {
        std::fs::create_dir_all(parent)?;
    }
    let _ = std::fs::remove_file(path);
    let listener = UnixListener::bind(path)?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = std::fs::set_permissions(path,
            std::fs::Permissions::from_mode(0o660));
    }
    println!("IPC socket: {}", cfg.socket_path);
    for stream in listener.incoming() {
        match stream {
            Ok(s) => {
                let shared = Arc::clone(&shared);
                let cfg = cfg.clone();
                std::thread::spawn(move || ipc_handle(s, shared, cfg));
            }
            Err(e) => eprintln!("ipc accept error: {}", e),
        }
    }
    Ok(())
}

// ---------------- optional HTTP + WebSocket ----------------
fn http_respond_with_cache(stream: &mut std::net::TcpStream, status: &str,
                ctype: &str, cache_control: &str, body: &str) {
    let resp = format!(
        "HTTP/1.1 {}\r\nContent-Type: {}\r\nContent-Length: {}\r\n\
         Access-Control-Allow-Origin: *\r\n\
         Access-Control-Allow-Headers: X-API-Key, Authorization\r\n\
         Cache-Control: {}\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n{}",
        status, ctype, body.len(), cache_control, body);
    let _ = stream.write_all(resp.as_bytes());
}
fn http_respond(stream: &mut std::net::TcpStream, status: &str,
                ctype: &str, body: &str) {
    http_respond_with_cache(stream, status, ctype, "no-store", body);
}
fn authorized(head: &str, token: &Option<String>) -> bool {
    let Some(token) = token else { return true };
    head.lines().any(|l| {
        let lower = l.to_lowercase();
        lower.strip_prefix("x-api-key:")
            .map(|v| v.trim() == token).unwrap_or(false)
            || lower.strip_prefix("authorization:")
                .map(|v| v.trim().eq_ignore_ascii_case(
                    &format!("bearer {}", token))).unwrap_or(false)
    })
}

// minimal SHA-1 + base64 for the WebSocket handshake (no extra crates)
fn sha1(input: &[u8]) -> [u8; 20] {
    let mut h: [u32; 5] = [0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0];
    let bit_len = (input.len() as u64) * 8;
    let mut msg = input.to_vec();
    msg.push(0x80);
    while msg.len() % 64 != 56 { msg.push(0); }
    msg.extend_from_slice(&bit_len.to_be_bytes());
    for chunk in msg.chunks(64) {
        let mut w = [0u32; 80];
        for i in 0..16 {
            w[i] = u32::from_be_bytes(
                [chunk[i * 4], chunk[i * 4 + 1], chunk[i * 4 + 2], chunk[i * 4 + 3]]);
        }
        for i in 16..80 {
            w[i] = (w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16]).rotate_left(1);
        }
        let (mut a, mut b, mut c, mut d, mut e) = (h[0], h[1], h[2], h[3], h[4]);
        for (i, &wi) in w.iter().enumerate() {
            let (f, k) = match i {
                0..=19 => ((b & c) | ((!b) & d), 0x5A827999u32),
                20..=39 => (b ^ c ^ d, 0x6ED9EBA1),
                40..=59 => ((b & c) | (b & d) | (c & d), 0x8F1BBCDC),
                _ => (b ^ c ^ d, 0xCA62C1D6),
            };
            let tmp = a.rotate_left(5).wrapping_add(f).wrapping_add(e)
                .wrapping_add(k).wrapping_add(wi);
            e = d; d = c; c = b.rotate_left(30); b = a; a = tmp;
        }
        h[0] = h[0].wrapping_add(a); h[1] = h[1].wrapping_add(b);
        h[2] = h[2].wrapping_add(c); h[3] = h[3].wrapping_add(d);
        h[4] = h[4].wrapping_add(e);
    }
    let mut out = [0u8; 20];
    for (i, v) in h.iter().enumerate() {
        out[i * 4..i * 4 + 4].copy_from_slice(&v.to_be_bytes());
    }
    out
}
fn base64(data: &[u8]) -> String {
    const T: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::new();
    for chunk in data.chunks(3) {
        let b = [chunk[0], *chunk.get(1).unwrap_or(&0), *chunk.get(2).unwrap_or(&0)];
        out.push(T[(b[0] >> 2) as usize] as char);
        out.push(T[(((b[0] & 3) << 4) | (b[1] >> 4)) as usize] as char);
        out.push(if chunk.len() > 1 {
            T[(((b[1] & 15) << 2) | (b[2] >> 6)) as usize] as char
        } else { '=' });
        out.push(if chunk.len() > 2 { T[(b[2] & 63) as usize] as char } else { '=' });
    }
    out
}
fn ws_send_text(stream: &mut std::net::TcpStream, text: &str) -> std::io::Result<()> {
    let payload = text.as_bytes();
    let mut frame = vec![0x81u8];
    if payload.len() < 126 {
        frame.push(payload.len() as u8);
    } else if payload.len() <= 65535 {
        frame.push(126);
        frame.extend_from_slice(&(payload.len() as u16).to_be_bytes());
    } else {
        frame.push(127);
        frame.extend_from_slice(&(payload.len() as u64).to_be_bytes());
    }
    frame.extend_from_slice(payload);
    stream.write_all(&frame)?;
    stream.flush()
}

fn http_route(path: &str, shared: &Shared, cfg: &Config) -> Option<Value> {
    let snap = shared.snapshot();
    let section_cli = |section: &str| {
        let cli = Cli { section: Some(section.into()), ..Default::default() };
        build_output(&cli, shared, cfg)
    };
    let metric = |id: &str| {
        registry::select(&snap, &[id.to_string()]).into_iter().next().unwrap()
    };
    Some(match path {
        "/api/v1/health" => json!({"service": "amo-monitor",
            "version": VERSION, "status": "ok"}),
        "/api/v1/all" | "/api/v1/snapshot" => snap,
        "/api/v1/cpu" => section_cli("cpu"),
        "/api/v1/gpu" => section_cli("gpu"),
        "/api/v1/ram" | "/api/v1/memory" => section_cli("ram"),
        "/api/v1/disk" => section_cli("disk"),
        "/api/v1/network" => section_cli("network"),
        "/api/v1/battery" => section_cli("battery"),
        "/api/v1/fans" => section_cli("fans"),
        "/api/v1/temperatures" => section_cli("temperatures"),
        "/api/v1/processes" => section_cli("processes"),
        "/api/v1/system" => section_cli("system"),
        "/api/v1/devices" | "/api/v1/hardware" => section_cli("devices"),
        "/api/v1/sensors" => section_cli("sensors"),
        "/api/v1/services" => services_value(),
        "/api/v1/cpu/usage" => metric("cpu.usage"),
        "/api/v1/cpu/temperature" => metric("cpu.temperature"),
        "/api/v1/cpu/power" => metric("cpu.power"),
        "/api/v1/cpu/frequency" => metric("cpu.frequency"),
        "/api/v1/cpu/voltage" => metric("cpu.voltage"),
        "/api/v1/cpu/pl1" => metric("cpu.pl1"),
        "/api/v1/cpu/pl2" => metric("cpu.pl2"),
        "/api/v1/gpu/usage" => metric("gpu.usage"),
        "/api/v1/gpu/temperature" => metric("gpu.temperature"),
        "/api/v1/gpu/hotspot" => metric("gpu.hotspot"),
        "/api/v1/gpu/power" => metric("gpu.power"),
        "/api/v1/gpu/voltage" => metric("gpu.voltage"),
        "/api/v1/gpu/frequency" => metric("gpu.frequency"),
        "/api/v1/gpu/vram" => metric("gpu.vram.used"),
        "/api/v1/ram/usage" => metric("ram.usage"),
        "/api/v1/ram/free" => metric("ram.free"),
        "/api/v1/ram/available" => metric("ram.available"),
        "/api/v1/ram/cached" => metric("ram.cached"),
        "/api/v1/ram/speed" => metric("ram.speed"),
        "/api/v1/disk/active" => metric("disk.active"),
        "/api/v1/network/download" => metric("network.download"),
        "/api/v1/network/upload" => metric("network.upload"),
        "/api/v1/network/ping" => {
            let (latency, loss) = amo_backend::engine::ping(&cfg.ping_host);
            json!({"id": "network.ping", "value": latency,
                   "unit": "milliseconds", "available": latency.is_some(),
                   "packet_loss_percent": loss, "source": "ping"})
        }
        _ => return None,
    })
}

fn run_http(shared: Arc<Shared>, cfg: Config) {
    let token = std::env::var("AMO_API_TOKEN").ok().filter(|t| !t.is_empty());
    if cfg.http_host != "127.0.0.1" && cfg.http_host != "localhost"
        && token.is_none() {
        eprintln!("warning: HTTP on {} without AMO_API_TOKEN exposes \
                   hardware data to the network", cfg.http_host);
    }
    let listener = match TcpListener::bind((cfg.http_host.as_str(), cfg.http_port)) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("cannot bind HTTP {}:{} — {}", cfg.http_host, cfg.http_port, e);
            return;
        }
    };
    println!("HTTP API: http://{}:{}/api/v1/all (WebSocket: /api/v1/stream)",
        cfg.http_host, cfg.http_port);
    println!("Widget Studio UI: http://{}:{}/", cfg.http_host, cfg.http_port);
    for stream in listener.incoming() {
        let mut stream = match stream { Ok(s) => s, Err(_) => continue };
        let shared = Arc::clone(&shared);
        let cfg = cfg.clone();
        let token = token.clone();
        std::thread::spawn(move || {
            let _ = stream.set_read_timeout(Some(Duration::from_secs(5)));
            let mut buf = [0u8; 16384];
            let n = stream.read(&mut buf).unwrap_or(0);
            let req = String::from_utf8_lossy(&buf[..n]).into_owned();
            let head = req.split("\r\n\r\n").next().unwrap_or("").to_string();
            let mut first = head.lines().next().unwrap_or("").split_whitespace();
            let method = first.next().unwrap_or("GET");
            let raw_path = first.next().unwrap_or("/");
            let path = raw_path.split('?').next().unwrap_or("/").to_string();
            if method == "OPTIONS" {
                http_respond(&mut stream, "204 No Content", "text/plain", "");
                return;
            }
            if method != "GET" {
                http_respond(&mut stream, "405 Method Not Allowed",
                    "application/json", "{\"error\":\"only GET\"}");
                return;
            }
            // Embedded Widget Studio UI (public, no hardware data in assets).
            if let Some(asset) = web::asset(&path) {
                http_respond_with_cache(&mut stream, "200 OK",
                    asset.content_type, asset.cache_control, asset.body);
                return;
            }
            if path == "/favicon.ico" {
                http_respond(&mut stream, "204 No Content", "image/x-icon", "");
                return;
            }
            if path.starts_with("/api/") && !authorized(&head, &token) {
                http_respond(&mut stream, "401 Unauthorized", "application/json",
                    "{\"error\":\"missing or wrong X-API-Key\"}");
                return;
            }
            // WebSocket streaming
            if path == "/api/v1/stream"
                && head.to_lowercase().contains("upgrade: websocket") {
                let key = head.lines()
                    .find(|l| l.to_lowercase().starts_with("sec-websocket-key:"))
                    .and_then(|l| l.split(':').nth(1))
                    .map(|v| v.trim().to_string()).unwrap_or_default();
                let accept = base64(&sha1(format!(
                    "{}258EAFA5-E914-47DA-95CA-C5AB0DC85B11", key).as_bytes()));
                let resp = format!(
                    "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n\
                     Connection: Upgrade\r\nSec-WebSocket-Accept: {}\r\n\r\n", accept);
                if stream.write_all(resp.as_bytes()).is_err() { return; }
                loop {
                    let snap = shared.snapshot();
                    if ws_send_text(&mut stream, &snap.to_string()).is_err() {
                        break;
                    }
                    std::thread::sleep(Duration::from_millis(cfg.interval_ms.max(100)));
                }
                return;
            }
            // SSE fallback on the same path without upgrade
            if path == "/api/v1/stream" {
                let head_resp = "HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n\
                    Cache-Control: no-store\r\nAccess-Control-Allow-Origin: *\r\n\
                    Connection: close\r\n\r\n";
                if stream.write_all(head_resp.as_bytes()).is_err() { return; }
                loop {
                    let snap = shared.snapshot();
                    if stream.write_all(format!(
                        "event: snapshot\ndata: {}\n\n", snap).as_bytes()).is_err() {
                        break;
                    }
                    let _ = stream.flush();
                    std::thread::sleep(Duration::from_millis(cfg.interval_ms.max(100)));
                }
                return;
            }
            match http_route(&path, &shared, &cfg) {
                Some(value) => http_respond(&mut stream, "200 OK",
                    "application/json", &value.to_string()),
                None => http_respond(&mut stream, "404 Not Found",
                    "application/json", "{\"error\":\"not found\"}"),
            }
        });
    }
}

// ---------------- main ----------------
fn main() {
    let args: Vec<String> = std::env::args().collect();
    let cli = match parse_cli(&args) {
        Ok(c) => c,
        Err(e) => {
            eprintln!("{}", e);
            std::process::exit(2);
        }
    };
    let mut cfg = load_config(cli.config.as_deref());
    if let Some(v) = cli.interval_ms { cfg.interval_ms = v; }
    if let Some(v) = &cli.socket { cfg.socket_path = v.clone(); }
    if let Some(v) = &cli.host { cfg.http_host = v.clone(); }
    if let Some(v) = cli.port { cfg.http_port = v; }

    let shared = Shared::new();
    shared.refresh();
    // second sample after a short pause so rates are real, not zero
    std::thread::sleep(Duration::from_millis(300));
    shared.refresh();

    if cli.daemon || cli.web_on {
        shared.start_sampler(cfg.interval_ms);
        if cli.web_on {
            let shared_http = Arc::clone(&shared);
            let cfg_http = cfg.clone();
            std::thread::spawn(move || run_http(shared_http, cfg_http));
        }
        println!("amo-monitor {} daemon (interval {} ms)", VERSION, cfg.interval_ms);
        if let Err(e) = run_ipc(shared, cfg) {
            eprintln!("IPC socket error: {} — is /run/amo-monitor writable? \
                       Try --socket /tmp/amo-monitor.sock or run via systemd \
                       (RuntimeDirectory=amo-monitor).", e);
            std::process::exit(1);
        }
        return;
    }

    if cli.watch {
        loop {
            shared.refresh();
            print_output(&cli, &build_output(&cli, &shared, &cfg));
            std::thread::sleep(Duration::from_millis(cfg.interval_ms.max(100)));
        }
    }
    print_output(&cli, &build_output(&cli, &shared, &cfg));
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn sha1_known_vector() {
        // RFC 6455 example
        let accept = base64(&sha1(
            b"dGhlIHNhbXBsZSBub25jZQ==258EAFA5-E914-47DA-95CA-C5AB0DC85B11"));
        assert_eq!(accept, "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=");
    }
    #[test]
    fn cli_parsing() {
        let args: Vec<String> = ["amo-monitor", "--cpu-temp", "--json"]
            .iter().map(|s| s.to_string()).collect();
        let cli = parse_cli(&args).unwrap();
        assert_eq!(cli.metrics, vec!["cpu.temperature"]);
        assert!(cli.json);
        let args: Vec<String> = ["amo-monitor", "--daemon", "--web-on",
            "--port", "9000"].iter().map(|s| s.to_string()).collect();
        let cli = parse_cli(&args).unwrap();
        assert!(cli.daemon && cli.web_on && cli.port == Some(9000));
    }
    #[test]
    fn auth() {
        assert!(authorized("GET / HTTP/1.1", &None));
        let token = Some("secret".to_string());
        assert!(!authorized("GET / HTTP/1.1", &token));
        assert!(authorized("GET / HTTP/1.1\r\nX-API-Key: secret", &token));
    }
}
