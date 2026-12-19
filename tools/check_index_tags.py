#!/usr/bin/env python3
"""Check that each tab's index tags (the `nav.jump` row of links under the
title) list every section heading of that tab, and nothing else.

A section is an <h2> inside a tab (`section.sheet`): its own id, or the id of
the element that wraps it (`<div class="block" id="map"><h2>Maps`). On the
"What it means for me" tab the sections are the `details.theme` blocks, linked with
`data-jump`.

Run from the repository root:  python3 tools/check_index_tags.py
Exits 1 and lists the differences when a tab's tags are out of date.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEET_RE = re.compile(r'<section class="sheet prose" data-sheet="(\w+)"')


def sections(name, body):
    ids = []
    for m in re.finditer(r"<h2([^>]*)>", body):
        own = re.search(r'id="([^"]+)"', m.group(1))
        if own:
            ids.append(own.group(1))
            continue
        # id on the wrapping element just before the heading
        before = body[max(0, m.start() - 200):m.start()]
        wrap = re.findall(r'id="([^"]+)"[^>]*>\s*(?:<summary>)?\s*$', before)
        ids.append(wrap[-1] if wrap else "?")
    if name == "concerns":
        ids += re.findall(r'class="theme" id="([^"]+)"', body)
    return ids


def tags(body):
    nav = re.search(r'class="jump noprint"[^>]*>(.*?)</(?:nav|div)>', body, re.S)
    if not nav:
        return None
    out = []
    for m in re.finditer(r'<a href="#([^"]+)"(?: data-jump="([^"]+)")?', nav.group(1)):
        out.append(m.group(2) or m.group(1))
    return out


def main():
    problems = []
    for lang in ("pt", "en"):
        html = (ROOT / lang / "index.html").read_text(encoding="utf-8")
        for m in SHEET_RE.finditer(html):
            body = html[m.start():html.find("</section>", m.start())]
            name = m.group(1)
            want, have = sections(name, body), tags(body)
            if have is None:
                problems.append(f"{lang} {name}: no index tags (nav.jump)")
                continue
            missing = [s for s in want if s not in have]
            extra = [t for t in have if t not in want]
            if missing:
                problems.append(f"{lang} {name}: sections without a tag: {', '.join(missing)}")
            if extra:
                problems.append(f"{lang} {name}: tags without a section: {', '.join(extra)}")
            if not missing and not extra and want != have:
                problems.append(f"{lang} {name}: tags not in page order")
    if problems:
        print("\n".join(problems))
        return 1
    print("Index tags match the sections on every tab (pt and en).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
