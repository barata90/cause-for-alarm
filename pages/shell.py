"""The frame of every page, and the small drawings that several pages share. No framework, no build step for the text."""

import json
import math
from html import escape as esc

from morning.sources import DATA, SITE

REPO = "https://github.com/barata90/cause-for-alarm"
STOPS = [("Start", "/"), ("This morning", "/today"), ("Requests", "/requests"), ("Data checks", "/checks"), ("NusaBI", "/nusabi"), ("Skills", "/skills")]
BLUE, SOFT, INK, RED = "#23709c", "#8db4cb", "#16223c", "#d3202f"


def load(name):
    return json.loads((DATA / f"{name}.json").read_text())


def code(path, label=None):
    return f'<a href="{REPO}/blob/main/{path}">{esc(label or path)}</a>'


def page(file, title, description, body, current, script=""):
    nav = "".join(f'<li><a href="{h}"{" aria-current=page" if h == current else ""}>{n}</a></li>' for n, h in STOPS)
    url = "https://cause-for-alarm.vercel.app" + ("" if file == "index" else f"/{file}")
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:image" content="https://cause-for-alarm.vercel.app/img/card.png"><meta property="og:url" content="{url}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="preload" href="/fonts/overpass.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/style.css">{script}
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
<header class="top"><div class="wrap"><a class="brand" href="/">Cause for Alarm</a><nav aria-label="Pages"><ul class="stops">{nav}</ul></nav></div><div class="edge"></div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap two"><div><p>Built by Amrin Barata, statistician and master's student in artificial intelligence.</p><p><a href="{REPO}">Code on GitHub</a></p></div>
<div><p>Data: <a href="https://data.gov.my/data-catalogue/ridership_od_rapidrail_daily">data.gov.my</a>, the open data portal of Malaysia, licence CC BY 4.0. The normal values and the findings are my own work and have not been reviewed by the publisher or by any operator.</p><p>The teams and their questions are invented. The answers are not.</p></div></div></footer>
</body>
</html>
"""
    (SITE / f"{file}.html").write_text(html)


def bars(rows, value, label, *, width=760, height=250, highlight=(), normal=None, unit="", every=1, fmt=None, top=None, names=None, size=14, strong=()):
    """Columns with an optional mark for the normal value."""
    fmt = fmt or (lambda v: f"{v:,.0f}")
    peak = top or max(max(r[value] or 0, (r[normal] or 0) if normal else 0) for r in rows) * 1.1
    step, base = width / len(rows), height - 34
    y = lambda v: 14 + (base - 14) * (1 - v / peak)  # noqa: E731
    out, values, labels = [], [], []
    for i, r in enumerate(rows):
        x, w = i * step + step * 0.14, step * 0.72
        hit = r[label] in highlight
        out.append(
            f'<rect x="{x:.1f}" y="{y(r[value]):.1f}" width="{w:.1f}" height="{max(0, base - y(r[value])):.1f}" rx="2" fill="{RED if hit else BLUE if r[label] in strong else SOFT}"><title>{esc(str(r[label]))}: {fmt(r[value])}{unit}</title></rect>'
        )
        if normal and r[normal]:
            out.append(f'<path d="M{x - 2:.1f} {y(r[normal]):.1f}h{w + 4:.1f}" stroke="{INK}" stroke-width="2.4"/>')
        if hit:
            values.append((x + w / 2, f'<text x="{x + w / 2:.1f}" y="{y(r[value]) - 7:.1f}" text-anchor="middle" font-size="{size + 2}" font-weight="800" style="fill:{RED}">{fmt(r[value])}</text>'))
        if i % every == 0 or hit:
            words = names(r) if names else str(r[label])
            if words:
                x = min(max(x + w / 2, len(words) * size * 0.27), width - len(words) * size * 0.27)
                labels.append((0 if hit else 1, x, len(words) * size * 0.6, f'<text x="{x:.1f}" y="{height - 12}" text-anchor="middle" font-size="{size}">{esc(words)}</text>'))
    # Words never sit on top of each other: the marked days come first, the rest where there is room.
    last = -1e9
    for x, text in values:
        if x - last > size * 3.1:
            out.append(text)
            last = x
    placed = []
    for _, x, wide, text in sorted(labels, key=lambda s: s[:2]):
        if all(abs(x - px) > (wide + pw) / 2 + 4 for px, pw in placed):
            out.append(text)
            placed.append((x, wide))
    out.append(f'<path d="M0 {base}H{width}" stroke="{INK}" stroke-width="1.5"/>')
    return f'<svg viewBox="0 0 {width} {height}" role="img">{"".join(out)}</svg>'


def hbars(rows, *, width=760, row=34, left=210, fmt=None, color=BLUE, size=16):
    """rows: (label, value, highlight)"""
    fmt = fmt or (lambda v: f"{v:,.0f}")
    peak = max(abs(v) for _, v, _ in rows)
    out = []
    for i, (name, v, hit) in enumerate(rows):
        y = i * row
        w = (width - left - size * 4.6) * abs(v) / peak
        out.append(f'<text x="{left - 12}" y="{y + 21}" text-anchor="end" font-size="{size}"{f""" style="fill:{INK};font-weight:700" """ if hit else ""}>{esc(name)}</text>')
        out.append(f'<rect x="{left}" y="{y + 6}" width="{w:.1f}" height="{row - 13}" rx="3" fill="{color if hit else SOFT}"/>')
        out.append(f'<text x="{left + w + 9:.1f}" y="{y + 21}" font-size="{size}" style="fill:{INK};font-weight:700">{fmt(v)}</text>')
    return f'<svg viewBox="0 0 {width} {len(rows) * row}" role="img">{"".join(out)}</svg>'


def line_map(stops, *, width=1240, up=120, down=90, both=True, marks=None, scale=None, normal=True, names="all", size=15, edge=None):
    """The stations of one line in travel order: people in above, people out below. The red ones need a look."""
    n = len(stops)
    step = (width - (edge or (110 if names == "all" else 60))) / n
    marks = marks if marks is not None else {s["code"] for s in stops if s["signal"] != "normal"}
    peak = scale or max(max(s["people_in"], s["people_out"], (s["normal"] or 0) / 2 if normal else 0) for s in stops)
    w = min(34, step * 0.6)
    base = up + 16
    out = [f'<path class="rail" d="M{step / 2 + 4:.1f} {base}H{step * (n - 0.5) + 4:.1f}"/>']
    label_y = base + (down if both else 10) + 26
    for i, s in enumerate(stops):
        x = step * (i + 0.5) + 4
        hit = s["code"] in marks
        c = " hit" if hit else ""
        a, b = s["people_in"] / peak * up, s["people_out"] / peak * up
        if a > 0.4:
            out.append(f'<rect class="bar{c}" x="{x - w / 2:.1f}" y="{base - 5 - a:.1f}" width="{w:.1f}" height="{a:.1f}" rx="2.5"/>')
        if both and b > 0.4:
            out.append(f'<rect class="bar out{c}" x="{x - w / 2:.1f}" y="{base + 5}" width="{w:.1f}" height="{min(b, down):.1f}" rx="2.5"/>')
        if normal and s["normal"]:
            h = s["normal"] / 2 / peak * up
            out.append(f'<path class="normal" d="M{x - w / 2 - 4:.1f} {base - 5 - h:.1f}h{w + 8:.1f}"/>')
        out.append(f'<circle class="stop{c}" cx="{x:.1f}" cy="{base}" r="{9 if hit else 6}"><title>{esc(s["station"])}: {s["people_in"]:,} in, {s["people_out"]:,} out</title></circle>')
        if names == "all" or hit or i in (0, n - 1):
            out.append(f'<text class="{c.strip()}" x="{x - 5:.1f}" y="{label_y}" font-size="{size}" transform="rotate(38 {x - 5:.1f} {label_y})">{esc(s["station"])}</text>')
    longest = max(len(s["station"]) for s in stops)
    h = label_y + math.sin(math.radians(38)) * longest * size * 0.56 + 6
    return f'<div class="line" style="--min:{min(width, int(n * 27 + 60))}px"><svg viewBox="0 0 {width} {h:.0f}" role="img" aria-label="Stations in travel order with people in and people out">{"".join(out)}</svg></div>'


def fit(wide, phone):
    """Two drawings of the same thing: a phone gets fewer marks with readable text, not a shrunken poster."""
    return f'<div class="wide">{wide}</div><div class="phone">{phone}</div>'


def near(strip, first, last):
    codes = [s["code"] for s in strip]
    return strip[codes.index(first) : codes.index(last) + 1]


KEY = '<ul class="key"><li><i></i>went in</li><li><i class="o"></i>came out</li><li><i class="n"></i>half of a normal day</li></ul>'
