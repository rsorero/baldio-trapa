#!/usr/bin/env python3
"""Build a redirect-only site for the old address, rsorero.github.io/baldio-trapa/.

Leaflets and messages already shared point to the old address. This writes an
index.html and a 404.html that send every old path, including its #section, to
the same path on the new address. GitHub Pages serves 404.html for any path it
doesn't have, so one file covers every page.

Usage: python3 tools/build_redirect.py <output dir>
"""
import sys
from pathlib import Path

NEW_URL = "https://baldio-trapa.pages.dev"
OLD_PREFIX = "/baldio-trapa"

PAGE = f"""<!DOCTYPE html>
<html lang="pt">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>Baldio de Santa Cruz da Trapa</title>
<meta property="og:title" content="O que se passa com o nosso baldio">
<meta property="og:image" content="{NEW_URL}/img/og-pt.png">
<link rel="canonical" href="{NEW_URL}/">
<meta http-equiv="refresh" content="0; url={NEW_URL}/">
<script>
(function () {{
  var p = location.pathname;
  if (p.indexOf("{OLD_PREFIX}") === 0) p = p.slice({len(OLD_PREFIX)});
  // Count the old link as a GoatCounter event with its original referrer, which the
  // redirect would otherwise replace with this page. Anonymous, no cookies.
  try {{ if (!navigator.webdriver && navigator.sendBeacon) navigator.sendBeacon("https://baldio-trapa.goatcounter.com/count?e=true&p=" + encodeURIComponent("old-link" + (p || "/") + location.hash) + "&t=" + encodeURIComponent("Old address") + "&r=" + encodeURIComponent(document.referrer) + "&rnd=" + Math.random().toString(36).slice(2)); }} catch (e) {{}}
  location.replace("{NEW_URL}" + (p || "/") + location.search + location.hash);
}})();
</script>
</head>
<body>
<p>Esta página mudou para <a href="{NEW_URL}/">{NEW_URL[8:]}</a>.<br>
This page has moved to <a href="{NEW_URL}/">{NEW_URL[8:]}</a>.</p>
</body>
</html>
"""


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
    out.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "404.html"):
        (out / name).write_text(PAGE, encoding="utf-8")
    print(f"Redirect pages written to {out}/")


if __name__ == "__main__":
    main()
