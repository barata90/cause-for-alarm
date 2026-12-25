"""This morning: the newest day in the file, what is worth a call, and the messages that go out."""

import csv
import datetime as dt
from html import escape as esc

from morning.sources import DATA

from .shell import KEY, bars, code, fit, line_map, load, near, page

HOW = {"crowd": "busier", "quiet": "quieter"}
WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]


def number(n, big=False):
    w = WORDS[n] if n < len(WORDS) else str(n)
    return w.capitalize() if big else w


def notes():
    with (DATA / "notes.csv").open() as f:
        return {r["day"]: r for r in csv.DictReader(f)}


def title(t, day, count):
    n = t["network"]
    change = n["people"] / n["expected"] - 1
    kind = f"{day:%A}" if n["kind"] == "ordinary" else n["name"]
    if n["rings"]:
        return f"The whole network is {abs(change):.0%} {'above' if change > 0 else 'below'} a normal {kind}."
    if not count:
        return f"A normal {kind}. Nobody gets a call."
    return f"A normal {kind}, except at {number(count)} station{'s' if count > 1 else ''}."


def messages(t, day):
    """One message per kind of surprise. The words follow the numbers; a person reads them before they go."""
    n, out = t["network"], []
    change = n["people"] / n["expected"] - 1
    whole = f"The network as a whole was {'normal' if not n['rings'] else 'not normal'}: {n['people']:,.0f} trips, {abs(change):.1%} {'above' if change >= 0 else 'below'} what is usual for this kind of day."
    for signal, how in HOW.items():
        rows = [a for a in t["alarms"] if a["signal"] == signal]
        if not rows:
            continue
        first = "; ".join(f"{a['station']} ({a['line_name']} line), {abs(a['gap']):,} {'more' if a['gap'] > 0 else 'fewer'} people than usual, {a['change']:+.0%}" for a in rows[:3])
        many = f"{number(len(rows), True)} station{'s were' if len(rows) > 1 else ' was'} much {how} than usual"
        out.append(("Operations", f"{many} on {day:%A}", [
            "Good morning,",
            f"{many} on {day:%A %-d %B}. {'The biggest: ' if len(rows) > 3 else ''}{first}. {whole}",
            "If something was planned there, one line back is enough and I will write the reason into the log. If not, could you tell me by noon what your teams saw?",
        ]))  # fmt: skip
    zero = [a for a in t["alarms"] if a["signal"] == "zero"]
    if zero:
        out.append(
            (
                "Operations",
                f"No riders at {', '.join(a['station'] for a in zero[:4])}",
                [
                    "Good morning,",
                    f"The file shows next to nobody at {', '.join(a['station'] for a in zero)} on {day:%A %-d %B}. On a usual day {sum(a['normal_today'] for a in zero):,} people pass through.",
                    "Were these stations closed? If they were open, the count is broken and I will take it to the data team.",
                ],
            )
        )
    one = [a for a in t["alarms"] if a["signal"] == "one way"]
    if one:
        out.append(
            (
                "Data team",
                f"One direction is missing at {', '.join(a['station'] for a in one[:4])}",
                [
                    "Good morning,",
                    f"On {day:%A %-d %B} people were counted in only one direction at {', '.join(a['station'] for a in one)}. The stations next to them look normal, so I think that the feed is broken and not the service.",
                    "Could you check whether the gates reported? Until then the dashboard carries a note for these stations.",
                ],
            )
        )
    return out


def main():
    t = load("today")
    day = dt.date.fromisoformat(t["day"])
    n, alarms = t["network"], t["alarms"]
    change = n["people"] / n["expected"] - 1
    note = notes().get(t["day"])
    label = lambda r: f"{dt.date.fromisoformat(r['day']):%-d %b}"  # noqa: E731
    k = lambda v: f"{v / 1000:,.0f}k"  # noqa: E731
    red = tuple(d["day"] for d in t["days"] if d["rings"])
    o = dict(normal="normal", highlight=red, fmt=k, names=label)
    chart = fit(
        f'<div class="chart">{bars(t["days"], "trips", "day", width=1240, height=300, every=7, **o)}</div>',
        f'<div class="chart">{bars(t["days"][-14:], "trips", "day", width=372, height=220, every=4, size=12.5, **o)}</div>',
    )
    rows = "".join(
        f'<tr><td><b>{esc(a["station"])}</b></td><td>{esc(a["line_name"])}</td><td class="n opt">{a["people"]:,}</td><td class="n">{a["normal_today"]:,}</td><td class="n"><b>{a["gap"]:+,}</b></td></tr>'
        for a in alarms
    ).replace("<b>-", "<b>−")
    lines = sorted({a["line_name"] for a in alarms}, key=lambda x: -sum(abs(a["gap"]) for a in alarms if a["line_name"] == x))[:2]
    maps = ""
    for name in lines:
        s = t["strips"][name]
        hits = [i for i, x in enumerate(s) if any(a["code"] == x["code"] for a in alarms)]
        mid = hits[len(hits) // 2]
        lo = max(0, min(mid - 4, len(s) - 9))
        phone = near(s, s[lo]["code"], s[min(len(s) - 1, lo + 8)]["code"])
        maps += f'<h3 style="margin-top:34px">{esc(name)} line</h3>' + fit(
            line_map(s, up=100, down=100, size=14.5), line_map(phone, width=372, up=74, down=74, size=13, edge=max(54, 8 + 5.6 * len(phone[-1]["station"])))
        )
    mails = "".join(
        f'<div class="mail"><p class="to">To {esc(to)}: {esc(subject)}</p>{"".join(f"<p>{esc(p)}</p>" for p in text)}<button class="button copy" type="button">Copy the message</button></div>'
        for to, subject, text in messages(t, day)
    )
    calm = not alarms and not n["rings"]
    reason = (
        ""
        if calm and not note
        else f'<div class="note"><p><b>What I wrote in the log.</b> {esc(note["reason"])}</p></div>'
        if note
        else '<div class="note"><p><b>No reason in the log yet.</b> The numbers say where and how much. Why is a phone call away.</p></div>'
    )
    table = (
        ""
        if not alarms
        else f'<div class="scroll" style="margin-top:34px"><table><thead><tr><th>Station</th><th>Line</th><th class="n opt">People</th><th class="n">Usual</th><th class="n">Difference</th></tr></thead><tbody>{rows}</tbody></table></div>'
    )
    quiet = sum(1 for d in t["days"] if not d["messages"])
    body = f"""
<section class="game"><div class="wrap">
<h1 style="max-width:20ch">{esc(title(t, day, len(alarms)))}</h1>
<p class="where">{day:%-d %B %Y}, the newest day in the file. {n["people"]:,.0f} trips, {abs(change):.1%} {"above" if change >= 0 else "below"} normal.</p>
{reason}
<div class="picture">{chart}</div>
<ul class="key"><li><i></i>trips</li><li><i class="n"></i>a normal day of the same kind</li>{'<li><i style="background:#d3202f"></i>the whole network was far from normal</li>' if red else ""}</ul>
</div></section>
<section><div class="wrap">
<h2>{"Where it happened" if alarms else "Every station is within its usual range"}</h2>
{maps}{KEY if alarms else ""}
{table}
<p class="source">A station is on the list when it is at least 2,000 people and 10% away from its usual value, and further off than five times its usual miss. {t["known_issues"]} more have a broken count that is already known, so they do not ring again every morning. {code("sql/40_alarms.sql", "The rule in SQL")}</p>
</div></section>
<section class="pale"><div class="wrap two">
<div><h2>What goes out</h2><p class="lead">One cause, one message, to one team. In the last {len(t["days"])} days, {quiet} mornings needed no message at all.</p><p style="margin-top:14px">A script writes the draft from the numbers. I read it, add what I know, and send it. Nothing is sent from this page.</p></div>
<div>{mails or '<div class="mail"><p class="to">Nothing to send.</p><p>That is a result too. A quiet morning builds trust in the next message.</p></div>'}</div>
</div></section>
<section><div class="wrap two"><h2>How the page stays fresh</h2><div><p>The publisher updates the open file at about four in the afternoon. At ten past five a job on GitHub fetches it, loads it, and runs the <a href="/checks">eleven checks</a>. If one of the checks that protect the numbers fails, the job stops and the old page stays online. If all is well, it writes this page, the dashboard, the workbook and the weekly report again. With data that arrives overnight, the same job would be done before breakfast.</p><p style="margin-top:12px">Steps, owners and what to do when it breaks are in the {code("docs/runbook.md", "runbook")}.</p><div class="row"><a class="button main" href="/report">Look closer in the dashboard</a></div></div></div></section>
"""
    page(
        "today",
        f"This morning: {day:%-d %B %Y}",
        "The newest day of the rail network of Kuala Lumpur, checked station by station, with the messages that go out.",
        body,
        "/today",
        '\n<script src="/copy.js" defer></script>',
    )


if __name__ == "__main__":
    main()
