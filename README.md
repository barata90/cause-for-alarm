# Cause for Alarm

**5,627 people walked into this station. Nobody came out.** Every morning some number on a dashboard drops. One is a real problem, one is a holiday, one is a broken file. This project tells them apart, on 25 million rows of real open data from the rail network of Kuala Lumpur.

**[Play the six mornings](https://cause-for-alarm.vercel.app)** | [Live dashboard](https://cause-for-alarm.vercel.app/report) | [Five requests, five answers](https://cause-for-alarm.vercel.app/requests) | [Excel workbook](site/public/files/morning-desk.xlsx) | [Weekly report](site/public/files/weekly-report.pdf)

![The first page: one metro line as bars, and one station in red where people went in and nobody came out](site/public/img/card.png)

## What came out

| Question | Answer |
| --- | --- |
| How often does the usual alarm ring? | "More than 10% away from last week" rang on 333 of 1,380 days. 59% of those were a holiday or the week after one. My rule rang on 43 |
| Does it at least find the bad days? | On 3 April 2023 five stations had no passengers at all. The total was 0.5% lower than last week, so it stayed silent |
| What did the checks find? | 32 stations of one line have counted 60.2 million people going in since 2023, and none coming out. About one trip in twelve is missing in the open file of 2026 |
| What is the easiest mistake? | Adding up the column. It gives exactly three times the truth, because the file contains its own totals |
| How many trips will December have? | 21.05 million. On 41 past months the method was usually 0.5% off, and 1.7% at worst |

## The dashboard runs on my own Power BI

[NusaBI](https://github.com/barata90/NusaBI) is a business intelligence tool that I built myself: tables, relationships, measures in a language close to DAX, 24 chart types and [an editor](https://cause-for-alarm.vercel.app/report/?edit), all in the browser. For this project I added two charts, the line map and the calendar ([source](nusabi/line-map-and-calendar.patch)).

The [same report as a Power BI project](powerbi) is written from the same source: seven tables, 21 measures, five pages, the same formulas letter by letter.

![The editor of NusaBI with the calendar chart: every day since 2023 as a square, coloured by its distance from normal](site/public/img/nusabi-editor.webp)

## What is here

| Folder | Content |
| --- | --- |
| [`sql/`](sql) | From raw files to alarms in four steps, [eleven data checks](sql/checks) and [the requests](sql/requests) |
| [`morning/`](morning) | Python: fetching, the warehouse (DuckDB), the checks, the month-end forecast and its test, and [one command](morning/run.py) for the whole day |
| [`nusabi/`](nusabi), [`powerbi/`](powerbi) | The dashboard, once for my tool and once for Power BI |
| [`reports/`](reports) | The Excel workbook with 1,200 live formulas, the weekly page, the request log |
| [`pages/`](pages), [`site/`](site) | The website. No framework, and one small script for the game |
| [`docs/`](docs) | [Runbook](docs/runbook.md), [data dictionary](docs/data-dictionary.md), [request form](docs/request-form.md), [what got better and what is next](docs/improvements.md) |
| [`data/`](data) | The answers, the holiday calendar with a source for every line, the log of reasons |
| [`tests/`](tests) | The rules on days with a known answer, every published number worked out again, Excel and Power BI against the script, the site on a desk and on a phone |

## Every day

At 17:11 in Kuala Lumpur, an hour after the publisher updates the file, a [job](.github/workflows/morning.yml) fetches it, runs the checks and the tests, and writes the page of the day, the dashboard, the workbook and the weekly report. If a check that protects the numbers fails, nothing is published and the last good day stays online.

## Run it

You need Python 3.12, Chrome for the weekly report and LibreOffice for the workbook.

```bash
pip install -e ".[dev]"
python -m morning.run            # about 50 MB the first time, then a minute
pytest

cd site && npm install && npm run build      # copies the database engine for the dashboard
MORNING_UNTIL=2025-10-25 python -m morning.run --offline     # rehearse an old day
```

## What has run where

| Part | Where |
| --- | --- |
| Data, checks, forecast, Excel, weekly report, site, NusaBI | For real, on real data |
| Power BI | The files pass Microsoft's schemas, and Microsoft's own library reads the model without errors. I have not opened them in Power BI Desktop |
| The five requests | The teams and their questions are invented. The answers are worked out from the data, as of 24 December 2026 |

## Limits

* My reading of the first station is a conclusion and not a report: a fire had closed it that Sunday, and after it reopened the exits were missing for four days. The other causes are linked to a source on the site.
* The limits of the rule follow my judgement. Nobody has yet told me which messages were useful.
* A holiday in only one state is not in the calendar, so its stations are marked.
* The operator and the publisher have not reviewed this work.

Data from [data.gov.my](https://data.gov.my), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), changed and summed up by me. Code under the [MIT licence](LICENSE). Built with an AI coding assistant. Power BI is a trademark of Microsoft, which has nothing to do with this project.
