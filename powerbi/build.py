"""The same dashboard as a Power BI project: a semantic model in TMDL and a report in PBIR, plain text that Git can compare.

Tables, relationships, measures and pages come from nusabi/report.py, so the Power BI file and the NusaBI file cannot drift apart.
The model reads the Parquet files that the site publishes. Open `Cause for Alarm.pbip` in Power BI Desktop and press Refresh.

    python -m powerbi.build
"""

import hashlib
import json
import shutil
import uuid
from pathlib import Path

import pyarrow.parquet as pq

from morning.sources import SITE
from nusabi.report import Report, arrow

HERE = Path(__file__).parent
NAME = "Cause for Alarm"
DATA = "https://cause-for-alarm.vercel.app/bi/"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
TYPES = {"integer": "int64", "decimal": "double", "text": "string", "boolean": "boolean", "date": "dateTime"}
BLUE, GREY, INK, RED = "#23709C", "#B9C4CE", "#16223C", "#D3202F"


def guid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"cause-for-alarm/{name}"))


def short(name: str) -> str:
    return hashlib.sha1(name.encode()).hexdigest()[:20]


def slug(name: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in name.lower())


# ---------------------------------------------------------------- the model, in TMDL


def quoted(name: str) -> str:
    return name if name.isalnum() else "'" + name.replace("'", "''") + "'"


def format_string(f: dict) -> str:
    decimals = f.get("decimals", 0)
    number = "#,0" + ("." + "0" * decimals if decimals else "")
    if f["kind"] == "percent":
        return "0" + ("." + "0" * decimals if decimals else "") + "%"
    if f["kind"] == "currency":
        if f.get("compact"):
            return '"QAR "#,0.0,,," billion"'
        return {"QAR": '"QAR "', "GBP": '"£"', "USD": '"$"'}[f["currency"]] + number
    return number


def described(text: str, indent: str) -> str:
    return f"{indent}/// {text.strip()}\n" if text.strip() else ""


def table_tmdl(r: Report, meta: dict) -> str:
    name = meta["name"]
    hidden, sort = set(meta.get("hiddenColumns", ())), meta.get("sortBy", {})
    out = [f"table {quoted(name)}\n\tlineageTag: {guid('table/' + name)}\n"]
    if meta.get("dateTable"):
        out[0] += "\tdataCategory: Time\n"
    for m in r.measures:
        if m["tableId"] == meta["id"]:
            pattern = format_string(m["format"]).replace('"', '""')
            out.append(f'{described(m["description"], chr(9))}\tmeasure {quoted(m["name"])} = {m["expression"]}\n\t\tformatString: "{pattern}"\n\t\tlineageTag: {guid("measure/" + m["id"])}\n')
    for c in meta["columns"]:
        lines = [f"\tcolumn {quoted(c['name'])}", f"\t\tdataType: {TYPES[c['dataType']]}"]
        if c["name"] in hidden:
            lines.append("\t\tisHidden")
        if meta.get("dateTable", {}).get("column") == c["name"]:
            lines.append("\t\tisKey")
        if c["dataType"] == "date":
            lines.append("\t\tformatString: d mmm yyyy")
        if c["dataType"] == "integer":
            lines.append("\t\tformatString: 0")
        lines += [f"\t\tlineageTag: {guid(f'column/{name}/{c["name"]}')}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c['name']}"]
        if c["name"] in sort:
            lines.append(f"\t\tsortByColumn: {quoted(sort[c['name']])}")
        out.append("\n".join(lines) + "\n")
    out.append(
        f"\tpartition {quoted(name)} = m\n\t\tmode: import\n\t\tsource =\n"
        f'\t\t\t\tlet\n\t\t\t\t    Source = Parquet.Document(Web.Contents(DataFolder, [RelativePath = "{slug(name)}.parquet"]))\n\t\t\t\tin\n\t\t\t\t    Source\n'
    )
    return "\n".join(out)


def write_model(r: Report, folder: Path) -> None:
    d = folder / "definition"
    (d / "tables").mkdir(parents=True)
    names = {t["id"]: t["name"] for t in r.tables()}
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1604\n")
    (d / "model.tmdl").write_text(
        "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\tsourceQueryCulture: en-US\n\n"
        "annotation __PBI_TimeIntelligenceEnabled = 0\n\n" + "".join(f"ref table {quoted(n)}\n" for n in names.values())
    )
    (d / "expressions.tmdl").write_text(
        "/// Where the Parquet files are. For a private copy, point this at your own folder.\n"
        f'expression DataFolder = "{DATA}" meta [IsParameterQuery = true, IsParameterQueryRequired = true, Type = "Text"]\n\tlineageTag: {guid("expression/DataFolder")}\n'
    )
    (d / "relationships.tmdl").write_text(
        "\n".join(
            f"relationship {guid('relationship/' + x['id'])}\n\tfromColumn: {quoted(names[x['fromTableId']])}.{quoted(x['fromColumn'])}\n\ttoColumn: {quoted(names[x['toTableId']])}.{quoted(x['toColumn'])}\n"
            for x in r.relationships()
        )
    )
    for t in r.tables():
        (d / "tables" / f"{t['name']}.tmdl").write_text(table_tmdl(r, t))
    write_json(folder / "definition.pbism", {"$schema": SCHEMA + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
    platform(folder, "SemanticModel")


# ---------------------------------------------------------------- the report, in PBIR


def write_json(path: Path, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n")


def platform(folder: Path, kind: str) -> None:
    write_json(
        folder / ".platform",
        {
            "$schema": SCHEMA + "gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": kind, "displayName": NAME, "description": "Which number needs a call this morning?"},
            "config": {"version": "2.0", "logicalId": guid("platform/" + kind)},
        },
    )


def lit(value) -> dict:
    if isinstance(value, bool):
        text = str(value).lower()
    elif isinstance(value, int | float):
        text = f"{value}D"
    else:
        text = "'" + value.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": text}}}


def color(value: str) -> dict:
    return {"solid": {"color": lit(value)}}


def props(selector: dict | None = None, **properties) -> dict:
    out = {"properties": {k: v if isinstance(v, dict | list) else lit(v) for k, v in properties.items()}}
    return out | ({"selector": selector} if selector else {})


class Pages:
    def __init__(self, r: Report):
        self.names = {t["id"]: t["name"] for t in r.tables()}
        self.measures = {m["id"]: (self.names[m["tableId"]], m["name"]) for m in r.measures}
        self.types = {(t["id"], c["name"]): c["dataType"] for t in r.tables() for c in t["columns"]}
        self.pages = r.pages

    def field(self, f: dict) -> tuple[dict, str]:
        if f["kind"] == "aggregate":
            here = {"Column": {"Expression": {"SourceRef": {"Entity": self.names[f["tableId"]]}}, "Property": f["column"]}}
            return {"Aggregation": {"Expression": here, "Function": 1}}, f"Average({self.names[f['tableId']]}.{f['column']})"
        entity, name = self.measures[f["measureId"]] if f["kind"] == "measure" else (self.names[f["tableId"]], f["column"])
        kind = "Measure" if f["kind"] == "measure" else "Column"
        return {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}}, f"{entity}.{name}"

    def role(self, fields: list[dict]) -> dict:
        shown = []
        for i, f in enumerate(fields):
            field, ref = self.field(f)
            shown.append({"field": field, "queryRef": ref, "nativeQueryRef": ref.split(".", 1)[1]} | ({"active": True} if i == 0 and f["kind"] == "column" else {}))
        return {"projections": shown}

    def filter(self, card: dict) -> dict:
        table, column = card["field"]["tableId"], card["field"]["column"]
        entity, rule = self.names[table], card["filter"]
        here = {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": column}}

        def literal(v) -> dict:
            if self.types[table, column] == "integer":
                return {"Literal": {"Value": f"{v}L"}}
            return lit(v)["expr"]

        if rule["kind"] == "basic":
            kind, where = "Categorical", {"In": {"Expressions": [here], "Values": [[literal(v)] for v in rule["values"]]}}
        else:
            low = {"Comparison": {"ComparisonKind": 2, "Left": here, "Right": {"Literal": {"Value": f"datetime'{rule['min']}T00:00:00'"}}}}
            kind, where = "Advanced", low
        return {
            "name": short(f"filter/{card['id']}"),
            "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
            "type": kind,
            "filter": {"Version": 2, "From": [{"Name": "t", "Entity": entity, "Type": 0}], "Where": [{"Condition": where}]},
            "howCreated": "User",
            "isHiddenInViewMode": True,
            "isLockedInViewMode": True,
        }

    def chart(self, v: dict) -> dict:
        """One visual of the NusaBI report as the closest visual that Power BI has."""
        f, o, kind = v["fields"], v["options"], v["type"]
        plain = {"showAxisTitle": lit(False), "labelColor": color("#4A4A4A")}
        axes = {"categoryAxis": [props(**plain)], "valueAxis": [props(**plain, gridlineColor=color("#E3E3E3"))]}
        labels = {"labels": [props(show=bool(o.get("dataLabels")))]}
        if kind == "text":
            runs = [("heading", "18pt", "bold"), ("body", "11pt", "normal")]
            paragraphs = [{"textRuns": [{"value": o["text"][k], "textStyle": {"fontSize": size, "fontWeight": weight, "color": INK}}]} for k, size, weight in runs]
            return {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]}}
        if kind in ("card", "kpi"):
            objects = {
                "value": [props({"id": "default"}, fontSize=26, fontColor=color(INK), horizontalAlignment="left")],
                "label": [props({"id": "default"}, show=False)],
                "outline": [props({"id": "default"}, show=False)],
            }
            return {"visualType": "cardVisual", "query": {"queryState": {"Data": self.role(f["values"])}}, "objects": objects}
        if kind == "slicer":
            objects = {"data": [props(mode="Dropdown")], "selection": [props(singleSelect=True)], "header": [props(show=False)]}
            return {"visualType": "slicer", "query": {"queryState": {"Values": self.role(f["field"])}}, "objects": objects}
        if kind == "table":
            return {
                "visualType": "tableEx",
                "query": {"queryState": {"Values": self.role(f["columns"] + f["values"])}},
                "objects": {"total": [props(totals=False)]},
            }
        if kind == "matrix":
            return {"visualType": "pivotTable", "query": {"queryState": {"Rows": self.role(f["rows"]), "Values": self.role(f["values"])}}, "objects": {}}
        if kind == "heatmap":
            field, ref = self.field(f["values"][0])
            ends = {
                "min": {"color": {"Literal": {"Value": "'#EAF2F7'"}}},
                "max": {"color": {"Literal": {"Value": f"'{BLUE}'"}}},
                "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'noColor'"}}},
            }
            fill = {"solid": {"color": {"expr": {"FillRule": {"Input": field, "FillRule": {"linearGradient2": ends}}}}}}
            shade = props({"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": ref}, backColor=fill)
            state = {"Rows": self.role(f["rows"]), "Columns": self.role(f["columns"]), "Values": self.role(f["values"])}
            return {
                "visualType": "pivotTable",
                "query": {"queryState": state},
                "objects": {"values": [shade], "subTotals": [props(rowSubtotals=False, columnSubtotals=False)]},
            }
        if kind == "scatter":
            state = {"Category": self.role(f["details"]), "Series": self.role(f["legend"]), "X": self.role(f["x"]), "Y": self.role(f["y"])}
            return {"visualType": "scatterChart", "query": {"queryState": state}, "objects": {"legend": [props(show=True, position="Top")]}}

        # Power BI has no line map and no calendar. The map becomes one row per station with people in and out side by side,
        # the calendar becomes columns by day. This is the reason why both exist in NusaBI.
        as_bars = {"lines": ("clusteredColumnChart", "details"), "calendar": ("clusteredColumnChart", "when")}
        name, category = as_bars.get(kind) or ({"bar": "clusteredBarChart", "column": "clusteredColumnChart", "line": "lineChart"}[kind], "axis")
        state = {"Category": self.role(f[category]), "Y": self.role(f["values"] + (f.get("y", []) if kind == "lines" else []))}
        if f.get("legend") and kind not in ("calendar", "lines"):
            state["Series"] = self.role(f["legend"])
        by_value = o.get("sort", "").startswith("value")
        field, _ = self.field(f["values"][0] if by_value else f[category][0])
        down = o.get("sort") == "valueDesc"
        query = {
            "queryState": state,
            "sortDefinition": {"sort": [{"field": field, "direction": "Descending" if down else "Ascending"}], "isDefaultSort": False},
        }
        objects = axes | labels | {"legend": [props(show=bool(f.get("legend")) and kind != "calendar" or len(f["values"]) > 1 or kind == "lines", position="Top")]}
        if o.get("highlight") and not f.get("legend") and kind != "line":
            category_field, _ = self.field(f[category][0])
            objects["dataPoint"] = [props(fill=color(GREY))] + [
                props({"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": category_field, "Right": lit(h)["expr"]}}}]}, fill=color(BLUE)) for h in o["highlight"]
            ]
        if o.get("reference"):
            objects["y1AxisReferenceLine"] = [props({"id": "1"}, show=True, displayName=o["reference"]["label"], value=o["reference"]["value"], lineColor=color(INK), style="solid")]
        if "axisMin" in o:
            objects["valueAxis"][0]["properties"]["start"] = lit(o["axisMin"])
        return {"visualType": name, "query": query, "objects": objects}

    def visual(self, page: str, v: dict, order: int) -> dict:
        box, o = v["layout"], v["options"]
        body = self.chart(v)
        container = {"background": [props(show=False)], "border": [props(show=False)]}
        if v["type"] != "text":
            title = v.get("title", "")
            container["title"] = [props(show=True, text=title, fontSize=12, fontColor=color(INK), bold=True)]
            if o.get("subtitle"):
                container["subTitle"] = [props(show=True, text=o["subtitle"], fontSize=10, fontColor=color("#5A5A5A"))]
            container["general"] = [props(altText=". ".join(x for x in (title, o.get("subtitle", "")) if x))]
        out = {
            "$schema": SCHEMA + "item/report/definition/visualContainer/2.5.0/schema.json",
            "name": short(f"{page}/{v['id']}"),
            "position": {
                "x": box["x"] * 59 + 12,
                "y": box["y"] * 34 + 8,
                "z": order * 1000,
                "width": box["w"] * 59 - 12,
                "height": box["h"] * 34 - 12,
                "tabOrder": order * 1000,
            },
            "visual": body | {"visualContainerObjects": container, "drillFilterOtherVisuals": True},
        }
        if v.get("filters"):
            out["filterConfig"] = {"filters": [self.filter(c) for c in v["filters"]]}
        return out


def write_report(r: Report, folder: Path) -> None:
    d, book = folder / "definition", Pages(r)
    at = {"visual": "1.8.95", "report": "2.0.95", "page": "1.3.95"}
    write_json(
        folder / "definition.pbir",
        {
            "$schema": SCHEMA + "item/report/definitionProperties/1.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../Cause for Alarm.SemanticModel"}},
        },
    )
    platform(folder, "Report")
    write_json(d / "version.json", {"$schema": SCHEMA + "item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    write_json(
        d / "report.json",
        {
            "$schema": SCHEMA + "item/report/definition/report/3.0.0/schema.json",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": at, "type": "SharedResources"},
                "customTheme": {"name": "platform.json", "reportVersionAtImport": at, "type": "RegisteredResources"},
            },
            "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "platform.json", "path": "platform.json", "type": "CustomTheme"}]}],
            "settings": {
                "useStylableVisualContainerHeader": True,
                "exportDataMode": "AllowSummarized",
                "defaultDrillFilterOtherVisuals": True,
                "useEnhancedTooltips": True,
            },
        },
    )
    ink = {"fontFace": "Segoe UI", "color": INK}
    write_json(
        folder / "StaticResources" / "RegisteredResources" / "platform.json",
        {
            "name": "Platform",
            "dataColors": [BLUE, "#CF7A00", "#7A5BD0", "#12A37A", "#A0562A", "#C2478F", "#6F7F1C", "#4A9CC9"],
            "background": "#FFFFFF",
            "foreground": INK,
            "tableAccent": BLUE,
            "good": "#12A37A",
            "neutral": GREY,
            "bad": RED,
            "textClasses": {
                "title": ink | {"fontSize": 12},
                "label": ink | {"fontSize": 10},
                "callout": ink | {"fontFace": "Segoe UI Semibold", "fontSize": 26},
            },
        },
    )
    order = [short(p["id"]) for p in book.pages]
    write_json(
        d / "pages" / "pages.json",
        {"$schema": SCHEMA + "item/report/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": order, "activePageName": order[0]},
    )
    for p in book.pages:
        here = d / "pages" / short(p["id"])
        height = max(v["layout"]["y"] + v["layout"]["h"] for v in p["visuals"]) * 34 + 16
        write_json(
            here / "page.json",
            {
                "$schema": SCHEMA + "item/report/definition/page/2.0.0/schema.json",
                "name": short(p["id"]),
                "displayName": p["name"],
                "displayOption": "FitToWidth",
                "height": height,
                "width": 1440,
            },
        )
        for i, v in enumerate(p["visuals"]):
            write_json(here / "visuals" / short(f"{p['id']}/{v['id']}") / "visual.json", book.visual(p["id"], v, i))


def write(r: Report) -> None:
    for name in ("Cause for Alarm.SemanticModel", "Cause for Alarm.Report"):
        shutil.rmtree(HERE / name, ignore_errors=True)
    write_model(r, HERE / "Cause for Alarm.SemanticModel")
    write_report(r, HERE / "Cause for Alarm.Report")
    write_json(
        HERE / "Cause for Alarm.pbip",
        {
            "$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "Cause for Alarm.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )


def publish_tables(r: Report) -> None:
    out = SITE / "bi"
    out.mkdir(parents=True, exist_ok=True)
    for id_, frame in r.frames.items():
        pq.write_table(arrow(frame), out / f"{slug(r.names[id_])}.parquet", compression="snappy")


def main() -> None:
    report = Report()
    write(report)
    publish_tables(report)


if __name__ == "__main__":
    main()
