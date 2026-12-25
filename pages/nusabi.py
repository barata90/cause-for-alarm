"""NusaBI: the dashboard tool behind this project, next to the one that everybody knows."""

from .shell import REPO, code, page

APP = "https://github.com/barata90/NusaBI"

TABLE = [
    ("Where you build", "A Windows program, partly also the browser", "Any browser. Nothing to install"),
    ("Where the data goes", "To the Power BI service, when you publish", "Nowhere. It is worked out on your own device"),
    ("Tables and relationships", "Yes", "Yes"),
    ("Measures", "DAX", "The same formulas, from a part of DAX: more than 50 functions"),
    ("Clicking one chart filters the others", "Yes", "Yes"),
    ("Chart types", "Dozens, and a store with more", "24, two of them made for this project"),
    ("To share it", "A paid licence for most teams", "A folder on any web server"),
    ("Rights per row, planned refresh, support", "Yes", "No. For that, use Power BI"),
]


def main():
    rows = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in TABLE)
    body = f"""
<section class="game"><div class="wrap">
<h1 style="max-width:14ch">I built my own Power BI</h1>
<p class="lead">It is called NusaBI. Tables, relationships, measures, filters, 24 kinds of charts and the editor around them: I designed and built it myself. Two of the charts on this dashboard I made for this project.</p>
<div class="row"><a class="button main" href="/report">Open the live dashboard</a><a class="button" href="/report/?edit">Open it in the editor</a></div>
<figure style="margin-top:38px"><a href="/report/?edit"><img class="shot" src="/img/nusabi-editor.webp" width="1600" height="1000" alt="The editor of NusaBI: a calendar of four years on the canvas, the chart types and the fields on the right"></a><figcaption>The editor. Tables and measures on the right, chart types next to them, pages at the bottom. You can also drop your own CSV or Excel file on it. The file stays on your computer.</figcaption></figure>
<figure style="margin-top:34px"><a href="/report"><img class="shot" src="/img/nusabi-today.webp" width="1600" height="1000" loading="lazy" alt="First page of the dashboard: four key figures, five weeks against a normal day, and the start of the line map"></a><figcaption>The same report for people who only read. Five pages, 21 measures, and every chart reacts to a click.</figcaption></figure>
</div></section>

<section class="pale"><div class="wrap">
<h2>Two charts I was missing, so I made them</h2>
<div class="two" style="margin-top:34px;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr))">
<figure><img class="shot" src="/img/nusabi-lines.webp" width="1400" height="900" loading="lazy" alt="The line map: stations in travel order with bars up for people in and bars down for people out"><figcaption><b style="font-size:20px;color:#16223c">Line map</b><br>A metro line drawn as a line. Up is in, down is out, the black mark is normal, red needs a look. It works for anything with an order: stops, steps of an order, stages of a sale.</figcaption></figure>
<figure><img class="shot" src="/img/nusabi-calendar.webp" width="1400" height="900" loading="lazy" alt="The calendar: every day since 2023 as a square, coloured by its distance from normal"><figcaption><b style="font-size:20px;color:#16223c">Calendar</b><br>Every day since 2023 as one square, coloured by its distance from normal. The dots are holidays. Four years fit on one screen, and the holidays explain themselves.</figcaption></figure>
</div>
<p class="source" style="margin-top:26px">The source of both is in {code("nusabi/line-map-and-calendar.patch", "one patch")}, with tests.</p>
</div></section>

<section><div class="wrap">
<h2>The same report, also for the real Power BI</h2>
<div class="two" style="margin-top:22px"><div><p>The {code("powerbi", "Power BI project")} is written from the same source as the NusaBI report: seven tables, 21 measures, five pages. The formulas are the same, letter by letter. A test fails when the two drift apart.</p><p style="margin-top:12px">It passes the checks that Microsoft publishes for the format. I have not opened it in Power BI Desktop yet, because that needs Windows.</p></div>
<div><pre>Away from normal =
    DIVIDE([Trips] - [Normal], [Normal])

Trips on a working day =
    CALCULATE(
        AVERAGE(Network[Trip count]),
        Network[Kind of day] = "Ordinary day",
        Network[Weekday number] &lt;= 5
    )</pre><p class="source">These two run in both tools without a change.</p></div></div>
<div class="scroll" style="margin-top:44px"><table><thead><tr><th></th><th>Power BI</th><th>NusaBI</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="source">When would I use which? Power BI for a company that already lives in Microsoft 365. NusaBI when a report has to open anywhere, without an account, or when the right chart does not exist yet. NusaBI is an independent project. Power BI is a trademark of Microsoft, which has nothing to do with it.</p>
</div></section>

<section class="pale"><div class="wrap two"><h2>Look inside</h2><div><p>The tool is open source, with 895 automated tests. It turns each measure into SQL and runs it on DuckDB inside your browser, so this dashboard has no server behind it.</p><div class="row"><a class="button main" href="{APP}">Source of NusaBI</a><a class="button" href="{REPO}/tree/main/nusabi">Source of this dashboard</a></div></div></div></section>
"""
    page("nusabi", "NusaBI: my own Power BI", "A business intelligence tool built from scratch, the live dashboard that runs on it, and the same report as a real Power BI project.", body, "/nusabi")


if __name__ == "__main__":
    main()
