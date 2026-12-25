"""Stream two EBA transparency files into small Parquet files and turn the EBA code book into plain CSV files.

The raw CSV files (138 MB) are never written to disk. All codes stay codes here; the SQL models decode them.
"""
import csv
import io
import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

BASE = "https://www.eba.europa.eu/assets/TE2025/Full_database/883401/"
DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
# The code columns differ between the two files. Everything else is common.
CODES = {"tr_cre": ["Portfolio", "Country", "Country_rank", "Exposure", "Status", "Perf_Status", "NACE_codes"],
         "tr_oth": ["ASSETS_FV", "ASSETS_Stages", "Exposure", "Financial_instruments", "Fin_end_year", "n_quarters"]}
SHEETS = {"tr_cre": ("NPE", "Forborne exposures", "NACE", "Collateral"), "tr_oth": ("Capital", "Assets")}
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def convert(name):
    """Read one CSV from standard input, keep the needed templates, write Parquet."""
    import duckdb

    con = duckdb.connect()
    con.execute("set memory_limit='1500MB'")
    con.execute("set temp_directory=''")         # nothing of the raw file may spill to disk
    codes = ", ".join(f'"{c}"::int as {c.lower()}' for c in CODES[name])
    con.execute(f"""
        copy (
            select LEI_Code as lei, NSA as nsa, Period::int as period, Item::int as item, {codes},
                   try_cast(Amount as double) as amount, Amount as amount_text, Sheet as sheet
            from read_csv('/dev/stdin', header=true, delim=',', quote='"', all_varchar=true)
            where Sheet in {SHEETS[name]}
        ) to '{DATA / name}.parquet' (compression zstd)""")


def read_xlsx(content):
    """Return {sheet name: [{column letter: text}]} with the standard library only."""
    book = zipfile.ZipFile(io.BytesIO(content))
    text = lambda node: "".join(t.text or "" for t in node.iter(X + "t"))
    shared = [text(si) for si in ET.fromstring(book.read("xl/sharedStrings.xml"))]
    target = {r.get("Id"): r.get("Target") for r in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
    sheets = {}
    for sheet in ET.fromstring(book.read("xl/workbook.xml")).iter(X + "sheet"):
        rows = []
        for row in ET.fromstring(book.read("xl/" + target[sheet.get(REL)].removeprefix("/xl/"))).iter(X + "row"):
            cells = {}
            for c in row.iter(X + "c"):
                value = c.find(X + "v")
                raw = text(c) if value is None else shared[int(value.text)] if c.get("t") == "s" else value.text
                cells[re.match("[A-Z]+", c.get("r")).group()] = " ".join((raw or "").split())
            rows.append(cells)
        sheets[sheet.get("name").strip()] = rows
    return sheets


def write(name, header, rows):
    with open(DATA / f"{name}.csv", "w", newline="") as f:
        csv.writer(f).writerows([header, *rows])


def main():
    if len(sys.argv) == 2:                       # child process
        convert(sys.argv[1])
        return
    DATA.mkdir(exist_ok=True)
    curl = lambda file: ["curl", "-fsSL", BASE + file]
    for name in CODES:
        stream = subprocess.Popen(curl(name + ".csv"), stdout=subprocess.PIPE)
        subprocess.run([sys.executable, __file__, name], stdin=stream.stdout, check=True)
        if stream.wait() != 0:
            raise SystemExit(f"download failed: {name}")
    meta = read_xlsx(subprocess.run(curl("TR_Metadata.xlsx"), capture_output=True, check=True).stdout)
    items = read_xlsx(subprocess.run(curl("SDD.xlsx"), capture_output=True, check=True).stdout)["SDD"]
    write("bank", ["country_code", "country", "lei", "bank", "reporting", "year_end"],
          [[r.get(c, "") for c in "ABCDEF"] for r in meta["List of Institutions"] if re.fullmatch("[A-Z0-9]{20}", r.get("C", ""))])
    codes = [(sheet, r["A"], r.get("B", "")) for sheet in ("Country", "Exposure", "Perf_status", "NACE_codes", "ASSETS_Stages", "Portfolio")
             for r in meta[sheet] if r.get("A", "").isdigit()]
    write("code", ["dimension", "code", "label"], codes)
    write("item", ["file", "sheet", "item", "label"], [[r.get(c, "") for c in "ABDR"] for r in items if r.get("D", "").isdigit()])


if __name__ == "__main__":
    main()
