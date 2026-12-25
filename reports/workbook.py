"""The Excel workbook of the desk: a weekly report that fills itself in, a page per morning, a reconciliation and the request log.

    python -m reports.workbook

Every figure on the report sheets is a live formula on the data sheets. Yellow cells are for the reader.
"""

import datetime as dt
import json

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

from morning.sources import DATA, SITE
from morning.warehouse import connect

from .request_log import LOG
from .results import fill

OUT = SITE / "files" / "morning-desk.xlsx"
INK, YELLOW, PALE, RED, SOFT, GREEN = "16223C", "FFC629", "F3F6F9", "D3202F", "FDE4E4", "DDF3EA"
DATE, NUM, PCT = "ddd d mmm yyyy", "#,##0", "+0.0%;-0.0%;0.0%"
line = Side(style="thin", color="DFE5EC")


def font(**k):
    return Font(name="Arial", size=k.pop("size", 10), color=k.pop("color", INK), **k)


def put(ws, ref, value, fmt=None, wrap=False, **f):
    c = ws[ref]
    c.value, c.font, c.alignment = value, font(**f), Alignment(vertical="center" if not wrap else "top", wrap_text=wrap)
    if fmt:
        c.number_format = fmt
    return c


def entry(ws, ref, value, fmt=None):
    c = put(ws, ref, value, fmt, color="0000FF", bold=True, size=12)
    c.fill, c.border = PatternFill("solid", fgColor="FFFF99"), Border(left=line, right=line, top=line, bottom=line)
    c.alignment = Alignment(horizontal="left", vertical="center")
    return c


def head(ws, row, names, col=1):
    for i, n in enumerate(names):
        c = ws.cell(row, col + i, n)
        c.font, c.fill, c.alignment = font(bold=True), PatternFill("solid", fgColor=YELLOW), Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 32


def title(ws, text, sub, *widths):
    put(ws, "A1", text, size=18, bold=True)
    put(ws, "A2", sub, color="46536D")
    ws.row_dimensions[1].height = 30
    ws.sheet_view.showGridLines = False
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[L(i)].width = w


def cells(ws, row, values, fmts=None, bold=False):
    for i, v in enumerate(values):
        c = ws.cell(row, 1 + i, v)
        c.font, c.border, c.alignment = font(bold=bold), Border(bottom=line), Alignment(vertical="center")
        if fmts and fmts[i]:
            c.number_format = fmts[i]
            if fmts[i] in (NUM, PCT) and row > 1 and ws.cell(row - 1, 1 + i).fill.fgColor.rgb[-6:] == YELLOW:
                ws.cell(row - 1, 1 + i).alignment = Alignment(horizontal="right", vertical="center", wrap_text=True)
        elif i > 1 and isinstance(v, str):
            c.alignment = Alignment(vertical="center", indent=1)
            if ws.cell(row - 1, 1 + i).fill.fgColor.rgb[-6:] == YELLOW:
                ws.cell(row - 1, 1 + i).alignment = Alignment(vertical="center", wrap_text=True, indent=1)


def data_sheet(wb, name, frame, note, fmts, widths):
    ws = wb.create_sheet(name)
    put(ws, "A1", note, color="46536D")
    head(ws, 2, list(frame.columns))
    for r, row in enumerate(frame.itertuples(index=False), 3):
        for c, v in enumerate(row, 1):
            cell = ws.cell(r, c, None if pd.isna(v) else v)
            cell.font = font()
            if fmts[c - 1]:
                cell.number_format = fmts[c - 1]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[L(i)].width = w
    ws.freeze_panes = "A3"
    ws.sheet_properties.tabColor = "B7C2D0"
    return ws, len(frame) + 2


def main():
    con = connect()
    q = lambda s: con.sql(s).df()  # noqa: E731
    newest = con.sql("select max(day) from network_days").fetchall()[0][0]
    daily = q(
        "select n.day as Date, n.people::bigint as Trips, round(n.expected)::bigint as Normal, n.kind as Kind, k.name as Name, round(n.room, 4) as Allowed from network_days n join day_kinds k using (day) where n.day >= '2025-01-01' order by 1"
    )
    daily["Date"] = pd.to_datetime(daily["Date"]).dt.date
    stations = q("""
        select d.day as Date, s.code || ' ' || s.station as Station, s.line_name as Line, d.people_in::bigint as 'Went in', d.people_out::bigint as 'Came out', round(coalesce(c.normal_today, d.people))::bigint as Usual, round(coalesce(c.room, 1e9))::bigint as Allowed
        from station_days d join stations s using (code) left join station_checks c using (day, code) where d.day > (select max(day) from station_days) - 28 order by 1, s.line_order, s.stop""")
    stations["Date"] = pd.to_datetime(stations["Date"]).dt.date
    names = list(dict.fromkeys(stations["Station"]))
    recon = q("""
        with a as (select date_trunc('month', day)::date as Month, service as Service, sum(boardings)::bigint as audited from service_days where mode = 'Rail between cities' group by all),
             i as (select date_trunc('month', day)::date as Month, case service when 'ets' then 'ETS' when 'intercity' then 'Intercity' when 'komuter' then 'Komuter' when 'komuter_utara' then 'Komuter Utara' else 'Shuttle Tebrau' end as Service, sum(ridership)::bigint as daily from raw_intercity group by all)
        select Month, Service, audited as 'Audited file', daily as 'Daily file' from a join i using (Month, Service) where Month >= (select date_trunc('month', max(day)) - interval 12 month from station_days) and Month < (select date_trunc('month', max(day)) from station_days) order by 1, 2""")
    recon["Month"] = pd.to_datetime(recon["Month"]).dt.date
    trap = q(
        "select year(day)::varchar as Year, sum(ridership)::bigint as naive, (sum(ridership) filter (where origin not like 'A0%' and destination not like 'A0%'))::bigint as trips from raw_station_pairs group by all order by 1"
    )
    finance = json.loads((DATA / "closing.json").read_text())

    wb = Workbook()
    start = wb.active
    start.title = "Start"
    title(start, "The morning desk", f"Rail network of Kuala Lumpur, open data of data.gov.my, until {newest:%-d %B %Y}. Change the yellow cells, everything else follows.", 24, 96)
    for i, (a, b) in enumerate([
        ("Weekly report", "Pick a week. The table, the sentence and the chart fill themselves in."),
        ("One morning", "Pick a date. All stations against their own normal day, with a flag where somebody should look."),
        ("Month end", "What the month will close at: the days so far, plus an estimate for each day to come. Change an estimate and the total follows."),
        ("Reconcile", "Two published files compared month by month, and the trap that triples every total."),
        ("Requests", "The request log, sorted by a score that the formula works out from impact and time left. The entries are invented examples; the answers behind them are real."),
        ("Daily, Station days", "The data. Do not type here. Each morning the script writes these two sheets again."),
    ], 4):  # fmt: skip
        put(start, f"A{i}", a, bold=True, wrap=True)
        put(start, f"B{i}", b, wrap=True)
        start.row_dimensions[i].height = 32
    put(start, "A12", "Words", bold=True, size=12)
    for i, (a, b) in enumerate([
        ("Trip", "One person going in at one station and out at another. A change of trains does not count twice."),
        ("Normal", "The middle of the last six days of the same kind: Tuesdays with Tuesdays, holidays with Sundays."),
        ("Look", "A station is flagged when it is further from its usual value than it is allowed to be: five times its own usual miss, and at least 10% and 2,000 people."),
        ("Source", "data.gov.my, licence CC BY 4.0. The normal values are my own calculation."),
    ], 13):  # fmt: skip
        put(start, f"A{i}", a, bold=True, wrap=True)
        put(start, f"B{i}", b, wrap=True)
        start.row_dimensions[i].height = 32

    # ---- data sheets first, so that their size is known
    d, last_d = data_sheet(wb, "Daily", daily, "One row per day. Trips from the station file, Normal from sql/30_expected.sql.", [DATE, NUM, NUM, None, None, "0.0%"], [18, 12, 12, 12, 40, 12])
    s, last_s = data_sheet(wb, "Station days", stations, "The last 28 days, one row per station and day.", [DATE, None, None, NUM, NUM, NUM, NUM], [18, 32, 16, 12, 12, 12, 12])
    D = {k: f"Daily!${c}$3:${c}${last_d}" for k, c in zip(("date", "trips", "normal", "kind", "name", "allowed"), "ABCDEF")}
    S = {k: f"'Station days'!${c}$3:${c}${last_s}" for k, c in zip(("date", "station", "line", "in", "out", "usual", "allowed"), "ABCDEFG")}

    # ---- weekly report
    w = wb.create_sheet("Weekly report", 1)
    title(w, "Weekly report", "Trips on the rail network, Monday to Sunday", 20, 13, 13, 13, 13, 13, 38, 14)
    sunday = newest - dt.timedelta(days=(newest.weekday() + 1) % 7)
    sundays = [sunday - dt.timedelta(days=7 * i) for i in range(52)]
    put(w, "A4", "Week that ends on", bold=True)
    entry(w, "B4", sunday, "d mmm yyyy")
    w.merge_cells("B4:C4")
    for i, x in enumerate(sundays, 1):
        c = w.cell(i, 26, x)
        c.number_format, c.font = "d mmm yyyy", font(color="B7C2D0")
    w.column_dimensions["Z"].hidden = True
    pick = DataValidation(type="list", formula1=f"=$Z$1:$Z${len(sundays)}", showErrorMessage=True, errorTitle="Pick a Sunday", error="Choose one of the Sundays in the list.")
    w.add_data_validation(pick)
    pick.add("B4")
    put(w, "D4", "A list opens when you click the yellow cell.", color="66718A")
    head(w, 6, ["Day", "Trips", "Normal", "Against normal", "Last week", "Against last week", "What kind of day", "To do"])
    for i in range(7):
        r = 7 + i
        day = f"$B$4-{6 - i}"
        find = lambda k, shift="": f"INDEX({D[k]},MATCH({day}{shift},{D['date']},0))"  # noqa: E731, B023
        cells(w, r, [
            f"={day}", f"={find('trips')}", f"={find('normal')}", f"=B{r}/C{r}-1", f"={find('trips', '-7')}", f"=B{r}/E{r}-1",
            f'=IF({find("kind")}="ordinary","Ordinary day",{find("name")}&"")', f'=IF(AND({find("kind")}="ordinary",ABS(D{r})>{find("allowed")}),"Find the reason","Nothing")',
        ], ["ddd d mmm", NUM, NUM, PCT, NUM, PCT, None, None])  # fmt: skip
    cells(
        w,
        14,
        ["Week", "=SUM(B7:B13)", "=SUM(C7:C13)", "=B14/C14-1", "=SUM(E7:E13)", "=B14/E14-1", "", '=COUNTIF(H7:H13,"Find the reason")&" to explain"'],
        [None, NUM, NUM, PCT, NUM, PCT, None, None],
        bold=True,
    )
    for r in range(7, 15):
        for c in "DF":
            w[f"{c}{r}"].alignment = Alignment(horizontal="right", vertical="center")
    put(w, "A16", "The same week a year earlier", bold=True)
    put(w, "D16", f'=IFERROR(SUMIFS({D["trips"]},{D["date"]},">="&($B$4-370),{D["date"]},"<="&($B$4-364)),0)', NUM)
    put(w, "E16", '=IF(D16=0,"no data",B14/D16-1)', PCT, bold=True)
    put(w, "A18", "In words", bold=True, size=12)
    words = (
        '="In the week that ended on "&TEXT($B$4,"d mmmm yyyy")&", "&TEXT(B14,"#,##0")&" trips were made, "&TEXT(ABS(D14),"0.0%")&IF(D14>=0," more"," fewer")&" than in a normal week and "'
        '&TEXT(ABS(F14),"0.0%")&IF(F14>=0," more"," fewer")&" than the week before. The busiest day was "&TEXT(INDEX(A7:A13,MATCH(MAX(B7:B13),B7:B13,0)),"dddd")&" with "&TEXT(MAX(B7:B13),"#,##0")&" trips. "'
        '&IF(COUNTIF(H7:H13,"Find the reason")=0,"No day needs an explanation.",COUNTIF(H7:H13,"Find the reason")&IF(COUNTIF(H7:H13,"Find the reason")=1," day needs"," days need")&" an explanation.")'
    )
    put(w, "A19", words, wrap=True, size=11)
    w.merge_cells("A19:H20")
    w.row_dimensions[19].height = w.row_dimensions[20].height = 30
    w.conditional_formatting.add("H7:H13", CellIsRule(operator="equal", formula=['"Find the reason"'], fill=PatternFill("solid", bgColor=SOFT), font=Font(color=RED, bold=True)))
    bar = BarChart()
    bar.type, bar.gapWidth, bar.height, bar.width = "col", 60, 8.5, 24
    bar.add_data(Reference(w, min_col=2, min_row=6, max_row=13), titles_from_data=True)
    bar.set_categories(Reference(w, min_col=1, min_row=7, max_row=13))
    bar.series[0].graphicalProperties.solidFill = "23709C"
    normal = LineChart()
    normal.add_data(Reference(w, min_col=3, min_row=6, max_row=13), titles_from_data=True)
    normal.series[0].graphicalProperties.line.solidFill, normal.series[0].graphicalProperties.line.width = INK, 28000
    normal.series[0].smooth = False
    bar += normal
    bar.title, bar.title.overlay = "Trips and a normal day", False
    bar.y_axis.numFmt, bar.y_axis.scaling.min, bar.legend.position, bar.legend.overlay, bar.roundedCorners = "#,##0", 0, "b", False, False
    bar.x_axis.number_format, bar.x_axis.delete, bar.y_axis.delete = "ddd d mmm", False, False
    w.add_chart(bar, "A22")

    # ---- one morning
    m = wb.create_sheet("One morning", 2)
    title(m, "One morning", "Every station against what is usual for it on that kind of day", 34, 16, 12, 12, 12, 12, 12, 30)
    put(m, "A4", "Morning after", bold=True)
    entry(m, "B4", newest, "d mmm yyyy")
    days = sorted(set(stations["Date"]), reverse=True)
    for i, x in enumerate(days, 1):
        c = m.cell(i, 26, x)
        c.number_format = "d mmm yyyy"
    m.column_dimensions["Z"].hidden = True
    pick2 = DataValidation(type="list", formula1=f"=$Z$1:$Z${len(days)}", showErrorMessage=True, errorTitle="Pick a day", error="The sheet holds the last 28 days.")
    m.add_data_validation(pick2)
    pick2.add("B4")
    first, end = 8, 7 + len(names)
    put(m, "D4", "Stations to look at", bold=True)
    put(m, "F4", f'=COUNTIF(H{first}:H{end},"Look*")', NUM, bold=True, size=14)
    put(m, "D5", "Stations with no exits", bold=True)
    put(m, "F5", f'=COUNTIF(H{first}:H{end},"No exits*")', NUM, bold=True, size=14)
    head(m, 7, ["Station", "Line", "Went in", "Came out", "Together", "Usual", "Difference", "Flag"])
    line_of = dict(zip(stations["Station"], stations["Line"]))
    for i, n in enumerate(names):
        r = first + i
        total = lambda k: f"=SUMIFS({S[k]},{S['date']},$B$4,{S['station']},$A{r})"  # noqa: E731, B023
        cells(m, r, [n, line_of[n], total("in"), total("out"), f"=C{r}+D{r}", total("usual"), f"=E{r}-F{r}",
                     f'=IF(AND(C{r}>=300,D{r}<0.1*C{r}),"No exits counted",IF(ABS(G{r})>SUMIFS({S["allowed"]},{S["date"]},$B$4,{S["station"]},$A{r}),IF(G{r}>0,"Look: more than usual","Look: less than usual"),""))'], [None, None, NUM, NUM, NUM, NUM, "+#,##0;-#,##0;0", None])  # fmt: skip
    m.freeze_panes = f"A{first}"
    m.auto_filter.ref = f"A7:H{end}"
    m.conditional_formatting.add(f"A{first}:H{end}", FormulaRule(formula=[f'LEFT($H{first},4)="Look"'], fill=PatternFill("solid", bgColor=SOFT)))
    m.conditional_formatting.add(f"A{first}:H{end}", FormulaRule(formula=[f'LEFT($H{first},8)="No exits"'], font=Font(color="66718A")))

    # ---- month end
    e = wb.create_sheet("Month end", 3)
    on = dt.date.fromisoformat(finance["on"])
    title(e, "Month end", f"{on:%B %Y}, as seen on {on:%-d %B}", 34, 16, 16, 44)
    put(e, "A4", "Trips so far", bold=True)
    put(e, "B4", f'=SUMIFS({D["trips"]},{D["date"]},">="&DATE({on.year},{on.month},1),{D["date"]},"<="&DATE({on.year},{on.month},{on.day}))', NUM)
    n = len(finance["rest"])
    put(e, "A5", "Days to come", bold=True)
    put(e, "B5", f"=SUM(B12:B{11 + n})", NUM)
    put(e, "A6", "The month will close at", bold=True, size=12)
    put(e, "B6", "=B4+B5", NUM, bold=True, size=12)
    put(e, "A7", "Likely range (worst miss in the test)", bold=True)
    put(e, "B7", "=B6*(1-B9)", NUM)
    put(e, "C7", "=B6*(1+B9)", NUM)
    put(e, "A8", f"{on:%B} {on.year - 1}", bold=True)
    put(e, "B8", finance["last_year"], NUM, color="0000FF")
    put(e, "C8", "=B6/B8-1", PCT)
    put(e, "A9", "Worst miss in the test", bold=True)
    put(e, "B9", finance["worst_miss"], "0.0%", color="0000FF")
    put(e, "C9", f"{finance['months_tested']} past months, each guessed on the same day of the month. Half of the guesses missed by less than {finance['median_miss']:.1%}.", color="46536D")
    head(e, 11, ["Day to come", "Estimate", "Your view", "Why it differs from a usual day"])
    for i, x in enumerate(finance["rest"]):
        cells(e, 12 + i, [dt.date.fromisoformat(x["day"]), None, None, x["name"]], ["ddd d mmm", NUM, NUM, None])
        entry(e, f"C{12 + i}", None, NUM)
        put(e, f"E{12 + i}", x["trips"], NUM, color="0000FF")
        put(e, f"B{12 + i}", f'=IF(C{12 + i}="",E{12 + i},C{12 + i})', NUM)
    put(e, "E11", "From the model", bold=True)
    e.column_dimensions["E"].width = 16

    # ---- reconcile
    c = wb.create_sheet("Reconcile", 4)
    title(c, "Reconcile", "Two files that are published by different routes should agree", 16, 20, 16, 16, 14, 14)
    put(c, "A4", "Months that do not agree", bold=True)
    head(c, 6, ["Month", "Service", "Audited file", "Daily file", "Difference", "Result"])
    for i, row in enumerate(recon.itertuples(index=False), 7):
        cells(c, i, [*row, f"=C{i}-D{i}", f'=IF(E{i}=0,"Agrees","Look")'], ["mmm yyyy", None, NUM, NUM, "#,##0;-#,##0;0", None])
    end_c = 6 + len(recon)
    put(c, "D4", f'=COUNTIF(F7:F{end_c},"Look")', NUM, bold=True, size=14)
    c.conditional_formatting.add(f"F7:F{end_c}", CellIsRule(operator="equal", formula=['"Agrees"'], fill=PatternFill("solid", bgColor=GREEN)))
    c.conditional_formatting.add(f"F7:F{end_c}", CellIsRule(operator="equal", formula=['"Look"'], fill=PatternFill("solid", bgColor=SOFT)))
    t = end_c + 3
    put(c, f"A{t}", "The trap in the station file", bold=True, size=12)
    put(c, f"A{t + 1}", 'The file also holds rows named "A0: All Stations". Whoever adds up the whole column counts every trip three times.', color="46536D")
    head(c, t + 2, ["Year", "Sum of the column", "Real trips", "Times too high"])
    for i, row in enumerate(trap.itertuples(index=False), t + 3):
        cells(c, i, [row.Year, row.naive, row.trips, f"=B{i}/C{i}"], [None, NUM, NUM, "0.00"])
    c.freeze_panes = "A7"

    # ---- requests
    x = wb.create_sheet("Requests", 5)
    title(x, "Requests", "Highest score first: impact (1 to 5) times 10, plus up to 20 points for a close deadline", 8, 18, 52, 44, 13, 10, 10, 10, 15)
    put(x, "B4", "Today is", bold=True)
    entry(x, "C4", newest + dt.timedelta(days=1), "d mmm yyyy")
    head(x, 6, ["No.", "Team", "What they asked", "What we agreed to answer", "Due", "Impact", "Days left", "Score", "Status"])
    for i, (team, ask, agreed, due, impact, status) in enumerate(LOG, 7):
        cells(
            x, i, [i - 6, team, ask, agreed, newest + dt.timedelta(days=due), impact, f"=E{i}-$C$4", f"=F{i}*10+MAX(0,20-2*G{i})", status], [None, None, None, None, "d mmm yyyy", "0", "0", "0", None]
        )
        for col in "CD":
            x[f"{col}{i}"].alignment = Alignment(wrap_text=True, vertical="center")
        x.row_dimensions[i].height = 34
    status = DataValidation(type="list", formula1='"New,Clear,Working,Waiting,Answered"')
    impact = DataValidation(type="whole", operator="between", formula1="1", formula2="5", showErrorMessage=True, error="Impact goes from 1 to 5.")
    x.add_data_validation(status)
    x.add_data_validation(impact)
    status.add("I7:I60")
    impact.add("F7:F60")
    x.conditional_formatting.add("G7:G60", FormulaRule(formula=['AND($G7<>"",$G7<=3,$I7<>"Answered")'], fill=PatternFill("solid", bgColor=SOFT)))
    x.freeze_panes = "A7"

    for ws in wb.worksheets:
        ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    for ws, color in ((w, YELLOW), (m, YELLOW), (e, YELLOW), (c, YELLOW), (x, YELLOW)):
        ws.sheet_properties.tabColor = color
    wb.properties.creator, wb.properties.title = "Amrin Barata", "The morning desk"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    wrong = broken(OUT) if fill(OUT) else ["no formula was worked out"]
    if wrong:
        raise SystemExit(f"The workbook has errors in {wrong[:8]}")
    print(OUT.name, sum(1 for ws in wb for row in ws.iter_rows() for y in row if isinstance(y.value, str) and y.value.startswith("=")), "formulas, all worked out")


def broken(path) -> list[str]:
    """Cells that show an error, such as #REF!, after the calculation."""
    return [f"{ws.title}!{c.coordinate}" for ws in load_workbook(path, data_only=True) for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("#")]


if __name__ == "__main__":
    main()
