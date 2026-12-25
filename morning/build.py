"""From the warehouse to the figures that the site, the reports and the dashboards show.

python -m morning.build            fetch, check, compute, write
python -m morning.build --offline  the same with the files already in cache/
"""

import json
import sys

import pandas as pd

from . import checks, sources
from .forecast import Closing
from .sources import DATA, SQL
from .warehouse import connect


def records(con, sql: str) -> list[dict]:
    d = con.sql(sql).df()
    for c in d.columns:
        if str(d[c].dtype).startswith("datetime"):
            d[c] = d[c].dt.strftime("%Y-%m-%d")
    return json.loads(d.to_json(orient="records", double_precision=6))


def one(con, sql: str):
    return con.sql(sql).fetchall()[0][0]


def strip(con, day: str, line: str, first: str = "", last: str = "ZZ") -> list[dict]:
    """The stations of one line on one day, in travel order."""
    return records(
        con,
        f"""
        select s.code, s.station, d.people_in::int as people_in, d.people_out::int as people_out, c.expected::int as normal, coalesce(c.signal, 'normal') as signal
        from stations s join station_days d on d.code = s.code and d.day = '{day}' left join station_checks c on c.code = s.code and c.day = d.day
        where s.line = '{line}' and s.code between '{first or line}' and '{last}' order by s.stop""",
    )


def around(con, day: str, days: int = 21) -> list[dict]:
    return records(
        con,
        f"""
        select n.day, n.people::int as trips, n.expected::int as normal, n.kind, k.name from network_days n join day_kinds k using (day)
        where n.day between date '{day}' - {days} and date '{day}' + 7 order by n.day""",
    )


def story(con) -> dict:
    """The six mornings, and the numbers the pages quote."""
    blind = "s.line = 'PYL' and s.code not in ('PYL03', 'PYL04')"
    facts = {
        "newest": str(one(con, "select max(day) from station_days")),
        "rows": one(con, "select count(*) from raw_station_pairs"),
        "stations": one(con, "select count(*) from stations"),
        "naive_2026": int(one(con, "select sum(ridership) from raw_station_pairs where year(day) = 2026")),
        "true_2026": int(one(con, "select sum(trips) from station_pairs where year(day) = 2026")),
        "mutiara_in": int(one(con, "select sum(people_in) from station_days where code = 'KG25' and day between '2024-04-15' and '2024-04-18'")),
        "blind_stations": one(con, f"select count(*) from stations s where {blind}"),
        "blind_in": int(one(con, f"select sum(people_in) from station_days join stations s using (code) where {blind}")),
        "blind_out": int(one(con, f"select sum(people_out) from station_days join stations s using (code) where {blind}")),
        "blind_in_2026": int(one(con, f"select sum(people_in) from station_days join stations s using (code) where {blind} and year(day) = 2026")),
        "days_compared": one(con, "select count(*) from usual_rule"),
        "usual_rings": one(con, "select count(*) from usual_rule where rings"),
        "usual_holiday": one(con, "select count(*) from usual_rule where rings and reason = 'holiday'"),
        "usual_echo": one(con, "select count(*) from usual_rule where rings and reason = 'echo'"),
        "my_rings": one(con, "select count(*) from network_days where rings"),
        "my_days": one(con, "select count(*) from network_days"),
        "workdays": one(con, "select count(*) from network_days where kind = 'ordinary' and weekday <= 5"),
        "workdays_within_10": one(con, "select count(*) from network_days where kind = 'ordinary' and weekday <= 5 and abs(people / expected - 1) <= 0.10"),
        "quiet_mornings": one(con, "select count(*) from network_days where day not in (select day from messages)"),
        "record_day": str(one(con, "select day from network_days order by people desc limit 1")),
        "record_trips": int(one(con, "select max(people) from network_days")),
        "boardings_nov": int(one(con, "select sum(boardings) from service_days where mode = 'Rail in the city' and day between '2026-11-01' and '2026-11-30'")),
        "trips_nov": int(one(con, "select sum(people_in) from station_days where day between '2026-11-01' and '2026-11-30'")),
        "transfer_free": int(one(con, "select sum(trips) from station_pairs join stations a on a.code = origin join stations b on b.code = destination where (a.line = 'SA') <> (b.line = 'SA')")),
        "kuantan_zero_days": one(con, "select count(*) from service_days where service = 'Bus Kuantan' and boardings = 0"),
    }
    cases = {
        "mutiara": {"day": "2024-04-16", "strip": strip(con, "2024-04-16", "KG", "KG20", "KG31"),
                    "history": records(con, "select day, people_in::int as people_in, people_out::int as people_out from station_days where code = 'KG25' and day between '2024-04-08' and '2024-04-24' order by day")},
        "monday": {"day": "2024-07-08", "days": around(con, "2024-07-08")},
        "border": {"day": "2025-12-11", "strip": strip(con, "2025-12-11", "KJ")},
        "ampang": {"day": "2023-04-03", "strip": strip(con, "2023-04-03", "AG"), "days": records(con, "select day, sum(people_in)::int as trips from station_days where day between '2023-03-20' and '2023-04-03' group by day order by day")},
        "kuantan": {"day": "2025-12-15", "days": records(con, "select day, boardings::int as trips from service_days where service = 'Bus Kuantan' and day between '2025-11-24' and '2025-12-22' order by day")},
        "concert": {"day": "2026-12-12", "strip": strip(con, "2026-12-12", "SP")},
    }  # fmt: skip
    kinds = records(
        con,
        "select u.day, round(u.change, 4) as change, u.rings, u.reason, coalesce(n.rings, false) as mine, n.day is not null as compared, k.name from usual_rule u left join network_days n using (day) join day_kinds k using (day) order by u.day",
    )
    putrajaya = records(
        con,
        "select s.code, s.station, sum(people_in)::bigint as people_in, sum(people_out)::bigint as people_out from station_days join stations s using (code) where s.line = 'PYL' group by all order by s.code",
    )
    # What each rule says on the six mornings.
    six = ",".join(f"date '{c['day']}'" for c in cases.values())
    said = records(
        con,
        f"select u.day, u.rings, u.reason, round(u.change, 4) as change, list(m.topic order by m.topic) filter (m.topic is not null) as topics, list(m.stations order by m.topic) filter (m.topic is not null) as stations from usual_rule u left join messages m using (day) where u.day in ({six}) group by all",
    )
    said = {str(r["day"]): {k: v for k, v in r.items() if k != "day"} for r in said}
    borders = records(
        con,
        "select r.day, round(sum(r.people) / sum(r.expected) - 1, 3) as change from ranges r join stations s using (code) where s.line = 'KJ' and s.stop between 20 and 36 and strftime(r.day, '%m-%d') = '12-11' group by r.day order by r.day",
    )
    return {"facts": facts, "cases": cases, "said": said, "borders": borders, "days": kinds, "putrajaya": putrajaya}


def morning(con) -> dict:
    """What the newest day looks like, and who gets a message."""
    day = one(con, "select max(day) from network_days")
    net = records(con, f"select n.*, k.name from network_days n join day_kinds k using (day) where day = '{day}'")[0]
    found = records(con, f"select * from alarms where day = '{day}' and not known order by abs(gap) desc")
    known = one(con, f"select count(*) from alarms where day = '{day}' and known")
    last = records(
        con,
        f"""
        select n.day, n.people::int as trips, n.expected::int as normal, n.room, n.kind, k.name, n.rings,
               (select count(*) from messages m where m.day = n.day) as messages
        from network_days n join day_kinds k using (day) where n.day > date '{day}' - 35 order by n.day""",
    )
    lines = records(
        con,
        f"""
        select s.line_name, s.line_order, sum(c.people)::int as people, sum(c.expected)::int as normal from station_checks c join stations s using (code)
        where c.day = '{day}' group by all order by s.line_order""",
    )
    return {
        "day": str(day),
        "network": net,
        "alarms": found,
        "known_issues": known,
        "days": last,
        "lines": lines,
        "strips": {x["line_name"]: strip(con, str(day), x["line"]) for x in records(con, "select * from lines order by line_order")},
    }


def closing(con, on: int | None = None) -> dict:
    """Where the month is going, and how far off the same method was in past months on the same day of the month."""
    trips = con.sql("select day, sum(people_in)::double as trips from station_days group by day order by day").df()
    trips = pd.Series(trips["trips"].values, pd.to_datetime(trips["day"]))
    c = Closing(trips, pd.read_csv(DATA / "calendar.csv", parse_dates=["date"]).set_index("date"))
    cut = trips.index[-1]
    now = c.month(cut)
    last = (cut.replace(day=1) - pd.Timedelta(days=1)).strftime("%Y-%m")
    test = c.backtest("2023-07", last, on or min(cut.day, 28))
    return {
        "on": cut.strftime("%Y-%m-%d"), "so_far": round(now["so_far"]), "closing": round(now["closing"]), "simple": round(now["simple"]),
        "rest": [{"day": d.strftime("%Y-%m-%d"), "trips": round(v), "name": c.name.get(d, "")} for d, v in now["rest"].items()],
        "last_year": round(trips[f"{cut.year - 1}-{cut.month:02d}"].sum()), "months_tested": len(test),
        "median_miss": round(test["miss"].abs().median(), 5), "simple_median_miss": round(test["simple_miss"].abs().median(), 5),
        "worst_miss": round(test["miss"].abs().max(), 5), "simple_worst_miss": round(test["simple_miss"].abs().max(), 5),
        "tests": [{k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()} for r in test.to_dict("records")],
    }  # fmt: skip


def requests(con) -> dict:
    out = {p.stem: records(con, p.read_text()) for p in sorted((SQL / "requests").glob("*.sql"))}
    return out | {"2_finance": closing(con)}


def outcomes(con) -> dict:
    """What became of the two forecasts in the finance answer. Empty until the days have come."""
    said = json.loads((DATA / "requests.json").read_text())["2_finance"]
    month, rest = said["on"][:7], {r["day"]: r["trips"] for r in said["rest"]}
    end = max(rest)
    real = dict(con.sql(f"select day::varchar, sum(people_in)::bigint from station_days where day in ({', '.join(f"date '{d}'" for d in rest)}) group by day").fetchall())
    out = {"days": [{"day": d, "said": v, "real": real[d]} for d, v in rest.items() if d in real]}
    if end in real:
        out["month"] = {"said": said["closing"], "real": int(one(con, f"select sum(people_in) from station_days where strftime(day, '%Y-%m') = '{month}'"))}
    return out


def write(name: str, content, *folders) -> None:
    for folder in folders or (DATA,):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":"), default=str) + "\n")


def main() -> None:
    if "--offline" not in sys.argv:
        print(sources.download(), "files fetched")
    con = connect()
    results = checks.run(con)
    checks.stop_if_broken(results)
    listed = [{k: r[k] for k in ("id", "name", "owner", "level", "why", "file", "found")} for r in results]
    write("checks.json", listed)
    # The six mornings and the five answers were given on 24 December 2026. An answer does not change afterwards, so
    # these two files are only written again on purpose. What became of the forecasts goes into outcomes.json.
    if "--answers" in sys.argv:
        write("story.json", story(con))
        write("requests.json", requests(con))
    m = morning(con)
    write("today.json", m)
    write("closing.json", closing(con))
    write("outcomes.json", outcomes(con))
    print(f"{m['day']}: {m['network']['people']:,.0f} trips, {len(m['alarms'])} stations to look at, {sum(1 for r in listed if r['found'])} of {len(listed)} checks have something to say")


if __name__ == "__main__":
    main()
