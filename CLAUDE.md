# Notes for working on this site

## Always update both languages

The site has two versions: `pt/index.html` (Portuguese) and `en/index.html` (English). **Every change goes into both files, in the same commit.** This includes:

- the "Agora"/"Now" tab, news, timeline, sources and questions;
- the interest-map data inside each page (`SRC`, `TL`, actors);
- both A4 leaflets. Each page holds two: `#leaflet`, in the page's own language, and `#leaflet-alt`, in the other language. The Portuguese leaflet text is therefore in both files, and so is the English one;
- the root `index.html`, link-preview tags and `img/og-pt.png` / `img/og-en.png` when the key figures change.

Before committing, check that both files changed and that the change reads naturally in each language.

## Other conventions

- Section ids are the same in both languages (for example `#delegation`, `#q-dec17`), so direct links survive the language switch. Don't rename them; they are listed in the README.
- Share pages (`/pt/s/convene/`, `/en/s/convene/`, …) give sections their own link preview. `tools/build_site.py` generates them when the site is published; never commit them. The section list is `SECTIONS` in that script. If a listed id disappears from a page, the build stops and the site keeps its previous version.
- Every tab has a row of index tags under its title (`<nav class="jump noprint">`), one tag per section heading, in page order. When you add, remove, rename or reorder a section on any tab, update that tab's tags in both languages in the same commit. Before committing, run `python3 tools/check_index_tags.py`; it lists any section without a tag and any tag without a section.
- Keep the line `const SHARE_PAGES=[];` in both pages as it is. The build fills it in.
- Each leaflet must print on one A4 page. Check by printing to PDF (body class `print-leaflet` or `print-leaflet-alt`, print media) and counting pages.
- Each piece of information carries a label: Escrito/Written, Dito em reunião/Said at a meeting, Relatado/Reported, A nossa leitura/Our reading. The site takes no position for or against the proposal.
- After merging to `main`, check the published site at https://baldio-trapa.pages.dev/ (Cloudflare Pages takes a minute or two). Cloudflare also builds a preview of every other branch at `https://<branch>.baldio-trapa.pages.dev/`.
