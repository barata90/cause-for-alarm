"""The whole morning, in order. This is what the job on GitHub runs.

    python -m morning.run               fetch the open data, check it, write everything that people see
    python -m morning.run --offline     the same, with the files that are already in cache/

If a check that protects the numbers fails, it stops here and nothing is written. MORNING_UNTIL=2026-11-30 rehearses an old day.
"""

import time

import nusabi.report
import pages.build
import powerbi.build
import reports.weekly
import reports.workbook

from . import build


def main() -> None:
    steps = [
        ("Data and checks", build.main),
        ("Dashboard in NusaBI", lambda: nusabi.report.write(nusabi.report.Report())),
        ("Power BI project", powerbi.build.main),
        ("Excel workbook", reports.workbook.main),
        ("Weekly report", reports.weekly.main),
        ("Pages", pages.build.main),
    ]
    for name, step in steps:
        start = time.time()
        step()
        print(f"  {name}: {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
