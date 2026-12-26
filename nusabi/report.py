"""The dashboard, written for NusaBI.

NusaBI is my own business intelligence tool: a Power BI of my own that runs in the browser. It has a data model with relationships,
a measure language close to DAX, cross-filtering and an editor. This file writes the report the way NusaBI would save it. The Power BI
project in ../powerbi is written from the same tables, measures and pages, so the two cannot drift apart.

    python -m nusabi.report
"""

import base64
import gzip
import io
import json

import pandas as pd
import pyarrow as pa

from morning.sources import DATA, SITE
from morning.warehouse import connect

OUT = SITE / "report"
TYPES = {"int64": ("BIGINT", "integer"), "double": ("DOUBLE", "decimal"), "string": ("VARCHAR", "text"), "date32[day]": ("DATE", "date")}
INT, PCT, PCT1 = {"kind": "number", "decimals": 0}, {"kind": "percent", "decimals": 0}, {"kind": "percent", "decimals": 1}
KINDS = {"ordinary": "Ordinary day", "holiday": "Holiday", "quiet": "Quiet week", "busy": "Crowd night"}
KIND_ORDER = {"Ordinary day": 1, "Holiday": 2, "Quiet week": 3, "Crowd night": 4}
STATUS = {"normal": "As usual", "crowd": "More than usual", "quiet": "Less than usual", "zero": "Nobody at all", "one way": "People go in, nobody comes out", "known": "As usual, exits never counted"}
STATUS_ORDER = {v: i for i, v in enumerate(STATUS.values(), 1)}
CASES = {
    "2024-04-16": "Tue 16 Apr 2024: in, but not out",
    "2023-04-03": "Mon 3 Apr 2023: the total looks fine",
    "2025-12-11": "Thu 11 Dec 2025: half a line goes quiet",
    "2025-10-25": "Sat 25 Oct 2025: a whole line stops",
    "2026-12-12": "Sat 12 Dec 2026: the concert",
}


def col(table, column, part=None):
    return {"kind": "column", "tableId": table, "column": column} | ({"datePart": part} if part else {})


def m(id_):
    return {"kind": "measure", "measureId": id_}


def visual(id_, kind, at, title=None, options=None, filters=None, selection=None, **fields):
    x, y, w, h = at
    out = {"id": id_, "type": kind, "layout": {"x": x, "y": y, "w": w, "h": h}, "options": options or {}}
    out["fields"] = {k: v if isinstance(v, list) else [v] for k, v in fields.items()}
    if title:
        out["title"] = title
    if filters:
        out["filters"] = filters
    if selection:
        out["selection"] = {"kind": "in", "values": selection}
    return out


def text(id_, at, heading, body=""):
    return visual(id_, "text", at, options={"text": {"heading": heading, "body": body}})


def only(id_, table, column, *values):
    return {"id": id_, "field": {"tableId": table, "column": column}, "filter": {"kind": "basic", "mode": "include", "values": list(values)}, "locked": True, "hidden": True}


def since(id_, table, column, day):
    return {"id": id_, "field": {"tableId": table, "column": column}, "filter": {"kind": "range", "min": day}, "locked": True, "hidden": True}


class Report:
    """Tables, measures and pages. Both the NusaBI file and the Power BI project read them from here."""

    def __init__(self):
        self.con = connect()
        self.day = str(self.con.sql("select max(day) from network_days").fetchall()[0][0])
        self.label = pd.Timestamp(self.day).strftime("%a %-d %b %Y") + ": this morning"
        self.frames = self.load()
        self.sort = {
            "lines": {"Line": "Line order"},
            "network": {"Kind of day": "Kind order", "Weekday": "Weekday number"},
            "mornings": {"Status": "Status order", "Morning": "Morning order"},
            "services": {"Service": "Service order"},
        }
        self.names = {"lines": "Lines", "network": "Network", "mornings": "Mornings", "alarms": "Alarms", "services": "Services", "gates": "Gates", "checks": "Checks"}
        self.links = [("mornings", "Line", "lines", "Line"), ("alarms", "Line", "lines", "Line"), ("gates", "Line", "lines", "Line")]
        self.measures = self.formulas()
        self.pages = self.layout()

    def load(self):
        q = lambda s: self.con.sql(s).df()  # noqa: E731
        lines = q("select line_name as Line, line_order::bigint as 'Line order' from lines order by line_order")
        network = q("""
            select n.day as Day, n.kind as 'Kind of day', k.name as 'Name of the day', dayname(n.day) as Weekday, n.weekday::bigint as 'Weekday number', year(n.day)::varchar as Year,
                   n.people::bigint as 'Trip count', n.expected::bigint as 'Normal count', n.rings::int::bigint as 'My ring', u.rings::int::bigint as 'Usual ring'
            from network_days n join day_kinds k using (day) join usual_rule u using (day) order by n.day""")
        network["Kind of day"] = network["Kind of day"].map(KINDS)
        network["Kind order"] = network["Kind of day"].map(KIND_ORDER)
        cases = {self.day: self.label} | CASES
        mornings = q(f"""
            select d.day::varchar as Morning, s.code || ' ' || s.station as Station, s.line_name as Line, case when a.known then 'known' else coalesce(c.signal, 'normal') end as Status,
                   d.people_in::bigint as 'In count', d.people_out::bigint as 'Out count', (case when a.known then coalesce(c.expected, d.people) else coalesce(c.expected, d.people) / 2 end)::bigint as 'Half normal count', d.people::bigint as 'People count', coalesce(c.expected, d.people)::bigint as 'Normal people count'
            from station_days d join stations s using (code) left join station_checks c using (day, code) left join alarms a using (day, code)
            where d.day in ({", ".join(f"date '{x}'" for x in cases)}) and d.people > 0 or d.day = date '2023-04-03' and s.line = 'AG' order by 1, 2""")
        mornings["Morning"] = mornings["Morning"].map(cases)
        mornings["Morning order"] = mornings["Morning"].map({v: i for i, v in enumerate(cases.values(), 1)})
        mornings["Status"] = mornings["Status"].map(STATUS)
        mornings["Status order"] = mornings["Status"].map(STATUS_ORDER)
        alarms = q("""
            select day as Day, station as Station, line_name as Line, signal as 'What happened', people::bigint as 'People that day', normal_today::bigint as 'Usual for that day', gap::bigint as Difference
            from alarms where not known order by day, abs(gap) desc""")
        alarms["What happened"] = alarms["What happened"].map(STATUS)
        services = q("""
            select date_trunc('month', day)::date as Month, service as Service, mode as 'Kind of service', service_order::bigint as 'Service order', sum(boardings)::bigint as Boardings, count(*)::bigint as Days
            from service_days where day >= '2024-01-01' group by all having sum(boardings) > 0 order by 1, 4""")
        gates = q("""
            select year(d.day)::varchar as Year, s.line_name as Line, s.code || ' ' || s.station as Station, sum(d.people_in)::bigint as 'In count', sum(d.people_out)::bigint as 'Out count'
            from station_days d join stations s using (code) group by all having sum(d.people) > 0 order by 1, 2, 3""")
        checks = pd.DataFrame(json.loads((DATA / "checks.json").read_text()))
        checks = pd.DataFrame(
            {
                "Check": checks["name"],
                "Owner": checks["owner"],
                "Result": ["Pass" if not f else "Has something to say" for f in checks["found"]],
                "If it fails": checks["level"].map({"stop": "Nothing is published", "warn": "A person decides"}),
                "Rows found": checks["found"].astype(int),
            }
        )
        out = {"lines": lines, "network": network, "mornings": mornings, "alarms": alarms, "services": services, "gates": gates, "checks": checks}
        for f in out.values():
            for c in ("Day", "Month"):
                if c in f:
                    f[c] = pd.to_datetime(f[c]).dt.date
        return out

    def formulas(self):
        rows = [
            ("trips", "Trips", "network", "SUM(Network[Trip count])", INT, "One trip is one person going in at one station and out at another."),
            ("normal", "Normal", "network", "SUM(Network[Normal count])", INT, "The middle of the last six days of the same kind."),
            ("change", "Away from normal", "network", "DIVIDE([Trips] - [Normal], [Normal])", PCT1, "Zero means a day like the others of its kind."),
            (
                "workday",
                "Trips on a working day",
                "network",
                'CALCULATE(AVERAGE(Network[Trip count]), Network[Kind of day] = "Ordinary day", Network[Weekday number] <= 5)',
                INT,
                "Average of ordinary days, Monday to Friday.",
            ),
            ("before", "Trips a year earlier", "network", "CALCULATE([Trips], SAMEPERIODLASTYEAR(Network[Day]))", INT, "The same dates one year before."),
            ("growth", "Growth on last year", "network", "DIVIDE([Trips] - [Trips a year earlier], [Trips a year earlier])", PCT1, ""),
            ("rings", "Mornings my rule rings", "network", "SUM(Network[My ring])", INT, "Ordinary days outside the normal range."),
            ("usual", "Mornings the usual rule rings", "network", "SUM(Network[Usual ring])", INT, "More than 10% away from the same day last week."),
            ("p_in", "People in", "mornings", "SUM(Mornings[In count])", INT, ""),
            ("p_out", "People out", "mornings", "SUM(Mornings[Out count])", INT, ""),
            ("p_half", "Half a normal day", "mornings", "SUM(Mornings[Half normal count])", INT, "Half of the people of a normal day, because one half goes in and the other half comes out."),
            (
                "look",
                "Stations to look at",
                "mornings",
                'CALCULATE(COUNTROWS(Mornings), Mornings[Status] <> "As usual", Mornings[Status] <> "As usual, exits never counted") + 0',
                INT,
                "Stations far from their own normal. Says 0 when there are none.",
            ),
            ("m_change", "Against normal", "mornings", "DIVIDE(SUM(Mornings[People count]) - SUM(Mornings[Normal people count]), SUM(Mornings[Normal people count]))", PCT, ""),
            ("a_people", "People", "alarms", "SUM(Alarms[People that day])", INT, ""),
            ("a_usual", "Usual", "alarms", "SUM(Alarms[Usual for that day])", INT, ""),
            ("a_gap", "Difference to usual", "alarms", "SUM(Alarms[Difference])", INT, ""),
            (
                "daily",
                "Boardings a day",
                "services",
                "DIVIDE(SUM(Services[Boardings]), MAX(Services[Days]))",
                INT,
                "Boardings of a month divided by its days. One trip with a change of trains counts as two boardings.",
            ),
            ("g_in", "Went in", "gates", "SUM(Gates[In count])", INT, ""),
            ("g_out", "Came out", "gates", "SUM(Gates[Out count])", INT, ""),
            ("balance", "Came out, for every 100 that went in", "gates", "DIVIDE(100 * [Came out], [Went in])", INT, "Close to 100 when the gates are healthy."),
            ("found", "Rows", "checks", "SUM(Checks[Rows found])", INT, ""),
        ]
        return [{"id": i, "name": n, "tableId": t, "expression": e, "format": f, "description": d} for i, n, t, e, f, d in rows]

    def layout(self):
        d = pd.Timestamp(self.day)
        now = d.strftime("%A %-d %B %Y")
        year_ago = (d.replace(day=1) - pd.DateOffset(months=12)).strftime("%Y-%m-%d")
        five_weeks = (d - pd.Timedelta(days=34)).strftime("%Y-%m-%d")
        today = lambda i: only(i, "mornings", "Morning", self.label)  # noqa: E731
        the_day = lambda i: since(i, "network", "Day", self.day)  # noqa: E731
        line = {"station": col("mornings", "Station"), "line": col("mornings", "Line"), "status": col("mornings", "Status")}
        return [
            {"id": "today", "name": "This morning", "visuals": [
                text("t_text", (0, 0, 24, 3), now, "First the whole network, then the stations that did something the others did not."),
                visual("t_trips", "card", (0, 3, 6, 4), None, values=m("trips"), filters=[the_day("f1")]),
                visual("t_normal", "card", (6, 3, 6, 4), None, values=m("normal"), filters=[the_day("f2")]),
                visual("t_change", "card", (12, 3, 6, 4), None, values=m("change"), filters=[the_day("f3")]),
                visual("t_look", "card", (18, 3, 6, 4), None, values=m("look"), filters=[today("f4")]),
                visual("t_line", "line", (0, 7, 24, 10), "The last five weeks against a normal day", {"subtitle": "Trips a day. The two lines should run together. Where they part, look for a reason.", "endLabels": False, "sort": "axisAsc"}, axis=col("network", "Day"), values=[m("trips"), m("normal")], filters=[since("f5", "network", "Day", five_weeks)]),
                visual("t_map", "lines", (0, 17, 24, 39), "Every station of the network", {"subtitle": "Bars above the line are people who go in, bars below are people who come out. Red marks a station that needs a look. The Putrajaya line has no bars below because its exits have never been counted."}, details=line["station"], group=line["line"], legend=line["status"], values=m("p_in"), y=m("p_out"), target=m("p_half"), filters=[today("f6")]),
                visual("t_table", "table", (0, 56, 24, 18), "The stations to look at", {"totals": False, "subtitle": "Compared with what is usual for this station on this kind of day."}, columns=[col("alarms", "Station"), col("alarms", "Line"), col("alarms", "What happened")], values=[m("a_people"), m("a_usual"), m("a_gap")], filters=[since("f7", "alarms", "Day", self.day)]),
            ]},
            {"id": "mornings", "name": "Six mornings", "visuals": [
                text("m_text", (0, 0, 24, 4), "Six mornings, side by side", "Pick a morning. A closed station, a broken feed, a holiday and a concert each leave their own shape on the line."),
                visual("m_pick", "slicer", (0, 4, 9, 4), "Morning", {"slicerMode": "dropdown"}, selection=[CASES["2024-04-16"]], field=col("mornings", "Morning")),
                visual("m_line", "slicer", (9, 4, 8, 4), "Line", {"slicerMode": "dropdown"}, field=col("mornings", "Line")),
                visual("m_look", "card", (18, 4, 6, 4), None, values=m("look")),
                visual("m_map", "lines", (0, 8, 24, 40), "People in and people out", {"subtitle": "Bars above the line are people who go in, bars below are people who come out. Red marks a station that needs a look."}, details=line["station"], group=line["line"], legend=line["status"], values=m("p_in"), y=m("p_out"), target=m("p_half")),
            ]},
            {"id": "years", "name": "Four years", "visuals": [
                text("y_text", (0, 0, 15, 4), "Most surprises have a name", "Every square is a day against a normal day of its kind. A dot marks holidays, the quiet weeks around them and the yearly crowd nights."),
                visual("y_mine", "card", (15, 0, 4, 4), None, values=m("rings")),
                visual("y_usual", "card", (19, 0, 5, 4), None, values=m("usual")),
                visual("y_cal", "calendar", (0, 4, 24, 24), "Away from normal, day by day", {"colorScale": "diverging"}, when=col("network", "Day"), legend=col("network", "Kind of day"), values=m("change"), tooltips=[m("trips"), m("normal")]),
                visual("y_line", "line", (0, 28, 14, 11), "Trips on a working day, month by month", {"subtitle": "Ordinary days only, so a long holiday does not look like a loss.", "sort": "axisAsc", "endLabels": True}, axis=col("network", "Day", "month"), legend=col("network", "Year"), values=m("workday")),
                visual("y_week", "column", (14, 28, 10, 11), "The week has a shape", {"subtitle": "Trips on an average day in the last twelve months", "sort": "axisAsc", "dataLabels": False}, axis=col("network", "Weekday"), values={"kind": "aggregate", "tableId": "network", "column": "Trip count", "agg": "avg"}, filters=[since("f8", "network", "Day", year_ago)]),
            ]},
            {"id": "services", "name": "Services", "visuals": [
                text("s_text", (0, 0, 24, 4), "Fourteen services, one definition", "Boardings from the audited monthly file. A trip with one change of trains is one trip and two boardings, so this page is higher than the others on purpose."),
                visual("s_pick", "slicer", (0, 4, 8, 4), "Kind of service", {"slicerMode": "dropdown"}, selection=["Rail in the city"], field=col("services", "Kind of service")),
                visual("s_line", "line", (0, 8, 24, 13), "Boardings a day, month by month", {"endLabels": True, "sort": "axisAsc"}, axis=col("services", "Month"), legend=col("services", "Service"), values=m("daily")),
                visual("s_heat", "heatmap", (0, 21, 24, 11), "The same months as a table", {"colorScale": "blue", "dataLabels": False, "subtitle": "The last twelve months. Darker is busier."}, rows=col("services", "Service"), columns=col("services", "Month", "month"), values=m("daily"), filters=[since("f9", "services", "Month", year_ago)]),
            ]},
            {"id": "health", "name": "Data health", "visuals": [
                text("h_text", (0, 0, 24, 4), "What goes in must come out", "At 32 stations of the Putrajaya line the open file has counted people going in for four years, and not one coming out."),
                visual("h_bar", "bar", (0, 4, 12, 13), "Came out, for every 100 that went in", {"subtitle": "All days since 2023. Close to 100 means healthy gates.", "dataLabels": True, "sort": "axisAsc"}, axis=col("gates", "Line"), values=m("balance")),
                visual("h_tab", "table", (12, 4, 12, 13), "The stations of the Putrajaya line this year", {"totals": False}, columns=[col("gates", "Station")], values=[m("g_in"), m("g_out")], filters=[only("f10", "gates", "Line", "Putrajaya"), only("f11", "gates", "Year", str(d.year))]),
                visual("h_checks", "table", (0, 17, 24, 14), "Eleven checks run before anything is published", {"totals": False}, columns=[col("checks", "Check"), col("checks", "Owner"), col("checks", "Result"), col("checks", "If it fails")], values=[m("found")]),
            ]},
        ]  # fmt: skip

    def tables(self):
        out = []
        for id_, frame in self.frames.items():
            schema = arrow(frame).schema
            t = {"id": id_, "name": self.names[id_], "sqlName": f"tbl_{id_}", "rowCount": 0, "source": {"format": "parquet", "fileName": f"{id_}.parquet"},
                 "columns": [{"name": f.name, "sqlType": TYPES[str(f.type)][0], "dataType": TYPES[str(f.type)][1]} for f in schema]}  # fmt: skip
            if id_ in self.sort:
                t |= {"sortBy": self.sort[id_], "hiddenColumns": list(self.sort[id_].values())}
            if id_ == "network":
                t |= {"dateTable": {"column": "Day"}}
            out.append(t)
        return out

    def relationships(self):
        return [{"id": f"r_{i}", "fromTableId": a, "fromColumn": b, "toTableId": c, "toColumn": d, "active": True} for i, (a, b, c, d) in enumerate(self.links, 1)]


def arrow(frame):
    t = pa.Table.from_pandas(frame, preserve_index=False).replace_schema_metadata(None)
    swap = {"large_string": pa.string(), "null": pa.string(), "int32": pa.int64()}
    return t.cast(pa.schema([(f.name, swap.get(str(f.type), f.type)) for f in t.schema]))


def pack(frame) -> dict:
    t, stream = arrow(frame).combine_chunks(), io.BytesIO()
    with pa.ipc.new_stream(stream, t.schema) as w:
        w.write_table(t)
    return {"encoding": "arrow-ipc-stream+gzip+base64", "rows": t.num_rows, "payload": base64.b64encode(gzip.compress(stream.getvalue(), 9, mtime=0)).decode()}


def write(r: Report) -> None:
    report = {
        "format": "nusabi-report", "version": 13, "app": "NusaBI 0.1.0", "savedAt": f"{r.day}T23:59:00.000Z", "name": "Cause for Alarm",
        "model": {"tables": r.tables(), "relationships": r.relationships(), "measures": r.measures},
        "report": {"pages": r.pages, "theme": {"mode": "light", "paletteId": "jalur"}, "bookmarks": [], "geo": [], "filters": []},
        "data": {k: pack(f) for k, f in r.frames.items()},
    }  # fmt: skip
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    (OUT / "data" / "alarm.nusabi.json").write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    (OUT / "publish.json").write_text(json.dumps({"report": "data/alarm.nusabi.json", "title": "Cause for Alarm", "lang": "en", "home": {"label": "Back to the site", "href": "/"}}, indent=2) + "\n")
    print(len(r.pages), "pages,", len(r.measures), "measures,", len(r.frames), "tables,", {k: len(f) for k, f in r.frames.items()})


if __name__ == "__main__":
    write(Report())
