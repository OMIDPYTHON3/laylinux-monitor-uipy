//! Embedded Widget Studio UI.
//!
//! The dependency-free frontend in `web/` is compiled into the binary and
//! served by the existing optional HTTP server (`--web-on`) at `/`:
//!
//!   GET /                 Widget Studio (index.html)
//!   GET /widget           alias of /
//!   GET /assets/styles.css, /styles.css
//!   GET /assets/<name>.js catalog, renderers and app code
//!
//! The API under `/api/*` keeps its own optional `AMO_API_TOKEN` check; the
//! static UI itself contains no hardware data so it stays public.

pub struct Asset {
    pub content_type: &'static str,
    pub cache_control: &'static str,
    pub body: &'static str,
}

const CACHE_HTML: &str = "no-cache";
const CACHE_ASSET: &str = "no-cache";

macro_rules! js {
    ($file:literal) => {
        include_str!(concat!("../web/", $file))
    };
}

/// Resolve a request path to an embedded UI asset.
pub fn asset(path: &str) -> Option<Asset> {
    let (content_type, cache_control, body) = match path {
        "/" | "/index.html" | "/widget" | "/widget/" | "/widget.html" => {
            ("text/html; charset=utf-8", CACHE_HTML, js!("index.html"))
        }
        "/styles.css" | "/assets/styles.css" => {
            ("text/css; charset=utf-8", CACHE_ASSET, js!("styles.css"))
        }
        "/assets/themes.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("themes.js")),
        "/assets/catalog-original.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("catalog-original.js")),
        "/assets/catalog-lab.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("catalog-lab.js")),
        "/assets/catalog-tickers.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("catalog-tickers.js")),
        "/assets/catalog-curated.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("catalog-curated.js")),
        "/assets/designs.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("designs.js")),
        "/assets/core.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("core.js")),
        "/assets/renderers-ticker.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("renderers-ticker.js")),
        "/assets/renderers-original-a.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("renderers-original-a.js")),
        "/assets/renderers-original-b.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("renderers-original-b.js")),
        "/assets/renderers-lab-1.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("renderers-lab-1.js")),
        "/assets/renderers-lab-2.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("renderers-lab-2.js")),
        "/assets/renderers-lab-3.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("renderers-lab-3.js")),
        "/assets/renderers-lab-4.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("renderers-lab-4.js")),
        "/assets/renderers-lab-5.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("renderers-lab-5.js")),
        "/assets/ui.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("ui.js")),
        "/assets/app.js" => ("text/javascript; charset=utf-8", CACHE_ASSET, js!("app.js")),
        _ => return None,
    };
    Some(Asset { content_type, cache_control, body })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ui_routes_are_embedded() {
        for path in [
            "/", "/index.html", "/widget", "/assets/styles.css", "/styles.css",
            "/assets/themes.js", "/assets/catalog-original.js", "/assets/catalog-lab.js",
            "/assets/catalog-tickers.js", "/assets/catalog-curated.js", "/assets/designs.js",
            "/assets/core.js", "/assets/renderers-ticker.js", "/assets/renderers-original-a.js",
            "/assets/renderers-original-b.js", "/assets/renderers-lab-1.js",
            "/assets/renderers-lab-2.js", "/assets/renderers-lab-3.js",
            "/assets/renderers-lab-4.js", "/assets/renderers-lab-5.js",
            "/assets/ui.js", "/assets/app.js",
        ] {
            let a = asset(path).unwrap_or_else(|| panic!("missing asset route {path}"));
            assert!(!a.body.is_empty(), "empty asset for {path}");
        }
        assert!(asset("/assets/../Cargo.toml").is_none());
        assert!(asset("/api/v1/all").is_none());
    }

    #[test]
    fn index_references_only_served_assets() {
        let index = asset("/").unwrap().body;
        for needle in ["assets/styles.css", "assets/core.js", "assets/ui.js", "assets/app.js"] {
            assert!(index.contains(needle), "index.html should reference {needle}");
        }
        // Every script src in index.html must resolve to an embedded asset.
        for part in index.split("src=\"").skip(1) {
            let src = part.split('"').next().unwrap_or("");
            assert!(asset(&format!("/{src}")).is_some(), "unserved script {src}");
        }
        for part in index.split("href=\"assets/").skip(1) {
            let href = part.split('"').next().unwrap_or("");
            assert!(asset(&format!("/assets/{href}")).is_some(), "unserved stylesheet {href}");
        }
    }
}
