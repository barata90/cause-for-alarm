"""What a job ad for a data analyst usually asks for, and where the proof is."""

from .shell import code, load, page

A = lambda href, text: f'<a href="{href}">{text}</a>'  # noqa: E731


def groups(f):
    return [
        ("Tools", [
            ("SQL", f"{f['rows'] / 1e6:.0f} million rows from raw files to answers, with window functions, medians, gaps and reconciliation, in about ten seconds.", code("sql", "The SQL folder")),
            ("Python", "The pipeline, the month-end forecast and its test on 41 past months, the report writers, and this site.", code("morning", "The pipeline") + ", " + code("tests", "tests")),
            ("Excel", "About 1,200 live formulas and no macros: a weekly report that fills itself in, a page per morning, a month-end estimate, a reconciliation, drop-down lists and warnings in colour.", A("/files/morning-desk.xlsx", "Download the workbook")),
            ("Power BI", "A project with seven tables, relationships, 21 DAX measures and five pages.", code("powerbi", "The Power BI project")),
            ("My own BI tool", "NusaBI, a version of Power BI that I built myself. It runs this dashboard in your browser.", A("/report", "Live dashboard") + ", " + A("/nusabi", "how it compares")),
            ("Tableau", "Not in this project. A workbook with the same key figures in Power BI, Tableau and Looker is in an earlier one.", A("https://github.com/barata90/sunday-to-thursday/tree/main/bi", "Sunday to Thursday")),
        ]),
        ("Work with numbers", [
            ("Watch the key metrics", "Every morning each station is compared with a normal day of its kind.", A("/today", "This morning")),
            ("Spot trends, patterns and anomalies", f"One rule that rang {f['my_rings']} times where the usual one rang {f['usual']}, and still found five empty stations behind a normal total.", A("/#alarms", "The two rules")),
            ("Reports and analysis", "A weekly page for people who never open a dashboard. The sentences are written from the numbers.", A("/files/weekly-report.pdf", "Weekly report")),
            ("Build and maintain dashboards", "Five pages that are written again after every refresh, from one definition of each number.", A("/report", "Dashboard") + ", " + code("nusabi/report.py", "source")),
            ("Validate data across dashboards and pipelines", f"Eleven checks before anything is published. One of them found {f['blind_stations']} stations without exits.", A("/checks", "Data checks")),
        ]),
        ("Work with people", [
            ("Answer requests from other teams", "Five questions, each with what I asked back, what we agreed, and how sure I am.", A("/requests", "Requests")),
            ("Explain things clearly", "The first page has one question, one picture and no jargon. If you understood it, this line is proven.", A("/", "Six mornings")),
            ("Set priorities", "A request log with a score that everybody can see, in Excel and on the page.", A("/requests", "The log")),
            ("Take the first step", "Nobody asked about the missing exits. The check, the size of the gap and the letter to the owner are ready.", A("/checks#note", "The letter")),
        ]),
        ("Keep it running", [
            ("Document the process", "A runbook, a data dictionary, a request form and a log of reasons.", code("docs", "The documents")),
            ("Improve how things work", "Five surprises and the check, rule or test that each one left behind.", A("/checks", "What changed") + ", " + code("docs/improvements.md", "what is next")),
            ("Pay attention to detail", "Each number in the text is worked out from the data. Tests compare the site, the workbook, the dashboard and the SQL.", code("tests", "The tests")),
            ("Try new tools", "DuckDB in the browser, Power BI as code, and two chart types that I wrote because the ready-made ones did not fit.", A("/nusabi", "Two new charts")),
            ("One-off projects", "Did a new train line bring new riders? Where do weekend posters pay?", A("/requests#strategy", "New line") + ", " + A("/requests#marketing", "posters")),
        ]),
    ]  # fmt: skip


def main():
    s = load("story")
    f = s["facts"] | {"usual": sum(1 for d in s["days"] if d["compared"] and d["rings"])}
    parts = ""
    for i, (name, rows) in enumerate(groups(f)):
        body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
        parts += f'<h2 style="margin-top:{44 if not i else 64}px;font-size:32px">{name}</h2><table class="skills" style="margin-top:10px"><thead><tr><th>Skill</th><th>What I did</th><th>See for yourself</th></tr></thead><tbody>{body}</tbody></table>'
    body = f"""
<section class="game"><div class="wrap">
<h1 style="max-width:18ch">What a data analyst has to do, and where I did it</h1>
<p class="lead">The left side is what job ads for data analysts ask for. The right side is a link, because a claim without one is only a claim.</p>
{parts}
</div></section>
<section class="pale"><div class="wrap two"><h2>What this does not show</h2><div><p>The teams on this site are invented, so it shows how I would work with colleagues and not that I did. The Power BI files pass Microsoft’s checks, but I have not opened them in Power BI Desktop. The train data has no names, no money and no customers. And I built it with an AI coding assistant: the questions, the decisions and the responsibility for each number are mine.</p></div></div></section>
"""
    page(
        "skills",
        "Skills: what a data analyst has to do, and the proof",
        "SQL, Python, Excel, Power BI, dashboards, data validation, requests, documentation: each skill with a link to the work that shows it.",
        body,
        "/skills",
    )


if __name__ == "__main__":
    main()
