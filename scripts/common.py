#!/usr/bin/env python3
"""Shared input/output helpers for the SUNAH estimator scripts.

One implementation each of: strict number parsing, CSV/Excel table reading, and
spreadsheet formula-injection neutralization. The scripts previously carried their own
copies of these; keeping one copy stops their behaviour drifting apart.
"""
import csv
import datetime as _dt
import io
import math
import os
import re

THOUSANDS = re.compile(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?")
FORMULA_LEADS = ("=", "+", "-", "@")


def strict_number(x):
    """Finite float, or None. '1,234.5' is accepted; ambiguous decimal commas ('1,5',
    '1.234,5') are rejected rather than guessed."""
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x) if math.isfinite(x) else None
    s = str(x).replace(" ", "").replace(" ", "").strip()
    if not s:
        return None
    if "," in s:
        if not THOUSANDS.fullmatch(s):
            return None
        s = s.replace(",", "")
    try:
        v = float(s)
        return v if math.isfinite(v) else None
    except (ValueError, TypeError):
        return None


def formula_safe_text(value, keep_numeric=False):
    """Text that a spreadsheet will not run as a formula: a leading =, +, - or @ (after
    whitespace) gets an apostrophe. With keep_numeric, plain signed numbers and percentages
    ('-3', '+2.5%') stay as they are."""
    s = "" if value is None else str(value)
    stripped = s.lstrip()
    lead = stripped[:1]
    if lead not in FORMULA_LEADS:
        return s
    if keep_numeric and lead in ("+", "-"):
        body = stripped[:-1] if stripped.endswith("%") else stripped
        try:
            if math.isfinite(float(body)):
                return s
        except ValueError:
            pass
    return "'" + s


def formula_safe_cell(value):
    """Neutralize strings for CSV/Excel output; numbers and empty values pass unchanged."""
    return formula_safe_text(value) if isinstance(value, str) else value


def _decode(raw, notes):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    if b"\x00" in raw:
        raise ValueError("file contains binary data, not CSV text")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        notes.append("file is not UTF-8; decoded as Windows-1256 (Arabic) - verify characters")
        return raw.decode("cp1256", errors="replace")


def _cell_text(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if not math.isfinite(v):
            return ""
        return str(int(v)) if v.is_integer() and abs(v) < 1e15 else repr(v)
    if isinstance(v, (_dt.datetime, _dt.date)):
        return v.isoformat()
    return str(v)


def _read_xlsx(path, sheet, notes):
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise ValueError("reading .xlsx needs openpyxl (pip install -r requirements.txt), or export the sheet as CSV")
    try:
        values = load_workbook(path, read_only=False, data_only=True)
        formulas = load_workbook(path, read_only=False, data_only=False)
    except Exception as exc:  # corrupt or encrypted workbook
        raise ValueError(f"cannot open Excel workbook: {exc}")
    names = values.sheetnames
    if sheet is None:
        name = names[0]
        if len(names) > 1:
            notes.append(f"workbook has {len(names)} sheets; read the first ('{name}'). Others: "
                         + ", ".join(names[1:]) + " (choose with --sheet)")
    elif sheet in names:
        name = sheet
    else:
        raise ValueError(f"sheet '{sheet}' not found; sheets are: {', '.join(names)}")
    ws, wf = values[name], formulas[name]
    uncached = []
    grid = []
    for r_val, r_for in zip(ws.iter_rows(), wf.iter_rows()):
        row = []
        for cv, cf in zip(r_val, r_for):
            if isinstance(cf.value, str) and cf.value.startswith("=") and cv.value is None:
                uncached.append(cf.coordinate)
            row.append(_cell_text(cv.value))
        grid.append(row)
    if uncached:
        shown = ", ".join(uncached[:10]) + (" ..." if len(uncached) > 10 else "")
        raise ValueError(f"sheet '{name}' has {len(uncached)} formula cell(s) without a stored result ({shown}); "
                         "open and save the workbook in Excel/LibreOffice so the values are calculated, then retry")
    merged = [str(m) for m in ws.merged_cells.ranges]
    filled = [sum(1 for c in r if c.strip()) for r in grid]
    candidates = [i for i, n in enumerate(filled) if n][:30]
    if not candidates:
        return [], [], notes
    # Header = first of the leading non-empty rows with the most filled cells, so project
    # title rows above the table are skipped (and reported).
    widest = max(filled[i] for i in candidates)
    start = next(i for i in candidates if filled[i] == widest)
    skipped = [i + 1 for i in candidates if i < start]
    if skipped:
        notes.append(f"sheet '{name}': rows {', '.join(map(str, skipped))} above the header row were skipped as titles")
    if any(m for m in merged):
        notes.append(f"{len(merged)} merged cell range(s) on sheet '{name}': only the top-left cell holds the value "
                     "(merged ranges: " + ", ".join(merged[:5]) + (" ..." if len(merged) > 5 else "") + ")")
    heads = [h.strip() for h in grid[start]]
    while heads and not heads[-1]:
        heads.pop()
    if len(heads) != len(set(h for h in heads if h)) or "" in heads:
        raise ValueError(f"sheet '{name}' header row {start + 1} has blank or duplicate column names: {heads}")
    if start:
        notes.append(f"sheet '{name}': header row is row {start + 1}")
    notes.append(f"read from Excel sheet '{name}'")
    rows = []
    for r in grid[start + 1:]:
        if not any(c.strip() for c in r):
            continue
        rows.append({h: (r[i] if i < len(r) else "") for i, h in enumerate(heads)})
    return heads, rows, notes


def read_table(path, sheet=None):
    """Read a CSV or .xlsx table. Returns (headers, rows as dicts of text, notes).

    CSV: UTF-8 / UTF-16 / Windows-1256 fallback, delimiter detected from the header line.
    .xlsx: first sheet (or `sheet`), header = first non-empty row, stored cell values; a
    formula without a stored result is refused rather than read as blank. Legacy .xls is
    refused. Raises ValueError with a readable message.
    """
    notes = []
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc.strerror or exc}")
    if raw[:4] == b"\xd0\xcf\x11\xe0":
        raise ValueError("legacy Excel .xls is not supported: save the sheet as .xlsx or CSV")
    if raw[:2] == b"PK":
        if os.path.splitext(str(path))[1].lower() in (".xlsx", ".xlsm") or b"xl/" in raw[:4096] or b"[Content_Types].xml" in raw[:4096]:
            return _read_xlsx(path, sheet, notes)
        raise ValueError("file is a ZIP archive, not a CSV or .xlsx table")
    if sheet is not None:
        notes.append("--sheet ignored: input is CSV")
    text = _decode(raw, notes)
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    delim = max([",", ";", "\t", "|"], key=lambda d: first.count(d))
    if first.count(delim) == 0:
        delim = ","
    if delim != ",":
        notes.append(f"delimiter detected as {delim!r}")
    rd = csv.DictReader(io.StringIO(text, newline=""), delimiter=delim)
    heads = rd.fieldnames or []
    return heads, list(rd), notes
