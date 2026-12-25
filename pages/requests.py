"""Five requests: what was asked, what we agreed, the answer, and how sure I am."""

import datetime as dt
from html import escape as esc

from morning.sources import ROOT
from reports.request_log import ordered

from .shell import BLUE, INK, bars, code, fit, hbars, load, page


def sql(name):
    text = (ROOT / "sql" / "requests" / name).read_text().strip()
    return f"<details><summary>The SQL behind it</summary><pre>{esc(text)}</pre></details>"


def both(rows, left=210, phone_left=128, **o):
    return fit(f'<div class="chart">{hbars(rows, left=left, **o)}</div>', f'<div class="chart">{hbars(rows, width=372, left=phone_left, row=36, size=13, **o)}</div>')


def misses(tests, width=760, height=230, size=14):
    """How far off the month-end estimate was, month by month: mine in blue, the simple one in grey."""
    peak, mid, step = 0.036, height / 2 - 10, width / len(tests)
    y = lambda v: v / peak * mid  # noqa: E731
    out = [f'<path d="M0 {mid}H{width}" stroke="{INK}" stroke-width="1.5"/>']
    for i, t in enumerate(tests):
        for key, color, dx, w in (("simple_miss", "#d3dae2", 0.08, 0.84), ("miss", BLUE, 0.27, 0.46)):
            h = y(abs(t[key]))
            out.append(
                f'<rect x="{(i + dx) * step:.1f}" y="{mid - h if t[key] > 0 else mid:.1f}" width="{w * step:.1f}" height="{h:.1f}" fill="{color}"><title>{t["month"]}: {t[key]:+.1%}</title></rect>'
            )
        if t["month"].endswith("-01"):
            out.append(f'<text x="{i * step:.1f}" y="{height - 2}" font-size="{size}">{t["month"][:4]}</text>')
    for v in (0.03, -0.03):
        out.append(f'<text x="0" y="{mid - y(v) + 5:.1f}" font-size="{size}">{v:+.0%}</text>')
    return f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Miss of the estimate by month">{"".join(out)}</svg>'


def request(anchor, team, asked, back, agreed, answer, more, picture, sure, file):
    return f"""<section id="{anchor}"><div class="wrap request">
<div><h3>{team}</h3><p class="q">“{asked}”</p><dl><dt>What I asked back</dt><dd>{back}</dd><dt>What we agreed</dt><dd>{agreed}</dd></dl></div>
<div><p class="answer">{answer}</p><p class="more">{more}</p>{picture}<div class="note"><p><b>How sure I am.</b> {sure}</p></div>{file}</div>
</div></section>"""


def became(fin):
    """What the days brought, once they have come."""
    seen = load("outcomes")
    out = ""
    for d in seen["days"]:
        if d["day"].endswith("-12-31"):
            out += f"</p><p><b>What happened.</b> New Year’s Eve brought {d['real']:,} trips, {abs(d['real'] / d['said'] - 1):.1%} {'more' if d['real'] > d['said'] else 'fewer'} than I had said."
    if "month" in seen:
        m = seen["month"]
        out += f" The month closed at {m['real'] / 1e6:.2f} million, and the estimate was {abs(m['said'] / m['real'] - 1):.1%} off."
    return out


def main():
    r = load("requests")
    ops, fin, mar, ser, new = r["1_operations"], r["2_finance"], r["3_marketing"], r["4_customer_service"], r["5_strategy"]
    day = dt.date.fromisoformat
    big = ops[0]
    seen = big["arrived"] - big["from_blind_stations"]
    from_where = r["1_operations_origins"][:6]
    extra = sum(x["share"] for x in from_where)
    five = [m for m in mar if m["weekend_day"] >= 8000][:5]
    avoid = sorted((m for m in mar if m["working_day"] >= 8000), key=lambda m: m["ratio"])[:3]
    pct = lambda v: f"{v:+.0%}"  # noqa: E731
    peak_hours = [h for h in ser if h["hour"] in (6, 7, 8, 17, 18, 19)]
    share = sum(h["working_day"] for h in peak_hours) / sum(h["working_day"] for h in ser)
    sa = sum(x["after"] for x in new if x["line"] == "SA")
    old = [x for x in new if x["line"] != "SA" and x["code"] not in ("KJ27", "KG09")]
    moved = -sum(x["effect"] for x in old)
    rest = {x["day"]: x["trips"] for x in fin["rest"]}
    assert 1.75 < fin["simple_median_miss"] / fin["median_miss"] < 2.25
    eve = rest.get(f"{fin['on'][:4]}-12-31")
    facts = load("story")["facts"]
    month = f"{day(fin['on']):%B}"
    log = "".join(
        f'<tr><td class="n" style="text-align:left"><b>{s}</b></td><td><b>{t}</b></td><td>{esc(a)}</td><td class="n opt">{i}</td><td class="n opt">{d - 1} days</td></tr>'
        for s, t, a, _, d, i, _ in ordered()
    )

    hours = [dict(h, label=f"{h['hour']}") for h in ser if h["hour"] >= 5]
    red = tuple(h["label"] for h in hours if h["hour"] in (6, 7, 8, 17, 18, 19))
    o = dict(normal="weekend_day", highlight=(), names=lambda x: x["label"])
    hour_chart = lambda w, h, s, e: bars(hours, "working_day", "label", width=w, height=h, size=s, every=e, strong=red, **o)  # noqa: E731
    first = [
        request(
            "operations", "Operations", "The concert was a mess. How many people do we plan for next time?",
            "Do you plan for the way there, the way home, or both? Which past night looks most like the next one?",
            "Extra riders at Bukit Jalil against a normal day, in and out, for every big night since 2023.",
            f"Plan for {round(big['arrived'], -4):,} people who arrive, and for {1 - big['really_missing']:.0%} of them on the last trains.",
            f"On {day(big['day']):%-d %B %Y}, {big['arrived']:,} people came by train and {big['left_by_train']:,} left by train. That looks like {big['seems_missing']:.0%} who found another way home, and it was my first answer. But {big['from_blind_stations']:,} of them had started at stations whose exits are never counted, so nobody can see them go back. Without those the gap is {big['really_missing']:.0%}. Six stations bring {extra:.0%} of the extra riders, {from_where[0]['station']} and {from_where[1]['station']} first.",
            both([("Arrived by train", big["arrived"], False), ("of these, we can follow", seen, True), ("Left by train", big["left_by_train"], True)], left=200, phone_left=150),
            "Good for concerts at this stadium. I have seen only two nights this big, and for both the last trains ran later than usual.",
            sql("1_operations.sql"),
        ),
        request(
            "finance", "Finance", f"What will {month} close at?",
            "Trips or boardings? One trip with a change of trains counts as two boardings, so the two differ by half.",
            "Trips on the whole rail network, one number and a range, on the 24th.",
            f"{fin['closing'] / 1e6:.2f} million trips, give or take {fin['worst_miss']:.1%}.",
            f"That is {fin['closing'] / fin['last_year'] - 1:.0%} more than last year. The days so far count as they are. Each day to come counts as a normal day of its kind, so Christmas counts as a Sunday. I tried the method on {fin['months_tested']} past months: it was usually {fin['median_miss']:.1%} off and at worst {fin['worst_miss']:.1%}. Taking the average of the month so far, as most people do, was about twice as far off."
            + (f" One day can prove me wrong soon: I expect {eve:,} trips on New Year’s Eve, more than the record of {facts['record_trips']:,}." if eve and eve > facts["record_trips"] else ""),
            f'<div class="chart"><h3>How far off, month by month</h3>{fit(misses(fin["tests"]), misses(fin["tests"], 372, 190, 12.5))}</div><ul class="key"><li><i style="background:{BLUE}"></i>my method</li><li><i style="background:#d3dae2"></i>average of the month so far</li></ul>',
            f"The {fin['worst_miss']:.1%} is the worst miss in those months. A strike, a flood or free travel would break it." + became(fin),
            f'<p class="more">{code("morning/forecast.py", "The method in Python")}. The Excel workbook has the same estimate with a sheet to change the days by hand.</p>',
        ),
        request(
            "marketing", "Marketing", "We can pay for posters at five stations on weekends. Which five?",
            "Do you want the most people, or the places where a weekend is special? KLCC is full every day.",
            "Stations with at least 8,000 people on a weekend day, ranked by how much busier they are than on a working day.",
            f"{', '.join(dict.fromkeys(m['station'] for m in five))}.",
            f"In that order, with {sum(m['weekend_day'] for m in five):,} people on a weekend day together. The station to avoid is {avoid[0]['station']}: it loses {1 - avoid[0]['ratio']:.0%} of its people when the offices close.",
            both([(f"{m['station']} ({m['line_name']})", m["ratio"] - 1, True) for m in five] + [(f"{m['station']} ({m['line_name']})", m["ratio"] - 1, False) for m in avoid], left=250, phone_left=196, fmt=pct) + '<p class="source">Weekend day against working day, since July 2026.</p>',
            "The counts are solid. Bukit Jalil is on the list because of concerts, so ask for the event calendar before you book it. The data says how many people pass, not who looks up.",
            sql("3_marketing.sql"),
        ),
        request(
            "customer-service", "Customer service", "When do we need people on the phones?",
            "Can I have the times of your calls? There was no log of them, so we needed a stand-in.",
            "Trips that start in each hour on the trains between cities, on ordinary days of this year. We assume that calls follow trips.",
            "From six to nine and from five to eight on working days. On weekends, one steady shift from ten to seven.",
            f"{share:.0%} of all trips on a working day start in those six hours. A weekend has no peaks, only a long middle.",
            f'{fit(f"""<div class="chart">{hour_chart(760, 260, 14, 1)}</div>""", f"""<div class="chart">{hour_chart(372, 210, 12.5, 3)}</div>""")}<ul class="key"><li><i style="background:{BLUE}"></i>working day, peak</li><li><i></i>working day</li><li><i class="n"></i>weekend</li></ul>',
            "The hours of the trips are solid. The step from trips to calls is a guess. Two weeks of call times would settle it.",
            sql("4_customer_service.sql"),
        ),
        request(
            "strategy", "Strategy", "Did the new line bring new riders, or did they just switch?",
            "Switch from where? Someone who now starts at a new station next to the old one is not a new rider.",
            "Entries on ordinary working days before and after the opening, compared with the rest of the network, which the new line does not touch.",
            f"Mostly new. Of {round(sa, -2):,.0f} trips a working day, about {round(moved, -2):,.0f} came from older stations nearby.",
            f"{old[0]['station']} lost the most, {-old[0]['effect']:,.0f} entries a day. Two stations gained a lot, Glenmarie and Bandar Utama, but that is where people change to the new line. The file counts them twice, so I left them out.",
            both([("New line", sa, True), ("came from stations nearby", moved, False), ("not explained by them", sa - moved, True)], left=230, phone_left=170),
            "The line opened on 29 June 2026 and was free in July, so I compare from August on. Five months is short. People who came by car or bus count as new here.",
            sql("5_strategy.sql"),
        ),
    ]  # fmt: skip
    body = f"""
<section class="game"><div class="wrap">
<h1 style="max-width:18ch">Five questions on one Monday. Who goes first?</h1>
<p class="lead">The teams and their questions are invented, the kind that any company has. The data and the answers are real, as of {day(fin["on"]):%-d %B %Y}.</p>
<div class="scroll" style="margin-top:28px"><table><thead><tr><th>Score</th><th>Team</th><th>Question</th><th class="n opt">Impact</th><th class="n opt">Due in</th></tr></thead><tbody>{log}</tbody></table></div>
<p class="source">Score: impact from 1 to 5, times ten, plus up to 20 points for a close deadline. Everybody can see the list, so nobody has to ask where they are in it. The same log is in the <a href="/files/morning-desk.xlsx">Excel workbook</a>, and every request starts with a {code("docs/request-form.md", "short form")}.</p>
</div></section>
{"".join(first)}
"""
    page("requests", "Requests: five teams, five answers", "Five data requests from five teams: what was asked, what was agreed, the answer and how sure I am.", body, "/requests")


if __name__ == "__main__":
    main()
