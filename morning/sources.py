"""The open files, where they live, and a polite way to fetch them.

All data comes from data.gov.my, the open data portal of the Malaysian government, under CC BY 4.0.
Years that are over do not change, so they are fetched once. This year's files are fetched every morning.
"""

import datetime as dt
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE, DATA, SQL, SITE = ROOT / "cache", ROOT / "data", ROOT / "sql", ROOT / "site" / "public"
BASE = "https://storage.data.gov.my/transportation/"
INTERCITY = {"ets": 2020, "intercity": 2020, "komuter_utara": 2020, "shuttle_tebrau": 2022, "komuter": 2023}
FIRST_RAIL_YEAR = 2023


def files(year: int | None = None) -> dict[Path, str]:
    year = year or dt.date.today().year
    out = {CACHE / "headline.csv": BASE + "ridership_headline.csv", CACHE / "ktmb" / "daily.csv": BASE + "ktmb/ridership_ktmb_daily.csv"}
    for y in range(FIRST_RAIL_YEAR, year + 1):
        out[CACHE / "od" / f"rapidrail_{y}.parquet"] = f"{BASE}rail/rapidrail_{y}_daily.parquet"
    for service, first in INTERCITY.items():
        for y in range(first, year + 1):
            out[CACHE / "ktmb" / f"{service}_{y}.parquet"] = f"{BASE}ktmb/{service}_{y}.parquet"
    return out


def is_final(path: Path, today: dt.date) -> bool:
    """A file of a year that ended more than a month ago."""
    tail = path.stem[-4:]
    return tail.isdigit() and today >= dt.date(int(tail) + 1, 2, 1)


def fetch(url: str, tries: int = 4) -> bytes | None:
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "cause-for-alarm (portfolio)"}), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except OSError:
            pass
        time.sleep(3 * 2**attempt)
    raise SystemExit(f"Could not fetch {url}. Nothing was published; the last good morning stays online.")


def download(today: dt.date | None = None) -> int:
    today = today or dt.date.today()
    fetched = 0
    for path, url in files(today.year).items():
        if path.exists() and is_final(path, today):
            continue
        body = fetch(url)
        if body is None:
            continue  # in the first days of January the file of the new year does not exist yet
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        fetched += 1
    return fetched


if __name__ == "__main__":
    print(download(), "files fetched")
