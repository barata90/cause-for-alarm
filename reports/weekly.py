"""The weekly report for people who will never open a dashboard: one page, five minutes.

    python -m reports.weekly

The words follow the numbers. If the week was normal, the page says so and stays short.
"""

import datetime as dt
import json
import subprocess
import tempfile
from html import escape as esc
from pathlib import Path

from morning.sources import DATA, SITE
from morning.warehouse import connect

OUT = SITE / "files" / "weekly-report.pdf"
FONT = (SITE / "fonts" / "overpass.woff2").as_uri()
CHROME = next((c for c in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser") if Path(c).exists()), "google-chrome")

CSS = f"""
@font-face {{ font-family: Overpass; src: url({FONT}); font-weight: 100 900; }}
@page {{ size: A4; margin: 0; }}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; }}
body {{ margin: 0; font: 400 11pt/1.45 Overpass; color: #16223c; width: 210mm; height: 297mm; padding: 0 17mm; position: relative; }}
header {{ background: #ffc629; margin: 0 -17mm; padding: 11mm 17mm 7mm; }}
header p {{ margin: 0 0 1.5mm; font-weight: 600; }}
h1 {{ font-size: 27pt; line-height: 1.06; font-weight: 850; letter-spacing: -.03em; margin: 0; max-width: 165mm; text-wrap: balance; }}
h2 {{ font-size: 14pt; font-weight: 800; letter-spacing: -.01em; margin: 6.5mm 0 1.5mm; }}
p {{ margin: 0 0 2mm; max-width: 165mm; }}
.lead {{ font-size: 13pt; line-height: 1.42; margin-top: 6mm; }}
table {{ width: 100%; border-collapse: collapse; font-size: 10.5pt; }}
th {{ text-align: left; font-weight: 600; color: #46536d; border-bottom: 1.3pt solid #16223c; padding: 0 2mm 1mm 0; }}
td {{ border-bottom: .6pt solid #dfe5ec; padding: 1.35mm 2mm 1.35mm 0; }}
.n {{ text-align: right; }}
ol {{ margin: 0; padding-left: 5.5mm; }} li {{ margin-bottom: 1.6mm; padding-left: 1mm; }}
footer {{ position: absolute; left: 17mm; right: 17mm; bottom: 8mm; font-size: 9pt; color: #66718a; }}
svg {{ display: block; width: 100%; }}
"""


def chart(days):
    top = max(max(d["trips"], d["normal"]) for d in days) * 1.12
    w, h, step = 176, 46, 176 / 7
    y = lambda v: h - v / top * h  # noqa: E731
    out = []
    for i, d in enumerate(days):
        x = i * step + 4
        color = "#d3202f" if d["rings"] else "#23709c"
        out.append(f'<rect x="{x:.1f}" y="{y(d["trips"]):.1f}" width="{step - 8:.1f}" height="{h - y(d["trips"]):.1f}" rx="1" fill="{color}"/>')
        out.append(f'<path d="M{x - 2:.1f} {y(d["normal"]):.1f}h{step - 4:.1f}" stroke="#16223c" stroke-width=".9"/>')
        out.append(
            f'<text x="{x + step / 2 - 4:.1f}" y="{min(y(d["trips"]), y(d["normal"])) - 1.8:.1f}" text-anchor="middle" font-size="3.7" font-weight="700" fill="#16223c">{d["trips"] / 1000:.0f}k</text>'
        )
        out.append(f'<text x="{x + step / 2 - 4:.1f}" y="{h + 5:.1f}" text-anchor="middle" font-size="3.7" fill="#46536d">{dt.date.fromisoformat(d["day"]):%a %-d}</text>')
    return f'<svg viewBox="0 -4 {w} {h + 11}" role="img" aria-label="Trips per day against a normal day">{"".join(out)}</svg>'


def page() -> str:
    con = connect()
    q = lambda s: json.loads(con.sql(s).df().to_json(orient="records", date_format="iso"))  # noqa: E731
    newest = con.sql("select max(day) from network_days").fetchall()[0][0]
    end = newest - dt.timedelta(days=(newest.weekday() + 1) % 7)
    start = end - dt.timedelta(days=6)
    days = q(
        f"select n.day::varchar as day, n.people::int as trips, n.expected::int as normal, n.rings, n.kind, k.name from network_days n join day_kinds k using (day) where n.day between '{start}' and '{end}' order by 1"
    )
    total, normal = sum(d["trips"] for d in days), sum(d["normal"] for d in days)
    before = con.sql(f"select sum(people) from network_days where day between date '{start}' - 7 and date '{end}' - 7").fetchall()[0][0]
    year = con.sql(f"select sum(people) from network_days where day between date '{start}' - 364 and date '{end}' - 364").fetchall()[0][0]
    change = total / normal - 1
    tops = q(f"""
        select station, sum(people)::int as people, sum(normal_today)::int as usual, sum(gap)::int as gap, count(distinct day)::int as days, max(change) as most
        from alarms where day between '{start}' and '{end}' and not known and signal in ('crowd', 'quiet') group by station order by abs(sum(gap)) desc limit 6""")
    broken = q(f"select station, signal, count(*)::int as days from alarms where day between '{start}' and '{end}' and not known and signal in ('zero', 'one way') group by all")
    finance = json.loads((DATA / "closing.json").read_text())
    special = [d for d in days if d["kind"] != "ordinary"]
    ringing = [d for d in days if d["rings"]]

    size = "A normal week" if abs(change) < 0.03 else f"{abs(change):.0%} {'busier' if change > 0 else 'quieter'} than a normal week"
    up = [t["station"] for t in tops if t["gap"] > 0][:2]
    headline = size + (f", with crowds at {' and '.join(up)}" if up else "")
    lead = f"{total:,} trips, {abs(change):.1%} {'above' if change >= 0 else 'below'} a normal week. That is {abs(total / before - 1):.1%} {'more' if total >= before else 'less'} than the week before"
    lead += f" and {abs(total / year - 1):.1%} {'more' if total >= year else 'less'} than the same week last year." if year else "."
    lead += " No day needs an explanation on its own." if not ringing else " Out of the ordinary: " + ", ".join(f"{dt.date.fromisoformat(d['day']):%A}" for d in ringing) + "."
    if special:
        lead += " Holidays and quiet days in this week: " + ", ".join(f"{dt.date.fromisoformat(d['day']):%A} ({d['name']})" for d in special) + "."
    rows = "".join(
        f'<tr><td>{esc(t["station"])}</td><td class="n">{t["days"]}</td><td class="n">{t["people"]:,}</td><td class="n">{t["usual"]:,}</td><td class="n"><b>{t["gap"]:+,}</b></td></tr>' for t in tops
    )
    todo = []
    if up:
        todo.append(
            f"<b>Operations:</b> keep extra staff at {esc(' and '.join(up))} until the first week of January."
            if end.month == 12
            else f"<b>Operations:</b> ask what brought people to {esc(' and '.join(up))}, and whether it comes back."
        )
    month = f"{dt.date.fromisoformat(finance['on']):%B}"
    if finance["rest"]:
        todo.append(
            f"<b>Finance:</b> {month} should close at {finance['closing'] / 1e6:.2f} million trips. In {finance['months_tested']} past months this method was usually {finance['median_miss']:.1%} off, and {finance['worst_miss']:.1%} at worst."
        )
    else:
        todo.append(f"<b>Finance:</b> {month} closed at {finance['closing'] / 1e6:.2f} million trips, {finance['closing'] / finance['last_year'] - 1:+.1%} on last year.")
    todo.append(
        "<b>Data:</b> "
        + (f"new gaps at {', '.join(esc(b['station']) for b in broken)}. " if broken else "no new gaps this week. ")
        + "The exits of 32 Putrajaya line stations are still missing in the source file."
    )
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Weekly report, {start:%-d %B} to {end:%-d %B %Y}</title><style>{CSS}</style><body>
<header><p>Weekly report, {start:%-d %B} to {end:%-d %B %Y}</p><h1>{esc(headline)}</h1></header>
<p class="lead">{esc(lead)}</p>
<h2>Trips a day</h2><p>The black mark is a normal day of the same kind.</p>{chart(days)}
<h2>Stations that did something the others did not</h2>
<table><tr><th>Station</th><th class="n">Days</th><th class="n">People in and out</th><th class="n">Usual</th><th class="n">Difference</th></tr>{rows}</table>
<h2>Who should do what</h2><ol>{"".join(f"<li>{t}</li>" for t in todo)}</ol>
<footer>Rail network of Kuala Lumpur, seven lines. Data: data.gov.my, CC BY 4.0. Written by a script that Amrin Barata built; the rules are in sql/40_alarms.sql.</footer></body></html>"""


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "week.html"
        src.write_text(page())
        subprocess.run(
            [CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=4000", f"--print-to-pdf={OUT}", src.as_uri()],
            check=True,
            capture_output=True,
            timeout=120,
        )
    print(OUT.name, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
