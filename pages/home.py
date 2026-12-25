"""The first page: six real mornings to decide on, and what the decisions are worth."""

import datetime as dt

from .shell import INK, KEY, RED, REPO, bars, code, fit, line_map, load, near, page

S = load("story")
F, C = S["facts"], S["cases"]
R = load("requests")
CALL, CHECK, LEAVE = "call", "check", "leave"
CHOICES = [(CALL, "Call operations"), (CHECK, "Check the data"), (LEAVE, "Leave it")]
day = lambda s: dt.date.fromisoformat(s)  # noqa: E731
src = lambda url, name: f'<a href="{url}">{name}</a>'  # noqa: E731


def find(strip, name):
    return next(s for s in strip if s["station"] == name)


def strip(stops, first, last, **o):
    size = o.pop("size")
    return fit(line_map(stops, size=size, **o), line_map(near(stops, first, last), width=372, size=13, edge=54, **{**o, "up": 74, "down": 74}))


def columns(rows, red, **o):
    return fit(
        f'<div class="chart">{bars(rows, "trips", "day", width=1240, height=290, highlight=(red,), **o)}</div>',
        f'<div class="chart">{bars(rows[-15:], "trips", "day", width=372, height=200, highlight=(red,), size=12.5, **{**o, "every": 7 if o.get("every") else 1})}</div>',
    )


def rounds():
    mutiara = find(C["mutiara"]["strip"], "Taman Mutiara")
    mon = C["monday"]["days"]
    m0, m7, m14 = (next(d for d in mon if d["day"] == x) for x in ("2024-07-08", "2024-07-01", "2024-07-15"))
    drop = 1 - m0["trips"] / m7["trips"]
    west = [s for s in C["border"]["strip"] if s["code"] >= "KJ20"]
    losses = [1 - (s["people_in"] + s["people_out"]) / s["normal"] for s in west]
    amp = C["ampang"]
    dark = [s for s in amp["strip"] if s["people_in"] + s["people_out"] < 0.05 * s["normal"]]
    gone = sum(s["normal"] for s in dark)
    a, b = amp["days"][-1]["trips"], amp["days"][-8]["trips"]
    k = {d["day"]: d["trips"] for d in C["kuantan"]["days"]}
    jalil = find(C["concert"]["strip"], "Bukit Jalil")
    usual = jalil["normal"] / 2
    assert all(-0.4 < b["change"] < -0.25 for b in S["borders"])
    assert min(losses) > 0.15 and len(west) == 17 and len(dark) == 5 and abs(a / b - 1) < 0.01
    short = lambda r: f"{day(r['day']):%-d %b}" if day(r["day"]).weekday() == 0 else ""  # noqa: E731
    return [
        {
            "title": f"{mutiara['people_in']:,} people walked into this station.<br>Nobody came out.",
            "where": "Taman Mutiara, Kuala Lumpur. Tuesday 16 April 2024. The numbers are real.",
            "picture": strip(C["mutiara"]["strip"], "KG22", "KG28", up=96, down=96, size=17) + KEY,
            "answer": CHECK,
            "verdict": "The riders are fine. The count is broken.",
            "why": [
                f"The number that went in is close to normal, and so are the stations on both sides. It lasted four days: {F['mutiara_in']:,} in, zero out.",
                f"On the Sunday before, a fire in the telecom room had closed the station. It {src('https://technave.com/gadget/MRT-Taman-Mutiara-resumes-service-after-fire-fiasco-38168.html', 'reopened on Monday')}. My reading: the exit gates could not report for the rest of the week. So the call goes to the data team, and the dashboard gets a note.",
            ],
        },
        {
            "title": f"Monday has {drop:.0%} fewer trips than last Monday.",
            "where": f"The whole rail network, 8 July 2024. {m0['trips']:,} trips instead of {m7['trips']:,}.",
            "picture": columns([d for d in mon if d["day"] <= "2024-07-08"], "2024-07-08", fmt=lambda v: f"{v / 1000:,.0f}k", names=short),
            "answer": LEAVE,
            "verdict": "It is a holiday.",
            "why": [
                f"The Islamic new year fell on a Sunday, so Monday was the day off. Next to other Sundays and holidays the day is only {1 - m0['trips'] / m0['normal']:.0%} low.",
                "The holiday list I had downloaded did not know this date. A check that looks for working days that behave like Sundays found it, and now the list is complete.",
            ],
        },
        {
            "title": f"The total is {1 - a / b:.1%} below last Monday.",
            "where": f"The whole rail network, 3 April 2023. {a:,} trips instead of {b:,}.",
            "picture": columns(amp["days"], "2023-04-03", fmt=lambda v: f"{v / 1000:,.0f}k", names=short),
            "answer": CALL,
            "verdict": "Five stations have nobody.",
            "why": [
                f"On a normal day about {round(gone, -3):,.0f} people pass through these five. The day before, the operator had {src('https://says.com/my/news/lrt-suspends-service-at-six-stations-on-ampang-sri-petaling-line', 'closed the north end of the line')} for safety. The total barely moved, because the rest of the network was a little busier.",
                "This is why I look at every station and not only at the total.",
            ],
            "after": strip(amp["strip"], "AG02", "AG10", up=92, down=78, size=17),
        },
        {
            "title": f"Seventeen stations on one line lose up to {max(losses):.0%} of their people.",
            "where": "The Kelana Jaya line, Thursday 11 December 2025. No fault was reported.",
            "picture": strip(C["border"]["strip"], "KJ15", "KJ24", up=112, down=84, size=15, marks={s["code"] for s in west}) + KEY,
            "answer": LEAVE,
            "verdict": "The line crosses a border.",
            "why": [
                "11 December is the birthday of the Sultan of Selangor. It is a day off in Selangor and a working day in Kuala Lumpur. All seventeen stations are in Selangor.",
                "The two states share a line, and the data shows exactly where one ends. The same stations lose about a third on every 11 December.",
            ],
        },
        {
            "title": f"Sunday: {k['2025-12-14']:,} riders. Monday: none.",
            "where": "The city buses of Kuantan, 15 December 2025.",
            "picture": columns(C["kuantan"]["days"][:22], "2025-12-15", names=lambda r: f"{day(r['day']):%-d %b}", every=3),
            "answer": CHECK,
            "verdict": "The service has ended. The number has not.",
            "why": [
                f"Sunday was the last day. {src('https://www.malaymail.com/news/malaysia/2025/11/14/rapid-kuantan-bus-service-to-end-on-dec-14-sanwa-tours-to-take-over/198330', 'Another company runs the buses now')}, and its riders are not in this file.",
                f"The file still reports a zero for every day, {F['kuantan_zero_days']} of them by the end of November 2026. Any average that includes them is wrong. The number has to leave the dashboard, with a note that says when and why.",
            ],
        },
        {
            "title": f"{jalil['people_out']:,} people get off at one station. {usual:,.0f} is normal.",
            "where": "Bukit Jalil, Saturday 12 December 2026.",
            "picture": strip(C["concert"]["strip"], "SP15", "SP22", up=120, down=120, size=17) + KEY,
            "answer": CALL,
            "verdict": "The number is right, and so is the crowd.",
            "why": [
                f"BTS played at the National Stadium, two nights in a row. The useful call was made days earlier: the operator {src('https://www.thestar.com.my/lifestyle/entertainment/2026/12/08/rapid-kl-extends-bukit-jalil-lrt-station-hours-for-bts-concerts-in-kl', 'kept the station open until 1.30 am')}.",
                'For the next concert there is a plan with numbers. It is the first of the <a href="/requests">five requests</a>.',
            ],
        },
    ]


def compare():
    """What the two rules said on the same six mornings."""
    said = S["said"]
    rings = [k for k, v in said.items() if v["rings"]]
    assert sorted(rings) == ["2024-04-16", "2024-07-08", "2026-12-12"] and said["2024-04-16"]["reason"] == "echo" and said["2024-07-08"]["reason"] == "holiday"
    count = lambda d, t: said[d]["stations"][said[d]["topics"].index(t)]  # noqa: E731
    rows = [
        ("2024-04-16", "Taman Mutiara", "The week before was a holiday", "One station has no exits"),
        ("2024-07-08", "The slow Monday", "Last Monday was not a holiday", "Silent"),
        ("2023-04-03", "The line that closed", None, f"{count('2023-04-03', 'zero')} stations at zero"),
        ("2025-12-11", "The Sultan's birthday", None, f"{count('2025-12-11', 'quiet')} quiet stations and {count('2025-12-11', 'crowd')} busy ones"),
        ("2025-12-15", "The bus that stopped", None, "Silent. The data check finds the zeros"),
        ("2026-12-12", "The concert", "The network is 25% up", f"The network is up, and {count('2026-12-12', 'crowd')} stations are crowded"),
    ]
    body = "".join(f"<tr><td>{n}</td><td>{f'<b>Rings.</b> {u}' if u else 'Silent'}</td><td>{m}</td></tr>" for _, n, u, m in rows)
    return f'<table class="score"><thead><tr><th>Morning</th><th>10% away from last week</th><th>My rule</th></tr></thead><tbody>{body}</tbody></table>'


def game():
    out = []
    names = dict(CHOICES)
    for i, r in enumerate(rounds()):
        tag = "h1" if i == 0 else "h2"
        buttons = "".join(f'<button class="button" type="button" data-choice="{k}">{n}</button>' for k, n in CHOICES)
        out.append(f"""<article class="round" data-answer="{r["answer"]}"{" hidden" if i else ""}>
<{tag} class="title{"" if i == 0 else " later"}">{r["title"]}</{tag}>
<p class="where">{r["where"]}</p>
<div class="picture">{r["picture"]}</div>
<div class="choose"><p class="ask">It is half past eight in the morning. What do you do?</p><div class="row">{buttons}</div></div>
{f'<div class="after" hidden>{r["after"]}</div>' if r.get("after") else ""}
<div class="verdict" hidden tabindex="-1"><div><h2>{names[r["answer"]]}. {r["verdict"]}</h2><p class="you"></p></div><div>{"".join(f"<p>{w}</p>" for w in r["why"])}<div class="row"><button class="button main next" type="button">{"Next morning" if i < 5 else "See how you did"}</button></div></div></div>
</article>""")
    stops = "".join(f"<li{' class=now' if i == 0 else ''}><span>Morning {i + 1}</span></li>" for i in range(6))
    end = f"""<article class="end" hidden tabindex="-1"><h2 class="result"></h2>
<p class="lead">Most dashboards start with one alarm: ring when the total is more than 10% away from the same day last week. It rang on three of these six mornings, and twice only because of a holiday. It did not notice five empty stations.</p>
<div class="scroll">{compare()}</div>
<div class="row"><a class="button main" href="#alarms">See a better rule</a><button class="button again" type="button">Play again</button></div></article>"""
    return "".join(out) + end + f'<ol class="trip" aria-label="Six mornings">{stops}</ol>'


def alarms():
    days = [d for d in S["days"] if d["compared"]]
    w, x = 1240, 1240 / len(days)
    tone = {"holiday": "#aab6c4", "echo": "#d3dae2", "other": INK}
    count = {k: sum(1 for d in days if d["rings"] and d["reason"] == k) for k in tone}
    usual, mine = sum(count.values()), sum(1 for d in days if d["mine"])
    top = "".join(f'<rect x="{i * x:.2f}" y="26" width="{max(x, 1.5):.2f}" height="58" fill="{tone[d["reason"]]}"/>' for i, d in enumerate(days) if d["rings"])
    low = "".join(f'<rect x="{i * x:.2f}" y="124" width="{max(x, 1.8):.2f}" height="58" fill="{RED}"><title>{d["day"]}</title></rect>' for i, d in enumerate(days) if d["mine"])
    years = "".join(
        f'<path d="M{i * x:.1f} 88V120" stroke="#c4cdd8"/><text x="{i * x + 6:.1f}" y="109" font-size="15">{d["day"][:4]}</text>' for i, d in enumerate(days) if d["day"][5:] == "01-01" or i == 0
    )
    svg = f'<svg viewBox="0 0 {w} 208" role="img" aria-label="Days on which each rule rings, 2023 to 2026"><text x="0" y="16" font-size="17" style="fill:{INK};font-weight:700">10% away from last week: {usual} alarms</text>{top}{years}<text x="0" y="204" font-size="17" style="fill:{INK};font-weight:700">Away from a normal day of the same kind: {mine} alarms</text>{low}</svg>'
    share = (count["holiday"] + count["echo"]) / usual
    return usual, mine, count, share, svg


def main():
    usual, mine, count, share, svg = alarms()
    blind = [s | {"signal": "one way" if not s["people_out"] else "normal", "normal": None} for s in S["putrajaya"]]
    missing = F["blind_in_2026"] / (F["true_2026"] + F["blind_in_2026"])
    ops, fin, mar, ser, new = R["1_operations"], R["2_finance"], R["3_marketing"], R["4_customer_service"], R["5_strategy"]
    sa = sum(r["after"] for r in new if r["line"] == "SA")
    moved = -sum(r["effect"] for r in new if r["line"] != "SA" and r["code"] not in ("KJ27", "KG09"))
    early = sum(h["working_day"] for h in ser if 6 <= h["hour"] <= 8) / sum(h["working_day"] for h in ser)
    late = sum(h["working_day"] for h in ser if 17 <= h["hour"] <= 19) / sum(h["working_day"] for h in ser)
    five = [r for r in mar if r["weekend_day"] >= 8000][:5]
    big = ops[0]
    kerinchi = next(m for m in mar if m["station"] == "Kerinchi")
    assert 0.7 < 1 - kerinchi["ratio"] < 0.77
    asks = [
        (
            "Operations",
            "How many people do we plan for at the next concert?",
            f"Up to {big['arrived']:,} arrivals, and {big['really_missing']:.0%} fewer on the way back. My first answer was {big['seems_missing']:.0%}. It was wrong.",
        ),
        ("Finance", "What will December close at?", f"{fin['closing'] / 1e6:.1f} million trips. The method was usually {fin['median_miss']:.1%} off in {fin['months_tested']} past months."),
        ("Marketing", "Where do our weekend posters go?", f"To {five[0]['station']} and {five[1]['station']} first. Not to Kerinchi, which loses three of four people when the offices close."),
        ("Customer service", "When do we need people on the phones?", f"From six to nine and from five to eight. {early + late:.0%} of all working-day trips start in those six hours."),
        ("Strategy", "Did the new line bring new riders?", f"Mostly. Of {sa:,.0f} trips on a working day, about {moved:,.0f} came from older stations nearby."),
    ]
    body = f"""
<section class="game"><div class="wrap" id="game">{game()}</div></section>

<section id="alarms"><div class="wrap">
<h2>An alarm that always rings is a clock</h2>
<p class="lead">I ran both rules on {F["my_days"]:,} days, up to {day(F["newest"]):%-d %B %Y}. The usual one rings {usual} times, and {share:.0%} of that is a holiday or the week after a holiday, when a normal day looks like a jump. Mine rings {mine} times.</p>
<div class="chart line" style="--min:760px">{svg}</div>
<ul class="key"><li><i style="background:#aab6c4"></i>a holiday or a quiet week, {count["holiday"]}</li><li><i style="background:#d3dae2"></i>one week after it, {count["echo"]}</li><li><i style="background:{INK}"></i>anything else, {count["other"]}</li><li><i style="background:{RED}"></i>my rule, {mine}</li></ul>
<div class="two" style="margin-top:40px"><h3>The rule in one sentence</h3><div><p>Compare a Tuesday with the last six ordinary Tuesdays and a holiday with Sundays, take the middle value, and ring only when the gap is far bigger than this number's usual gap. On {F["workdays_within_10"] / F["workdays"]:.0%} of working days the network stays within 10% of that.</p><p style="margin-top:12px">It is about sixty lines of SQL: {code("sql/30_expected.sql", "what is normal")} and {code("sql/40_alarms.sql", "who gets a call")}. Swap stations for shops, agents or campaigns, and nothing else has to change.</p></div></div>
</div></section>

<section class="pale"><div class="wrap">
<h2>Then the first morning turned up 32 more times</h2>
<p class="lead">What goes in must come out. I ran that check on all {F["stations"]} stations since January 2023. On the Putrajaya line, {F["blind_stations"]} stations have counted {F["blind_in"] / 1e6:.1f} million people going in, and not a single one coming out.</p>
<div class="picture">{line_map(blind, up=120, down=60, normal=False, size=14)}</div>
<div class="two"><div class="big">{F["blind_in"]:,}<p style="font:400 18px/1.5 Overpass;letter-spacing:0">people in, zero out, until {day(F["newest"]):%-d %B %Y}</p></div>
<div><p>So every trip that ends at one of these stations is missing from the open file. For 2026 that is at least {F["blind_in_2026"] / 1e6:.0f} million trips, about one in {1 / missing:.0f}. The page of the dataset does not mention it.</p><p style="margin-top:12px">I wrote it down for the owner of the data, with the stations, the dates and the query. It also changed one of my own answers.</p><div class="row"><a class="button main" href="/checks#note">Read the note</a><a class="button" href="/checks">All eleven checks</a></div></div></div>
</div></section>

<section><div class="wrap">
<div class="two"><div><h2>The dashboard runs on a Power BI of my own</h2></div><div><p class="lead" style="margin-top:0">NusaBI is a business intelligence tool that I built myself. It has a data model, measures in a language close to DAX, filters that talk to each other, and an editor. It runs in your browser, so there is nothing to install.</p><div class="row"><a class="button main" href="/report">Open the live dashboard</a><a class="button" href="/nusabi">How it compares with Power BI</a></div></div></div>
<figure style="margin-top:40px"><a href="/report/?edit"><img class="shot" src="/img/nusabi-editor.webp" width="1600" height="1000" alt="The editor of NusaBI: a calendar of four years on the canvas, the chart types and the fields on the right"></a><figcaption>This is my tool and not a picture of Power BI. The calendar in the middle is one of two chart types I added for this project. <a href="/report/?edit">Open the editor</a> on a large screen and move things around, nothing can break.</figcaption></figure>
</div></section>

<section><div class="wrap">
<h2>Five teams ask, five answers go back</h2>
<ol class="asks">{"".join(f'<li><b>{t}</b><span class="q">{q}</span><span class="a">{a}</span></li>' for t, q, a in asks)}</ol>
<div class="row"><a class="button main" href="/requests">How each answer was made</a></div>
</div></section>

<section class="pale"><div class="wrap">
<h2>Take it with you</h2>
<ul class="files">
<li><a href="/files/weekly-report.pdf">Weekly report, one page</a><p>For people who never open a dashboard. The words follow the numbers.</p></li>
<li><a href="/files/morning-desk.xlsx">Excel workbook</a><p>1,200 live formulas: a weekly report, a page per morning, a month-end estimate, a reconciliation and the request log.</p></li>
<li><a href="{REPO}/tree/main/powerbi">Power BI project</a><p>The same tables, measures and pages as in NusaBI, written from one source.</p></li>
<li><a href="{REPO}">SQL, Python and the rest of the code</a><p>{F["rows"] / 1e6:.0f} million rows from the raw files to the last page in about a minute.</p></li>
</ul>
</div></section>
"""
    page(
        "index",
        "Cause for Alarm: which number needs a call this morning?",
        "Six real mornings from the rail network of Kuala Lumpur. Some numbers are a problem, some are a holiday, and some are simply wrong. A data analyst portfolio by Amrin Barata.",
        body,
        "/",
        '\n<script src="/game.js" defer></script>',
    )
    return {"usual": usual, "mine": mine, "share": share, "missing": missing, "early": early, "late": late, "sa": sa, "moved": moved}


if __name__ == "__main__":
    print(main())
