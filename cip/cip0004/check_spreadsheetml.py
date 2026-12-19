"""Parse every SpreadsheetML 2003 .xls in the review store with the stdlib only."""
import glob, os, sys, time
import xml.etree.ElementTree as ET
from collections import Counter

NS = {"s": "urn:schemas-microsoft-com:office:spreadsheet"}
SS = "{urn:schemas-microsoft-com:office:spreadsheet}"


def read_spreadsheetml(path):
    """Return {sheet_name: list of rows (lists, None for blanks)}."""
    out = {}
    tree = ET.parse(path)
    for ws in tree.getroot().findall("s:Worksheet", NS):
        rows = []
        for row in ws.find("s:Table", NS).findall("s:Row", NS):
            ri = row.get(SS + "Index")
            if ri:  # 1-based absolute row index: pad skipped rows
                while len(rows) < int(ri) - 1:
                    rows.append([])
            cells = []
            for c in row.findall("s:Cell", NS):
                ci = c.get(SS + "Index")
                if ci:
                    while len(cells) < int(ci) - 1:
                        cells.append(None)
                d = c.find("s:Data", NS)
                cells.append(None if d is None else (d.text or ""))
            rows.append(cells)
        out[ws.get(SS + "Name")] = rows
    return out


if __name__ == "__main__":
    root = os.path.expanduser(
        "~/lawrennd@gmail.com/NIPS/NIPS 2014/NIPS Review Histories")
    files = sorted(glob.glob(root + "/*.xls"))
    print(len(files), "files")
    bad = 0
    for f in files:
        t = time.time()
        try:
            sheets = read_spreadsheetml(f)
            name, rows = next(iter(sheets.items()))
            header = rows[2] if len(rows) > 2 else []
            widths = Counter(len(r) for r in rows[3:] if r)
            data_rows = sum(widths.values())
            ragged = len(widths) > 1
            print("ok %4.1fs %-28s sheet=%-9s header=%2d cols data_rows=%5d%s" % (
                time.time() - t, os.path.basename(f), name, len(header),
                data_rows, "  widths=%s" % dict(widths) if ragged else ""))
        except Exception as e:
            bad += 1
            print("FAIL", os.path.basename(f), type(e).__name__, str(e)[:100])
    print("failures:", bad)
