# Runbook

What happens every morning, who looks at what, and what to do when it breaks.

## The day

| When, in Kuala Lumpur | What | Who |
| --- | --- | --- |
| About 16:00 | data.gov.my publishes the trips of the day before | The publisher |
| 17:11 | A job on GitHub runs `python -m morning.run`: fetch, load, check, write | The machine |
| After it | If the checks pass, the job commits the new files and the site is published | The machine |
| 08:30 | Read `/today`. Is there a holiday, an event, a closure behind it? | Analyst |
| By 09:00 | Send the drafts that are still worth sending, one per cause | Analyst |
| When the answer comes | Write the reason into `data/notes.csv`, with a source | Analyst |

With data that arrives overnight, only the second line changes: the job then runs at five in the morning.

## When the job is red

Nothing is lost. The old page stays online until a run is green again.

| Message | Likely cause | What to do |
| --- | --- | --- |
| Could not fetch … | The portal is slow or down | Run the job again after an hour |
| STOP The newest day is recent | The publisher is late | Wait. After three days, ask the publisher |
| STOP My sums match the totals | The layout of the file changed | Compare the columns with the [data dictionary](data-dictionary.md), then change `sql/10_load.sql` or `sql/20_clean.sql` |
| STOP Nothing was loaded twice | The same day appears in two files | Look at the first and the last day of each file |
| The workbook has errors in … | A sheet has no rows for this date | Rehearse the day: `MORNING_UNTIL=2026-11-30 python -m morning.run --offline` |

## When a check has something to say

Checks with the level `warn` never stop the job. They need a decision by a person.

* **What goes in comes out.** New station on the list: ask the data team about the gates. 32 stations of the Putrajaya line are known.
* **The holiday calendar has no holes.** Look for an official statement about the day, then add a line to `data/calendar.csv` with the source.
* **No service sits at zero for weeks.** Ask the owner of the service. Closed: take it out of the averages and write down since when. Open: the count is broken.

## Once a year

In December, add the holidays of the next year to `data/calendar.csv`. A holiday in lieu is often announced only a few weeks ahead. The days between a holiday and a weekend are my own judgement and marked as such.

## Rehearse an old day

```bash
MORNING_UNTIL=2025-10-25 python -m morning.run --offline
```

The run behaves as if that day were the newest one. I use it before I change a rule. Run it once more without the variable afterwards, or throw the changes away with `git restore .`
