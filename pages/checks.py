"""Data checks: what is tested before anybody sees a number, what the tests found, and what I changed afterwards."""

import datetime as dt
from html import escape as esc

from .shell import INK, RED, SOFT, code, fit, load, page

NOTE = """Hello,

Thank you for keeping the station-to-station file open and up to date. My project depends on it.

I think that the exits of 32 stations on the Putrajaya line are missing in it. From {first} to {last} the file has {people_in:,} trips that start at these stations, and none that end there. The other two stations of the line, Kampung Selamat and Sungai Buloh, look complete, and so do the other lines, apart from a few days at Taman Mutiara, Taipan and Wawasan.

For anyone who adds up the file, at least {year_in:,} trips are missing in {year}, about one in {one_in}. Trips to Cyberjaya and Putrajaya, for example, look like zero.

You can see it with one query:

select destination, sum(ridership) from od group by destination

Is this known, and is it planned to fill the gap? If it has to stay, a line on the page of the dataset would already help. I am glad to send the list of stations and the full check.

Kind regards,
Amrin Barata"""

LEARNED = [
    (
        "The plain total is three times too high.",
        "The file has rows for every pair of stations, and rows called “All Stations” that repeat the sum. Adding up everything counts each trip three times.",
        "The totals in the file are now the exam and not part of the sum. Check 5 compares them with mine, station by station and day by day.",
    ),
    (
        "The riders had not moved to the next station.",
        "That was the first story for Taman Mutiara: people avoided it after the fire. Entries and exits, looked at apart, said something else. The entries were normal.",
        "Every station is now measured in both directions, and check 8 compares them. It then found 32 more.",
    ),
    (
        "Two holidays were missing in the calendar.",
        "The downloaded list did not know 8 July 2024 and 3 February 2026, two days off in lieu. Both looked like a collapse.",
        "Check 9 looks for working days that behave like a Sunday. Each entry in the calendar now names its source.",
    ),
    (
        "Excel said 22 stations, the script said 17.",
        "The workbook had a simpler rule than the script, so the same morning gave two answers.",
        "The limits are now written once, by the script, and the workbook reads them. A test compares the two every time.",
    ),
    (
        "A service ended, and its number did not.",
        "The buses of Kuantan stopped on 14 December 2025. The file still has a zero for every day, and the zeros pull down every average.",
        "Check 10 lists each service that has been at zero for weeks. Its owner decides: closed, or broken.",
    ),
]


def three_times(f, w, size):
    """The sum of the whole column against the trips that took place, drawn to scale."""
    out, top = [], f["naive_2026"]
    for y, v, color, words in ((size, f["naive_2026"], RED, "Add up the whole column"), (size + 74, f["true_2026"], SOFT, "Trips that took place")):
        long = w * v / top
        inside = v == top
        out.append(f'<text x="0" y="{y}" font-size="{size}" style="fill:{INK};font-weight:700">{words}</text><rect x="0" y="{y + 9}" width="{long:.0f}" height="34" rx="3" fill="{color}"/>')
        out.append(
            f'<text x="{long - 12 if inside else long + 10:.0f}" y="{y + 32}" font-size="{size + 1}" text-anchor="{"end" if inside else "start"}" style="fill:{"#fff" if inside else INK};font-weight:800">{v:,}</text>'
        )
    return f'<svg viewBox="0 0 {w} {size + 122}" role="img" aria-label="Three times the truth">{"".join(out)}</svg>'


def main():
    c, s = load("checks"), load("story")
    f = s["facts"]
    day = dt.date.fromisoformat(f["newest"])
    ok = sum(1 for x in c if not x["found"])
    result = lambda x: '<span class="pass">Pass</span>' if not x["found"] else f'<span class="warn">{x["found"]} to look at</span>'  # noqa: E731
    rows = "".join(
        f'<tr><td class="n" style="text-align:left">{i}</td><td><b>{esc(x["name"])}</b><br>{esc(x["why"])}</td><td class="opt">{esc(x["owner"])}</td><td class="opt">{"Nothing is published" if x["level"] == "stop" else "A person decides"}</td><td>{result(x)}</td></tr>'
        for i, x in enumerate(c, 1)
    )
    missing = f["blind_in_2026"] / (f["true_2026"] + f["blind_in_2026"])
    note = NOTE.format(first="January 2023", last=f"{day:%-d %B %Y}", people_in=f["blind_in"], year_in=f["blind_in_2026"], year=day.year, one_in=round(1 / missing))
    mail = "".join(f"<p>{f'<code>{esc(p)}</code>' if p.startswith('select') else esc(p).replace(chr(10), '<br>')}</p>" for p in note.split("\n\n"))
    trap = fit(three_times(f, 760, 16), three_times(f, 372, 14))
    learned = "".join(f"<li><b>{esc(a)}</b><span>{esc(b)}</span><span>{esc(d)}</span></li>" for a, b, d in LEARNED)
    ratio = f["boardings_nov"] / f["trips_nov"]
    body = f"""
<section class="game"><div class="wrap">
<h1 style="max-width:19ch">Eleven questions before anyone sees a number</h1>
<p class="lead">They run on every new day, over {f["rows"] / 1e6:.0f} million rows. {ok} pass today. The other {len(c) - ok} have something to say.</p>
<div class="scroll" style="margin-top:28px"><table><thead><tr><th></th><th>Question, and why I ask it</th><th class="opt">Owner</th><th class="opt">If it fails</th><th>Today</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="source">Each check is one SQL file that returns the rows that are wrong. No rows means pass. {code("sql/checks", "Read all eleven")}</p>
</div></section>

<section class="pale"><div class="wrap two">
<div><h2>The easiest mistake in this file</h2><p class="lead">Add up the column, and {day.year} has three times as many trips as it had.</p></div>
<div><div class="chart" style="margin-top:6px">{trap}</div><p style="margin-top:18px">The file contains its own totals, in rows that look like any other row. The wrong sum is exactly three times the right one, so every trend, every share and every chart still looks fine. Only a comparison with a second source shows it.</p></div>
</div></section>

<section><div class="wrap two">
<div><h2>Two dashboards, two numbers, both right</h2></div>
<div><p class="lead" style="margin-top:0">For November 2026 one page says {f["trips_nov"] / 1e6:.1f} million and another says {f["boardings_nov"] / 1e6:.1f} million.</p><p style="margin-top:14px">The first follows each person from the first gate to the last. The second is counted line by line, so someone who changes trains appears once on each line. The publisher calls both of them trips. I call the second one boardings, because that is how it behaves: it is {ratio:.1f} times as high, and part of that is the exits that are missing. Each number on the dashboard carries one of the two words, and the {code("docs/data-dictionary.md", "data dictionary")} says which source it comes from.</p><p style="margin-top:14px">Where two files should agree, they are compared: five services appear in a daily file and in the audited file that comes out once a month. They match on every day. The sheet called Reconcile in the <a href="/files/morning-desk.xlsx">workbook</a> shows how.</p></div>
</div></section>

<section class="pale" id="note"><div class="wrap two">
<div><h2>A note to the owner of the data</h2><p class="lead">A finding is only finished when the person who can fix it has read it.</p><p style="margin-top:14px">This is the draft. It has not been sent yet.</p></div>
<div><div class="mail" id="letter">{mail}<button class="button copy" type="button">Copy the message</button></div></div>
</div></section>

<section><div class="wrap">
<h2>Five surprises, and what each one changed</h2>
<p class="lead">All of them came up while I built this. A surprise that changes nothing comes back.</p>
<ol class="asks wide-first">{learned}</ol>
<p class="source">The longer list, with ideas that are not built yet, is in {code("docs/improvements.md", "improvements")}.</p>
</div></section>
"""
    page(
        "checks",
        "Data checks: eleven questions before anyone sees a number",
        "How the numbers are checked before they are published, what the checks found in the open data, and what each surprise changed.",
        body,
        "/checks",
        '\n<script src="/copy.js" defer></script>',
    )


if __name__ == "__main__":
    main()
