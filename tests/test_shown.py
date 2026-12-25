"""What people see, against the data behind it: the pages, the dashboard, Power BI, Excel and the documents."""

import functools
import json
import re
import urllib.request
from html import unescape
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from openpyxl import load_workbook

from morning.sources import DATA, ROOT, SITE, SQL
from reports.request_log import LOG, ordered
from reports.workbook import broken

PAGES = ["index", "today", "requests", "checks", "nusabi", "skills"]
MODEL = ROOT / "powerbi" / "Cause for Alarm.SemanticModel"
REPORT = ROOT / "powerbi" / "Cause for Alarm.Report"


def load(name):
    return json.loads((DATA / f"{name}.json").read_text())


def words(name):
    html = (SITE / f"{name}.html").read_text()
    return re.sub(r"\s+", " ", unescape(re.sub(r"<(script|style|svg).*?</\1>|<[^>]+>", " ", html, flags=re.S)))


# ---- the pages


def test_the_big_claims_of_the_first_page():
    f, text = load("story")["facts"], words("index")
    days = [d for d in load("story")["days"] if d["compared"]]
    usual, mine = sum(d["rings"] for d in days), sum(d["mine"] for d in days)
    assert (usual, mine, len(days)) == (333, 43, f["my_days"])
    for claim in (f"{f['blind_in']:,}", f"rings {usual} times", f"Mine rings {mine} times", "5,627 people walked into this station", "Nobody came out"):
        assert claim in text, claim
    assert f["blind_out"] == 0 and f["blind_stations"] == 32


def test_the_plain_sum_is_exactly_three_times_the_truth():
    f = load("story")["facts"]
    assert f["naive_2026"] == 3 * f["true_2026"]
    assert f"{f['naive_2026']:,}" in (SITE / "checks.html").read_text()


def test_each_of_the_six_mornings_has_one_answer_and_three_choices():
    html = (SITE / "index.html").read_text()
    assert re.findall(r'class="round" data-answer="(\w+)"', html) == ["check", "leave", "call", "leave", "check", "call"]
    assert html.count("data-choice=") == 18


def test_no_link_on_the_site_is_dead():
    ids = {p: set(re.findall(r'id="([^"]+)"', (SITE / f"{p}.html").read_text())) for p in PAGES}
    for p in PAGES:
        for href in re.findall(r'(?:href|src)="([^"]+)"', (SITE / f"{p}.html").read_text()):
            if href.startswith("https://github.com/barata90/cause-for-alarm/blob/main/"):
                assert (ROOT / href.split("/blob/main/")[1]).exists(), href
            elif href.startswith("/"):
                path, _, anchor = href[1:].split("?")[0].partition("#")
                if path in ("", *PAGES[1:]):
                    assert not anchor or anchor in ids[path or "index"], href
                else:
                    assert (SITE / path).exists(), href
            elif href.startswith("#"):
                assert href[1:] in ids[p], href


def test_the_words_stay_plain():
    for p in PAGES:
        text = words(p)
        assert "—" not in text and " – " not in text, p
        assert not re.search(r"\b(leverag|seamless|robust|cutting-edge|delve|unlock|holistic|state-of-the-art)", text, re.I), p


# ---- the request log


def test_the_order_of_the_requests_is_the_same_on_the_page_and_in_excel():
    ws = load_workbook(SITE / "files" / "morning-desk.xlsx", data_only=True)["Requests"]
    rows = [(ws.cell(r, 8).value, ws.cell(r, 2).value) for r in range(7, 7 + len(LOG))]
    assert rows == [(s, t) for s, t, *_ in ordered()] == sorted(rows, reverse=True)
    assert [(int(s), t) for s, t in re.findall(r"<td class=\"n\" style=\"text-align:left\"><b>(\d+)</b></td><td><b>([^<]+)</b>", (SITE / "requests.html").read_text())] == rows


# ---- Excel


def test_the_workbook_has_no_errors_and_agrees_with_the_script():
    path = SITE / "files" / "morning-desk.xlsx"
    assert not broken(path)
    book, today, closing = load_workbook(path, data_only=True), load("today"), load("closing")
    assert book["One morning"]["F4"].value == len(today["alarms"])
    assert abs(book["Month end"]["B6"].value - closing["closing"]) <= 1
    assert book["Reconcile"]["D4"].value == 0
    formulas = load_workbook(path)
    assert sum(1 for ws in formulas for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")) > 1000


# ---- the dashboard and Power BI


def tmdl():
    return {p.stem: p.read_text() for p in (MODEL / "definition" / "tables").glob("*.tmdl")}


def names(text, kind):
    return {n.strip("'").replace("''", "'") for n in re.findall(rf"^\t{kind} ('(?:[^']|'')+'|\S+)", text, flags=re.M)}


def test_nusabi_and_power_bi_share_every_formula():
    model = json.loads((SITE / "report" / "data" / "alarm.nusabi.json").read_text())["model"]
    text = "\n".join(tmdl().values())
    assert len(model["measures"]) == 21 and len(model["tables"]) == 7
    for m in model["measures"]:
        assert f"= {m['expression']}\n" in text, m["name"]


def test_no_measure_has_the_name_of_a_column():
    taken = [n.lower() for t in tmdl().values() for n in names(t, "column")]
    measures = [n.lower() for t in tmdl().values() for n in names(t, "measure")]
    assert len(set(measures)) == len(measures) and not set(measures) & set(taken)


def test_power_bi_reads_columns_that_exist():
    for table, text in tmdl().items():
        assert names(text, "column") == set(pq.read_schema(SITE / "bi" / f"{table.lower()}.parquet").names), table


def test_power_bi_visuals_use_known_fields_and_do_not_overlap():
    known = {f"{t}.{n}" for t, text in tmdl().items() for kind in ("column", "measure") for n in names(text, kind)}
    used = {q for p in REPORT.rglob("visual.json") for q in re.findall(r'"queryRef": "([^"]+)"', p.read_text())}
    plain = {re.sub(r"^\w+\((.+)\)$", r"\1", q) for q in used}  # Average(Network.Trip count) is about Network.Trip count
    assert len(used) > 20 and plain <= known, plain - known
    for page in (REPORT / "definition" / "pages").iterdir():
        if page.is_dir():
            boxes = [json.loads(p.read_text())["position"] for p in page.rglob("visual.json")]
            size = json.loads((page / "page.json").read_text())
            for i, a in enumerate(boxes):
                assert a["x"] + a["width"] <= size["width"] and a["y"] + a["height"] <= size["height"]
                for b in boxes[i + 1 :]:
                    assert a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"] or a["y"] + a["height"] <= b["y"] or b["y"] + b["height"] <= a["y"]


@pytest.mark.online
def test_power_bi_files_match_the_schemas_of_microsoft():
    from jsonschema import Draft7Validator
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT7

    @functools.cache
    def fetch(url):
        with urllib.request.urlopen(url.split("#")[0], timeout=60) as answer:
            return json.loads(answer.read().decode("utf-8-sig"))

    registry = Registry(retrieve=lambda uri: Resource.from_contents(fetch(uri), default_specification=DRAFT7))
    validators, checked = {}, 0
    for path in [p for p in Path(ROOT / "powerbi").rglob("*") if p.suffix in (".json", ".pbir", ".pbism", ".pbip") or p.name == ".platform"]:
        content = json.loads(path.read_text())
        if "$schema" in content:
            validator = validators.setdefault(content["$schema"], Draft7Validator({"$ref": content["$schema"]}, registry=registry))
            assert not [f"{path}: {e.message[:200]}" for e in validator.iter_errors(content)]
            checked += 1
    assert checked > 25


# ---- the documents


def test_every_check_says_what_it_is_for():
    listed = load("checks")
    assert len(listed) == len(list((SQL / "checks").glob("*.sql"))) == 11
    assert all(c["why"] and c["owner"] and c["level"] in ("stop", "warn") for c in listed)


def test_links_in_the_documents_lead_somewhere():
    for doc in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
        for target in re.findall(r"\]\((?!https?://)([^)#]+)", doc.read_text()):
            assert (doc.parent / target).exists(), f"{doc.name}: {target}"


def test_the_calendar_has_a_source_for_each_line():
    rows = (DATA / "calendar.csv").read_text().splitlines()[1:]
    assert len(rows) == len({r[:10] for r in rows}) and all(r.split(",")[-1].strip('" ') for r in rows)
    assert any(r.startswith("2027") for r in rows)
