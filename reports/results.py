"""Puts the results of all formulas into the workbook, so that a preview shows numbers before anybody opens Excel.

openpyxl writes formulas without results. LibreOffice works them out on a copy, and only the results come back into the file.
"""

import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import date, datetime
from html import escape
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils.datetime import to_excel

FORMULA = re.compile(r'<c r="([A-Z]+\d+)"((?: s="\d+")?)(?: t="\w+")?><f>(.*?)</f>(?:<v>[^<]*</v>|<v ?/>)</c>', re.S)


def cell(name: str, style: str, formula: str, value) -> str:
    kind, text = "", ""
    if isinstance(value, bool):
        kind, text = ' t="b"', str(int(value))
    elif isinstance(value, (date, datetime)):
        text = repr(to_excel(value))
    elif isinstance(value, str):
        kind, text = f' t="{"e" if value.startswith("#") else "str"}"', escape(value, quote=False)
    elif value is not None:
        text = repr(value)
    return f'<c r="{name}"{style}{kind}><f>{formula}</f><v>{text}</v></c>'


def fill(path: Path) -> int:
    """Returns the number of formulas that have a result."""
    office = shutil.which("soffice")
    if not office:
        raise SystemExit("LibreOffice is needed to work out the formulas. Without it, open the file once in Excel and save it.")
    with tempfile.TemporaryDirectory() as folder:
        command = [office, f"-env:UserInstallation=file://{folder}/profile", "--headless", "--convert-to", "xlsx", "--outdir", folder, str(path)]
        subprocess.run(command, check=True, capture_output=True, timeout=600)
        worked_out = load_workbook(Path(folder) / path.name, data_only=True)
        sheets = {f"xl/worksheets/sheet{i}.xml": worked_out[name] for i, name in enumerate(worked_out.sheetnames, 1)}
        done = 0
        filled = Path(folder) / "filled.xlsx"
        with zipfile.ZipFile(path) as old, zipfile.ZipFile(filled, "w", zipfile.ZIP_DEFLATED) as new:
            for item in old.infolist():
                body = old.read(item)
                if item.filename in sheets:
                    values = sheets[item.filename]
                    text, count = FORMULA.subn(lambda m, v=values: cell(m[1], m[2], m[3], v[m[1]].value), body.decode())
                    body, done = text.encode(), done + count
                new.writestr(item.filename, body)
        shutil.copyfile(filled, path)
    return done
