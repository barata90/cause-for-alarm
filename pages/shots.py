"""Pictures of the live dashboard for the site, and the card for shared links. Needs Chrome and a running local server.

python -m http.server 8123 --directory site/public      in another terminal
python -m pages.shots
"""

import io
import os
import shutil
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

from morning.sources import SITE

CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
BASE = next((a for a in sys.argv[1:] if a.startswith("http")), "http://127.0.0.1:8123")


def save(png: bytes, name: str, size=None) -> None:
    img = Image.open(io.BytesIO(png)).convert("RGB")
    if size:
        img = img.resize(size, Image.LANCZOS)
    img.save(SITE / "img" / name, quality=86, method=6) if name.endswith(".webp") else img.save(SITE / "img" / name)
    print(name, img.size, (SITE / "img" / name).stat().st_size // 1024, "KB")


def main():
    (SITE / "img").mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        big = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        big.goto(f"{BASE}/report/")
        big.wait_for_selector("[data-testid='visual-lines'] [data-chart-ready=true]", state="attached", timeout=60000)
        big.wait_for_timeout(1500)
        save(big.screenshot(), "nusabi-today.webp")
        for tab, visual, name in (("Six mornings", "lines", "nusabi-lines.webp"), ("Four years", "calendar", "nusabi-calendar.webp")):
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(f"{BASE}/report/")
            page.wait_for_selector("[role=tab]", timeout=60000)
            page.get_by_role("tab", name=tab).click()
            box = page.wait_for_selector(f"[data-testid='visual-{visual}'] [data-chart-ready=true]", state="attached", timeout=60000)
            page.wait_for_timeout(1200)
            box.evaluate("el => { const s = el.closest('.reader-frame') ?? el; window.scrollTo(0, s.getBoundingClientRect().top + scrollY - 40); }")
            page.wait_for_timeout(500)
            save(page.screenshot(), name)
        editor = browser.new_page(viewport={"width": 1600, "height": 1000})
        editor.goto(f"{BASE}/report/?edit")
        editor.get_by_role("tab", name="Four years").or_(editor.get_by_role("button", name="Four years")).first.click(timeout=60000)
        editor.wait_for_selector("[data-testid='visual-calendar'] [data-chart-ready=true]", state="attached", timeout=60000)
        editor.locator("[data-testid='visual-calendar'] h3").first.click()
        editor.wait_for_timeout(1500)
        save(editor.screenshot(), "nusabi-editor.webp")
        card = browser.new_page(viewport={"width": 1200, "height": 630})
        card.goto(BASE)
        card.wait_for_timeout(900)
        save(card.screenshot(), "card.png")
        browser.close()


if __name__ == "__main__":
    main()
