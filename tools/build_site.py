#!/usr/bin/env python3
"""Build the published copy of the site, adding one share page per shareable section.

WhatsApp and Facebook never see the "#convene" part of a link, so every section
link previews as the main page. A share page (/pt/s/convene/) carries that
section's own preview title and description, then sends the reader straight to
/pt/#convene. The pages exist only in the published copy, never in the repo.

Usage: python3 tools/build_site.py OUTPUT_DIR [--base-url URL]
Standard library only.
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGS = ("pt", "en")
BASE_URL = "https://baldio-trapa.pages.dev/"

# The six tabs always get a share page. Add a section id here to give it one too.
SECTIONS = ["convene", "letter", "letter-suspend", "delegation", "questions", "map", "law-2026"]

# Preview text normally comes from the page itself. These sections open with a
# form, a note or a map instead of a summary, so their text is written here.
DESCRIPTIONS = {
    "pt": {
        "letter": "Modelo de carta, pronto a copiar, para pedir à Junta e à Mesa as atas, o acordo de delegação, a proposta da Antarr e a minuta do contrato.",
        "letter-suspend": "Carta de moradores à Junta, para assinar: pede a minuta do contrato, os documentos e a ata de 31 out., e que nada seja assinado antes de haver respostas.",
        "questions": "Perguntas sobre a proposta da Antarr para levar às reuniões, organizadas pelo momento em que fazem sentido.",
        "map": "Mapas com a área aproximada da proposta da Antarr em Santa Cruz da Trapa e o plano para Carvalhais. Só o mapa do contrato é oficial.",
    },
    "en": {
        "letter": "A letter, ready to copy, asking the Junta and the Mesa for the minutes, the delegation agreement, Antarr's proposal and the draft contract.",
        "letter-suspend": "A residents' letter to the Junta, for signing: it asks for the draft contract, the documents and the 31 Oct minutes, and for nothing to be signed before there are answers.",
        "questions": "Questions about Antarr's proposal to bring to meetings, organised by when they matter.",
        "map": "Maps of the approximate area of Antarr's proposal in Santa Cruz da Trapa and the plan for Carvalhais. Only the contract's map is official.",
    },
}

# The line in each page's script that the build fills with the list of share pages.
MARKER = "const SHARE_PAGES=[];"
NOT_PUBLISHED = ("tools/", ".github/", ".gitignore")
MAX_DESCRIPTION = 200
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children = tag, attrs, parent, []

    def walk(self):
        for child in self.children:
            if isinstance(child, Node):
                yield child
                yield from child.walk()

    def text(self):
        if "ev" in (self.attrs.get("class") or "").split():  # reliability labels such as "Escrito"
            return ""
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)


class Tree(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = self.current = Node("root", {}, None)
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs), self.current)
        self.current.children.append(node)
        if tag not in VOID:
            self.current = node

    def handle_startendtag(self, tag, attrs):
        self.current.children.append(Node(tag, dict(attrs), self.current))

    def handle_endtag(self, tag):
        node = self.current
        while node and node.tag != tag:
            node = node.parent
        if node and node.parent:
            self.current = node.parent

    def handle_data(self, data):
        self.current.children.append(data)


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def shorten(text):
    """Keep whole sentences up to the limit, or cut at a word if the first one is longer."""
    if len(text) <= MAX_DESCRIPTION:
        return text
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s+[A-ZÀ-Ý«“\"])", text) if 60 <= m.end() <= MAX_DESCRIPTION]
    if ends:
        return text[: ends[-1]]
    return text[: MAX_DESCRIPTION - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def describe(scope, heading):
    """First real sentence after the heading: a paragraph, or failing that a list item."""
    seen = False
    for node in scope.walk():
        if node is heading:
            seen = True
        elif seen and node.tag in ("p", "li"):
            text = clean(node.text())
            if len(text) >= 40:
                return shorten(text)
    return None


def read_page(lang):
    root = Tree((ROOT / lang / "index.html").read_text(encoding="utf-8")).root
    meta = {n.attrs.get("property"): n.attrs.get("content") for n in root.walk() if n.tag == "meta"}
    sheets = {n.attrs["data-sheet"]: n for n in root.walk() if n.tag == "section" and "data-sheet" in n.attrs}
    pages = []
    for anchor in [*sheets, *SECTIONS]:
        if anchor in sheets:
            scope = sheets[anchor]
            heading = next((n for n in scope.walk() if n.tag == "h1"), None)
        else:
            target = next((n for s in sheets.values() for n in s.walk() if n.attrs.get("id") == anchor), None)
            if target is None:
                sys.exit(f"{lang}/index.html has no section #{anchor}. Restore the id, or remove it from SECTIONS.")
            is_heading = target.tag in ("h2", "h3")
            scope = target.parent if is_heading else target
            heading = target if is_heading else next((n for n in scope.walk() if n.tag in ("h2", "h3")), None)
        if heading is None:
            sys.exit(f"{lang}/index.html: #{anchor} has no heading.")
        pages.append({
            "anchor": anchor,
            "title": clean(heading.text()),
            "description": DESCRIPTIONS[lang].get(anchor) or describe(scope, heading) or meta["og:description"],
        })
    return meta, pages


def share_page(lang, meta, page, base_url):
    site = meta["og:title"].split(":")[0]
    e = lambda value: html.escape(value, quote=True)
    target = f"../../#{page['anchor']}"
    # og:url must be this page: Facebook reads the preview from whatever og:url names.
    # The redirect is a script, which preview crawlers ignore; noscript covers browsers without it.
    # Before it, a beacon counts the opened link as a GoatCounter event with its original referrer
    # (anonymous, no cookies); the redirect would otherwise hide where the reader came from.
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{e(page['title'])} · {e(site)}</title>
<link rel="icon" href="../../../favicon.ico" sizes="48x48">
<link rel="icon" href="../../../img/favicon.svg" type="image/svg+xml">
<meta name="description" content="{e(page['description'])}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(page['title'])} · {e(site)}">
<meta property="og:description" content="{e(page['description'])}">
<meta property="og:url" content="{e(base_url)}{lang}/s/{page['anchor']}/">
<meta property="og:locale" content="{e(meta['og:locale'])}">
<meta property="og:image" content="{e(meta['og:image'])}">
<meta property="og:image:type" content="{e(meta['og:image:type'])}">
<meta property="og:image:width" content="{e(meta['og:image:width'])}">
<meta property="og:image:height" content="{e(meta['og:image:height'])}">
<meta property="og:image:alt" content="{e(meta['og:image:alt'])}">
<meta name="twitter:card" content="summary_large_image">
<script>
try{{ if(!navigator.webdriver && navigator.sendBeacon) navigator.sendBeacon("https://baldio-trapa.goatcounter.com/count?e=true&p="+encodeURIComponent("open-link/{lang}/{page['anchor']}")+"&t="+encodeURIComponent("Link: {lang}/{page['anchor']}")+"&r="+encodeURIComponent(document.referrer)+"&rnd="+Math.random().toString(36).slice(2)); }}catch(e){{}}
location.replace("{target}");
</script>
<noscript><meta http-equiv="refresh" content="0; url={target}"></noscript>
</head>
<body><p><a href="{target}">{e(page['title'])}</a></p></body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", type=Path)
    parser.add_argument("--base-url", default=BASE_URL)
    args = parser.parse_args()
    out, base_url = args.output.resolve(), args.base_url.rstrip("/") + "/"
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} is not empty; choose a new folder.")

    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    for name in filter(None, tracked.split("\0")):
        if not name.startswith(NOT_PUBLISHED):
            (out / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, out / name)

    for lang in LANGS:
        meta, pages = read_page(lang)
        for page in pages:
            folder = out / lang / "s" / page["anchor"]
            folder.mkdir(parents=True)
            (folder / "index.html").write_text(share_page(lang, meta, page, base_url), encoding="utf-8")
            print(f"{base_url}{lang}/s/{page['anchor']}/\n    {page['title']}\n    {page['description']}")
        index = out / lang / "index.html"
        source = index.read_text(encoding="utf-8")
        if source.count(MARKER) != 1:
            sys.exit(f"{lang}/index.html must contain this line exactly once: {MARKER}")
        filled = f"const SHARE_PAGES={json.dumps([p['anchor'] for p in pages])};"
        index.write_text(source.replace(MARKER, filled), encoding="utf-8")


if __name__ == "__main__":
    main()
