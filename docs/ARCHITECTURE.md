# Architecture

```
          Hardware Sensors (procfs / sysfs / hwmon / nvidia-smi / dmidecode)
                             |
                   Rust Monitoring Engine  (src/engine.rs)
                             |
                    Sensor Registry        (src/registry.rs)
                             |
                      Shared Data Cache    (daemon sampler thread)
              +--------------+--------------+----------------+
              v              v              v                v
             CLI        Unix IPC       HTTP/WebSocket    Widget Studio
              |              |           (optional)       (embedded UI,
           Scripts     Python SDK       External apps     same server)
                       Rust / C / Go
```

One engine, one registry, one cache. The daemon collects hardware data
once per interval; every client reads the cached snapshot, so N clients
never cause N hardware reads. HTTP is never mandatory and is off unless
`--web-on` is given; the engine works headless without a browser. When
`--web-on` is enabled, `src/web.rs` serves the dependency-free Widget
Studio (`web/`, embedded with `include_str!`) at `/` and `/assets/*`
alongside `/api/v1/*`, so there is no frontend build step or runtime
asset directory.
