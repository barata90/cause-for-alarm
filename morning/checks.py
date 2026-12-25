"""The data checks. Each is one SQL file that returns the rows that are wrong, so no rows means a pass.

python -m morning.checks
"""

import os
import re

import duckdb

from .sources import SQL


def header(text: str) -> dict[str, str]:
    return dict(re.findall(r"^-- (\w+): (.+)$", text, re.M))


def run(con: duckdb.DuckDBPyConnection) -> list[dict]:
    out = []
    for path in sorted((SQL / "checks").glob("*.sql")):
        text = path.read_text()
        rows = con.sql(text).df()
        out.append({"id": path.stem, **header(text), "file": f"sql/checks/{path.name}", "found": len(rows), "rows": rows, "sql": text})
    return out


def stop_if_broken(results: list[dict]) -> None:
    rehearsal = bool(os.environ.get("MORNING_UNTIL"))  # an old day on purpose is not a late file
    broken = [r for r in results if r["level"] == "stop" and r["found"] and not (rehearsal and r["id"] == "01_fresh")]
    if broken:
        for r in broken:
            print(f"STOP  {r['name']}: {r['found']} rows\n{r['rows'].head().to_string()}")
        raise SystemExit("Nothing was published. The last good morning stays online.")


if __name__ == "__main__":
    from .warehouse import connect

    for r in run(connect()):
        print(f"{'pass' if not r['found'] else r['level']:5s} {r['found']:6d}  {r['name']}")
        if r["found"]:
            print(r["rows"].head(6).to_string())
