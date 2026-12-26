"""Puts a fresh build of NusaBI under site/public/report, with the look of this site.

NUSABI_BASE=/report/ VITE_DUCKDB_URL=/duckdb npx vite build     in the NusaBI repository
python -m nusabi.embed path/to/NusaBI/dist
"""

import shutil
import sys
from pathlib import Path

from .report import OUT

THEME = """/* The look of Cause for Alarm for the reading mode of NusaBI. */
@font-face { font-family: Overpass; src: url('/fonts/overpass.woff2') format('woff2'); font-weight: 100 900; font-display: swap; }
:root { --chart-font: Overpass, system-ui, sans-serif; --accent: #1b2a4a; --accent-text: #1b2a4a; --accent-soft: #fff1c7; --selected: #ffc62926; --focus: #23709c; --text-primary: #16223c; --text-secondary: #46536d; --text-muted: #66718a; --border: #dfe5ec; --border-strong: #b7c2d0; --mark: #d3202f; --mark-soft: #fde4e4; --surface: #ffffff; --surface-2: #f3f6f9; --reader-head: #ffc629; --reader-ink: #16223c; }
body, .reader { font-family: Overpass, system-ui, sans-serif; }
.reader { --reader-pad: clamp(16px, 4vw, 56px); }
.reader-head { background-image: radial-gradient(circle, rgb(22 34 60 / 0.2) 0 2.6px, transparent 3px); background-size: 14px 14px; background-position: 0 4px; background-repeat: repeat-x; }
.reader-bar h1 { font-size: 26px; font-weight: 850; letter-spacing: -0.025em; }
.reader-bar h1::after { content: 'made with NusaBI, the BI tool I built'; margin-left: 14px; font-size: 15px; font-weight: 500; letter-spacing: 0; }
.reader-tabs button { border-radius: 9px 9px 0 0; font-size: 16px; padding: 10px 18px 11px; opacity: 1; }
.reader-frame { border-top: 0; }
.reader-title h3 { font-size: 20px; font-weight: 800; letter-spacing: -0.012em; }
.reader-title p { font-size: 15px; max-width: 82ch; }
.reader-text h2 { font-size: clamp(28px, 3vw, 42px); font-weight: 850; letter-spacing: -0.03em; max-width: 26ch; }
.reader-text p { font-size: 17.5px; }
.reader [data-testid='visual-card'] { border-left: 5px solid var(--reader-head); padding-left: 14px; }
.reader [data-testid='visual-card'] .\\@container > :first-child { font-size: 42px; font-weight: 850; }
.reader table { font-size: 15px; }
@media (max-width: 760px) { .reader-bar h1::after { display: block; margin: 4px 0 0; } .reader [data-testid='visual-card'] .\\@container > :first-child { font-size: 30px; } }
/* The list of a filter is taller than its box. While it is open the box does not cut it off, and it lies on top of what stands below.
   "Clear selection" stands below the button and waits until the list is closed, so nothing moves while a person chooses. */
[data-testid='visual-slicer']:has([aria-haspopup='listbox'][aria-expanded='true']) { overflow: visible; }
.react-grid-item:has([aria-haspopup='listbox'][aria-expanded='true']) { z-index: 40; }
[data-testid='visual-slicer'] input[type='search'] { flex-shrink: 0; }
[data-testid='visual-slicer'] button:has(+ [aria-haspopup='listbox']) { order: 1; }
[data-testid='visual-slicer'] button:has(+ [aria-expanded='true']) { display: none; }
"""


def main(dist: Path) -> None:
    shutil.rmtree(OUT / "assets", ignore_errors=True)
    shutil.copytree(dist / "assets", OUT / "assets", ignore=shutil.ignore_patterns("*.csv"))
    shutil.copy(dist / "favicon.svg", OUT / "favicon.svg")
    (OUT / "theme.css").write_text(THEME)
    page = (dist / "index.html").read_text().replace('lang="id"', 'lang="en"')
    start, end = page.index("<title>"), page.index("</title>") + len("</title>")
    page = page[:start] + "<title>Cause for Alarm, live dashboard in NusaBI</title>" + page[end:]
    extra = '  <link rel="stylesheet" href="/report/theme.css" />\n    <link rel="preload" as="fetch" crossorigin href="/report/publish.json" />\n    <link rel="preload" as="fetch" crossorigin href="/report/data/alarm.nusabi.json" />\n  </head>'
    (OUT / "index.html").write_text(page.replace("</head>", extra, 1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
