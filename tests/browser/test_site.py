"""Opens the site as a visitor would, on a desk and on a phone. SITE=https://… tests a public address instead of the local files."""

import functools
import http.server
import json
import os
import shutil
import threading
from pathlib import Path

import pytest

sync = pytest.importorskip("playwright.sync_api")
PUBLIC = Path(__file__).resolve().parents[2] / "site" / "public"
PAGES = ["", "today", "requests", "checks", "nusabi", "skills"]
SIZES = {"desk": (1400, 900), "phone": (390, 844)}


class Clean(http.server.SimpleHTTPRequestHandler):
    """Addresses without .html, as on the public site."""

    def translate_path(self, path):
        full = super().translate_path(path)
        return full + ".html" if not os.path.exists(full) and os.path.exists(full + ".html") else full

    def log_message(self, *a):
        pass


@pytest.fixture(scope="session")
def base():
    if os.environ.get("SITE"):
        yield os.environ["SITE"].rstrip("/")
        return
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Clean, directory=str(PUBLIC)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    chrome = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        pytest.skip("Chrome is needed")
    with sync.sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"])
        yield b
        b.close()


@pytest.fixture(params=SIZES)
def tab(request, browser):
    w, h = SIZES[request.param]
    page = browser.new_page(viewport={"width": w, "height": h})
    page.problems = []
    page.on("pageerror", lambda e: page.problems.append(str(e)))
    page.on("console", lambda m: page.problems.append(m.text) if m.type == "error" else None)
    yield page
    page.close()


@pytest.mark.parametrize("path", PAGES)
def test_a_page_opens_without_errors_and_never_scrolls_sideways(tab, base, path):
    assert tab.goto(f"{base}/{path}").status == 200
    tab.wait_for_load_state("networkidle")
    assert tab.locator("h1").count() == 1
    assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not tab.problems


def test_the_game_can_be_won(tab, base):
    tab.goto(base)
    for answer in ("check", "leave", "call", "leave", "check", "call"):
        now = tab.locator(".round:not([hidden])")
        now.locator(f"[data-choice={answer}]").click()
        assert now.locator(".you").inner_text() == "That was your answer too."
        now.locator(".next").click()
    assert tab.locator(".result").inner_text() == "Six of six."
    tab.locator(".again").click()
    assert tab.locator(".round:not([hidden]) h1").is_visible() and tab.locator(".trip .right").count() == 0


def test_a_wrong_answer_is_told_kindly_and_counted(tab, base):
    tab.goto(base)
    for _ in range(6):
        tab.locator(".round:not([hidden]) [data-choice=call]").click()
        tab.locator(".round:not([hidden]) .next").click()
    assert tab.locator(".result").inner_text() == "You got 2 of 6."


def test_every_page_of_the_dashboard_draws_its_charts(tab, base):
    tab.goto(f"{base}/report/")
    tab.wait_for_selector("[role=tab]", timeout=60000)
    for i in range(5):
        tab.locator("[role=tab]").nth(i).click()
        for _ in range(240):  # wait_for_function needs eval, and the site forbids it
            states = tab.evaluate("[...document.querySelectorAll('[data-status]')].map(v => v.dataset.status)")
            if len(states) > 1 and set(states) == {"ready"}:
                break
            tab.wait_for_timeout(250)
        else:
            raise AssertionError(f"page {i + 1}: {states}")
    assert not tab.problems


REPORT = json.loads((PUBLIC / "report" / "data" / "alarm.nusabi.json").read_text())["report"]
FILTERS = [(p["name"], v["id"]) for p in REPORT["pages"] for v in p["visuals"] if v["type"] == "slicer"]
WHOLE = """(id) => [...document.querySelectorAll(`[data-visual-id="${id}"] :is([role=option], [aria-haspopup=listbox])`)].filter((e) => {
    const r = e.getBoundingClientRect();
    return [r.top + 3, r.top + r.height / 2, r.bottom - 3].every((y) => e.contains(document.elementFromPoint(r.left + r.width / 2, y)));
}).map((e) => e.role ?? "button")"""


def press(page, target):
    """A press at its place on the screen. A click from a script would also reach what is cut off from view."""
    r = target.bounding_box()
    page.mouse.click(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)


@pytest.mark.parametrize("name, id", FILTERS)
def test_a_filter_of_the_dashboard_can_be_used_with_the_mouse_alone(tab, base, name, id):
    tab.goto(f"{base}/report/")
    tab.get_by_role("tab", name=name).click(timeout=60000)
    button, options = (tab.locator(f"[data-visual-id={id}] {x}") for x in ("[aria-haspopup=listbox]", "[role=option]"))
    button.wait_for(timeout=60000)
    button.evaluate("(b) => b.scrollIntoView({ block: 'center' })")
    before, place = button.inner_text(), button.bounding_box()
    press(tab, button)
    options.first.wait_for(timeout=10000)
    assert tab.evaluate(WHOLE, id).count("option") >= min(options.count(), 8), "options are cut off or covered"

    free = tab.locator(f"[data-visual-id={id}] [role=option][aria-selected=false]").first
    choice = free.inner_text().strip()
    press(tab, free)
    tab.locator(f"[data-visual-id={id}] [role=option][aria-selected=true]", has_text=choice).wait_for(timeout=10000)
    assert button.inner_text() != before
    assert button.bounding_box() == place and "button" in tab.evaluate(WHOLE, id), "the button moved, or the list covers it"

    tab.keyboard.press("Escape")
    press(tab, tab.locator(f"[data-visual-id={id}]").get_by_role("button", name="Clear selection"))
    tab.locator(f"[data-visual-id={id}] [aria-haspopup=listbox]", has_text="All").wait_for(timeout=10000)
    assert not tab.problems


def test_a_card_says_0_when_nothing_is_left(tab, base):
    """On 16 April 2024 no station of the Ampang line needed a look."""
    tab.goto(f"{base}/report/")
    tab.get_by_role("tab", name="Six mornings").click(timeout=60000)
    tab.locator("[data-visual-id=m_line] [aria-haspopup=listbox]").click(timeout=60000)
    press(tab, tab.locator("[data-visual-id=m_line] [role=option]", has_text="Ampang"))
    sync.expect(tab.locator("[data-visual-id=m_look]").locator(".truncate, .line-clamp-2").first).to_have_text("0", timeout=20000)
    assert not tab.problems


def test_the_editor_opens_from_a_link(browser, base):
    page = browser.new_page(viewport={"width": 1500, "height": 950})
    page.goto(f"{base}/report/?edit")
    page.get_by_text("Visualizations").first.wait_for(timeout=60000)
    page.close()
