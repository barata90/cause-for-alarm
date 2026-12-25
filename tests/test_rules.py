"""The rules on small invented days, where the right answer can be worked out by hand."""

import datetime as dt

import duckdb
import pandas as pd
import pytest

from morning.checks import stop_if_broken
from morning.forecast import Closing
from morning.sources import SQL, files, is_final


def desk(change=None, days=200):
    """Three stations with 1,000 people in and out every day, and one change."""
    con = duckdb.connect()
    con.execute(
        "create table stations as select * from (values ('AA01', 'North', 'AA', 'Blue', 1), ('AA02', 'Middle', 'AA', 'Blue', 2), ('AA03', 'South', 'AA', 'Blue', 3)) t(code, station, line, line_name, stop)"
    )
    con.execute("create table calendar(day date, name text, kind text, source text)")
    # A small wobble, so that a usual miss exists.
    con.execute(f"""create table station_days as
        select d::date as day, code, 5000 + 40 * (dayofyear(d) % 5) as people_in, 5000 + 40 * (dayofyear(d) % 3) as people_out, 0 as people
        from range(date '2026-01-01', date '2026-01-01' + {days}, interval 1 day) t(d), stations""")
    if change:
        con.execute(change)
    con.execute("update station_days set people = people_in + people_out")
    for file in ("30_expected.sql", "40_alarms.sql"):
        con.execute((SQL / file).read_text())
    return con


def signals(con, day):
    return dict(con.execute("select code, signal from alarms where day = ?", [day]).fetchall())


def test_a_normal_day_is_silent():
    con = desk()
    assert con.execute("select count(*) from alarms").fetchone()[0] == 0 and con.execute("select count(*) from messages").fetchone()[0] == 0


def test_each_kind_of_surprise_gets_its_own_name():
    con = desk("update station_days set people_out = 0 where code = 'AA02' and day = '2026-06-02'")
    assert signals(con, "2026-06-02") == {"AA02": "one way"}
    con = desk("update station_days set people_in = 3, people_out = 0 where code = 'AA01' and day = '2026-06-02'")
    assert signals(con, "2026-06-02") == {"AA01": "zero"}
    con = desk("update station_days set people_in = 14000, people_out = 14000 where code = 'AA03' and day = '2026-06-02'")
    assert signals(con, "2026-06-02") == {"AA03": "crowd"}


def test_a_holiday_is_compared_with_sundays_and_not_with_mondays():
    slow = "update station_days set people_in = people_in * 0.6, people_out = people_out * 0.6 where dayofweek(day) = 0 or day = '2026-06-01'"
    con = desk(slow)
    assert con.execute("select rings from network_days where day = '2026-06-01'").fetchone()[0]
    con = desk(slow + "; insert into calendar values ('2026-06-01', 'Holiday', 'holiday', 'test')")
    assert not con.execute("select rings from network_days where day = '2026-06-01'").fetchone()[0]
    # The usual rule rings anyway, and once more a week later.
    assert [r[0] for r in con.execute("select reason from usual_rule where rings and day >= '2026-06-01' and day <= '2026-06-08' order by day").fetchall()] == ["holiday", "echo"]


def test_when_everything_moves_it_is_one_message():
    con = desk("update station_days set people_in = people_in * 0.5, people_out = people_out * 0.5 where day = '2026-06-02'")
    assert con.execute("select topic, stations from messages where day = '2026-06-02'").fetchall() == [("network", 1)]


def test_a_known_fault_stops_ringing_after_six_weeks():
    con = desk("update station_days set people_out = 0 where code = 'AA02' and day >= '2026-05-01'")
    first, later = con.execute("select min(day) filter (where not known), max(day) filter (where not known) from alarms").fetchone()
    assert first == dt.date(2026, 5, 1) and (later - first).days <= 42


def test_the_closing_estimate_of_a_steady_month_is_exact():
    days = pd.date_range("2025-06-01", "2026-06-24")
    trips = pd.Series([100.0 if d.dayofweek < 5 else 60.0 for d in days], days)
    calendar = pd.DataFrame({"kind": ["holiday"], "name": ["Day off"]}, index=pd.to_datetime(["2026-06-29"]))
    got = Closing(trips, calendar).month(pd.Timestamp("2026-06-24"))
    assert got["closing"] == trips["2026-06-01":].sum() + 100 + 100 + 60 + 60 + 60 + 100  # the 29th is a Monday off and counts as a Sunday


def test_a_broken_file_stops_the_morning():
    row = {"id": "x", "name": "x", "owner": "Data", "level": "stop", "why": "", "file": "x.sql", "found": 2, "rows": pd.DataFrame({"day": [1, 2]})}
    with pytest.raises(SystemExit):
        stop_if_broken([row])
    stop_if_broken([row | {"level": "warn"}])


def test_finished_years_are_fetched_once():
    path = next(p for p in files(2027) if p.stem == "rapidrail_2025")
    assert is_final(path, dt.date(2026, 2, 1)) and not is_final(path, dt.date(2026, 1, 31))
    assert any(p.stem == "rapidrail_2027" for p in files(2027))
