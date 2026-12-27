#!/usr/bin/env python3
"""Build a redirect-only site for the old address, rsorero.github.io/baldio-trapa/.

Leaflets and messages already shared point to the old address. For every page
of the real site (including the share pages), this writes a page at the same
path that keeps that page's link-preview tags, so WhatsApp and Facebook still
show the right preview, and sends visitors to the same path, with its
#section, on the new address. A 404.html does the same for any other path.

Usage: python3 tools/build_redirect.py <output dir>
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

NEW_URL = "https://baldio-trapa.pages.dev"
OLD_PREFIX = "/baldio-trapa"
ROOT = Path(__file__).resolve().parent.parent

# Tags copied from each real page's <head> into its redirect page.
KEEP = re.compile(
    r'<title>.*?</title>|<meta (?:property="og:|name="twitter:|name="description")[^>]*>',
    re.S,
)

DEFAULT_HEAD = f"""<title>Baldio de Santa Cruz da Trapa</title>
<meta property="og:title" content="O que se passa com o nosso baldio">
<meta property="og:image" content="{NEW_URL}/img/og-pt.png">"""

TEMPLATE = """<!DOCTYPE html>
<html lang="pt">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
{head}
<link rel="canonical" href="{target}">
<meta http-equiv="refresh" content="0; url={target}">
<script>
(function () {{
  var p = location.pathname;
  if (p.indexOf("{prefix}") === 0) p = p.slice({prefix_len});
  // Count the old link as a GoatCounter event with its original referrer, which the
  // redirect would otherwise replace with this page. Anonymous, no cookies.
  try {{ if (!navigator.webdriver && navigator.sendBeacon) navigator.sendBeacon("https://baldio-trapa.goatcounter.com/count?e=true&p=" + encodeURIComponent("old-link" + (p || "/") + location.hash) + "&t=" + encodeURIComponent("Old address") + "&r=" + encodeURIComponent(document.referrer) + "&rnd=" + Math.random().toString(36).slice(2)); }} catch (e) {{}}
  location.replace("{new}" + (p || "/") + location.search + location.hash);
}})();
</script>
</head>
<body>
<p>Esta página mudou para <a href="{target}">{short}</a>.<br>
This page has moved to <a href="{target}">{short}</a>.</p>
</body>
</html>
"""


def page(head, path):
    target = f"{NEW_URL}/{path}"
    return TEMPLATE.format(head=head, target=target, prefix=OLD_PREFIX, prefix_len=len(OLD_PREFIX),
                           new=NEW_URL, short=NEW_URL[len("https://"):])


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        site = Path(tmp) / "site"
        subprocess.run([sys.executable, str(ROOT / "tools" / "build_site.py"), str(site)], check=True)
        count = 0
        for html in site.rglob("*.html"):
            rel = html.relative_to(site)
            head = "\n".join(KEEP.findall(html.read_text(encoding="utf-8").split("</head>")[0])) or DEFAULT_HEAD
            path = rel.as_posix()
            path = path[: -len("index.html")] if path.endswith("index.html") else path
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(page(head, path), encoding="utf-8")
            count += 1
    (out / "404.html").write_text(page(DEFAULT_HEAD, ""), encoding="utf-8")
    print(f"{count} redirect pages and 404.html written to {out}/")


if __name__ == "__main__":
    main()
