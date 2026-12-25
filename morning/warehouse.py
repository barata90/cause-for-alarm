"""Runs the SQL files in order on DuckDB. About ten seconds for 25 million rows on a laptop."""

import os
import time

import duckdb

from .sources import CACHE, DATA, SQL, files


def connect(year: int | None = None, quiet: bool = True, until: str | None = None) -> duckdb.DuckDBPyConnection:
    until = until or os.environ.get("MORNING_UNTIL")
    con = duckdb.connect()
    have = [p for p in files(year) if p.exists()]
    pick = lambda folder: [str(p) for p in have if p.parent.name == folder and p.suffix == ".parquet"]  # noqa: E731
    names = {
        "rail_files": pick("od"),
        "hour_files": pick("ktmb"),
        "headline_file": str(CACHE / "headline.csv"),
        "intercity_file": str(CACHE / "ktmb" / "daily.csv"),
        "calendar_file": str(DATA / "calendar.csv"),
    }
    for name, value in names.items():
        con.execute(f"set variable {name} = {value!r}")
    for path in sorted(SQL.glob("*.sql")):
        start = time.time()
        con.execute(path.read_text())
        if until and path.name.startswith("10_"):  # to work out an old answer again with the data of that day
            for table in ("raw_station_pairs", "raw_services", "raw_intercity", "raw_intercity_hours"):
                con.execute(f"delete from {table} where {'date' if table == 'raw_services' else 'day'} > date '{until}'")
        if not quiet:
            print(f"{path.name:24s}{time.time() - start:5.1f} s")
    return con


if __name__ == "__main__":
    connect(quiet=False)
