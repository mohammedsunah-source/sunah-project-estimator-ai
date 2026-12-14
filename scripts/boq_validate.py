#!/usr/bin/env python3
"""Screen a BOQ (CSV) for data-quality problems BEFORE any estimating or reconciliation.

Usage: boq_validate.py boq.csv -o issues.csv [--amount-tol 0.01]

Required columns (case-insensitive; common aliases accepted): item_id, unit, qty
Optional columns: description, rate (unit_rate), amount (total, line_total), system, location

Checks (screening only - the BOQ is never modified, nothing is "corrected"):
  ERROR  duplicate item IDs; missing/non-numeric/negative qty on a priced-looking row;
         missing unit; qty x rate != amount; subtotal / grand-total arithmetic mismatch
         (a subtotal is accepted when it equals the line amounts since ANY earlier total row,
         so multi-level BOQs - sub-section totals followed by a section total - are supported;
         a grand total must equal all line amounts)
Total rows: a row is a total when its item ID is a total phrase, or its description is a
total phrase and it has no item ID. A row WITH an item ID whose description merely starts
with "Total..." (e.g. "Total station survey") is screened as a normal line item.
  ERROR  unrecognised unit (mandatory user clarification before affected-line pricing/conversion/reconciliation)
  WARN   zero qty; missing item ID; same description measured in
         different unit families; possible duplicate items under different IDs
  INFO   provisional / PC / allowance items; mixed spellings of one unit (m / lm)
A finding is a question for the engineer, not a conclusion. Exit code is 0 even when
findings exist, so a pipeline never aborts silently; read the summary and the CSV.
"""
import argparse, csv, io, math, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unit_registry import canonical_unit, unit_family

ALIASES = {
    "item_id": ["item_id", "item id", "item", "id", "item no", "item no.", "ref", "no", "no.", "بند", "رقم البند"],
    "description": ["description", "desc", "item description", "الوصف", "البيان"],
    "unit": ["unit", "uom", "الوحدة"],
    "qty": ["qty", "quantity", "الكمية"],
    "rate": ["rate", "unit_rate", "unit rate", "السعر", "سعر الوحدة"],
    "amount": ["amount", "total", "total_amount", "line_total", "line total", "الإجمالي", "المبلغ"],
    "system": ["system", "trade", "section"],
    "location": ["location", "zone", "area"],
}
# Canonical units are shared with the commercial workbook. No automatic dimensional conversion.
UNIT_TO_FAMILY = {alias: canonical for canonical, aliases in __import__("unit_registry").UNIT_ALIASES.items() for alias in aliases}
UNIT_TO_FAMILY.update({canonical: canonical for canonical in __import__("unit_registry").UNIT_ALIASES})
PROV = re.compile(r"provisional|prov\.?\s*sum|\bpc\s*sum\b|prime\s*cost|allowance|مبلغ مقطوع|مخصص", re.I)
SUBTOTAL = re.compile(r"^\s*(sub[\s-]*total|grand\s*total|total|carried\s+(forward|to)|brought\s+forward|المجموع|الإجمالي|اجمالي|إجمالي)(?![A-Za-z])", re.I)
DASHES = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-", "\u2212": "-"})
GRAND = re.compile(r"grand|الإجمالي\s+العام|إجمالي\s+عام|اجمالي\s+عام|الاجمالي\s+العام|المجموع\s+الكلي|المجموع\s+العام|الإجمالي\s+الكلي|الاجمالي\s+الكلي|إجمالي\s+كلي|اجمالي\s+كلي", re.I)
def norm_id(s): return re.sub(r"\s+", "", s.translate(DASHES)).upper()

THOUSANDS = re.compile(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?")

def num(x):
    """Strict number parser. '1,234.5' is accepted; '1,5' / '1.234,5' (ambiguous decimal comma) is NOT guessed."""
    s = str(x).replace("\u00a0", "").replace(" ", "").strip()
    if not s: return None
    if "," in s:
        if not THOUSANDS.fullmatch(s): return None
        s = s.replace(",", "")
    try:
        v = float(s)
        return v if math.isfinite(v) else None
    except (ValueError, TypeError):
        return None

def fmt(v):
    return f"{v:,.2f}" if abs(v) < 1e12 else f"{v:.3e}"

def read_rows(path):
    """Read CSV with encoding fallback and delimiter detection. Returns (headers, rows, notes)."""
    raw = open(path, "rb").read(); notes = []
    if raw[:2] == b"PK": raise ValueError("this is a zipped/Excel file (.xlsx), not CSV - export the sheet as CSV first")
    if b"\x00" in raw and not raw.startswith((b"\xff\xfe", b"\xfe\xff")): raise ValueError("file contains binary data, not CSV text")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")): text = raw.decode("utf-16")
    else:
        try: text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1256", errors="replace"); notes.append("file is not UTF-8; decoded as Windows-1256 (Arabic) - verify characters")
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    delim = max([",", ";", "\t", "|"], key=lambda d: first.count(d))
    if first.count(delim) == 0: delim = ","
    if delim != ",": notes.append(f"delimiter detected as {delim!r}")
    rd = csv.DictReader(io.StringIO(text, newline=""), delimiter=delim)
    heads = rd.fieldnames or []
    return heads, list(rd), notes

def safe(s):
    s = "" if s is None else str(s)
    return "'" + s if s.lstrip()[:1] in ("=", "+", "-", "@") else s

def norm_desc(s):
    return re.sub(r"[^\w\u0600-\u06FF]+", " ", (s or "").lower()).strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("boq"); ap.add_argument("-o", required=True)
    ap.add_argument("--amount-tol", type=float, default=0.01, help="absolute tolerance for qty*rate and totals (default 0.01)")
    a = ap.parse_args()
    try:
        heads, rows, notes = read_rows(a.boq)
    except (OSError, ValueError) as e:
        print(f"ERROR: cannot read {a.boq}: {getattr(e, 'strerror', None) or e}", file=sys.stderr); sys.exit(2)
    for nt in notes: print("NOTE:", nt, file=sys.stderr)
    low = {h.strip().lower(): h for h in heads if h}
    col = {k: next((low[x] for x in v if x in low), None) for k, v in ALIASES.items()}
    missing = [k for k in ("item_id", "unit", "qty") if not col[k]]
    if missing:
        print(f"ERROR: required column(s) not found: {missing}. Found (first 10): {[h[:30] for h in heads[:10]]}", file=sys.stderr); sys.exit(2)
    g = lambda r, k: (r.get(col[k]) or "").strip() if col[k] else ""

    out = []
    def add(row, item, sev, check, detail): out.append([row, safe(item), sev, check, safe(detail)])
    hl = [h.strip().lower() for h in heads if h]
    for h in sorted({h for h in hl if hl.count(h) > 1}):
        add("", "", "ERROR", "Duplicate column header", f"'{h}' appears {hl.count(h)} times; only the last column is read - fix the file")

    seen = {}; keyseen = {}; desc_units = {}; spellings = {}
    # Prefix sums of line amounts; a total row may close any window that starts right
    # after an earlier total row (or at the first line), which covers nested sections.
    prefix = [0.0]; boundaries = [0]; n_lines = 0
    for n, r in enumerate(rows, start=2):
        iid, desc, unit, qs = g(r, "item_id"), g(r, "description"), g(r, "unit"), g(r, "qty")
        rate, amt = num(g(r, "rate")), num(g(r, "amount"))
        # subtotal / total rows
        if None in r and any((c or "").strip() for c in (r.get(None) or [])):
            add(n, iid, "WARN", "Extra cells", "row has more cells than the header - columns may be shifted; values beyond the header were ignored")
        total_like = bool(SUBTOTAL.match(iid) or (SUBTOTAL.match(desc) and not iid))
        if total_like and not (unit and qs):
            if col["amount"] and amt is not None:
                tol = a.amount_tol + 1e-6 * abs(amt)
                grand = bool(GRAND.search(desc + " " + iid))
                here = len(prefix) - 1
                if grand:
                    expect = prefix[here]
                    if abs(expect - amt) > tol:
                        add(n, iid, "ERROR", "Total arithmetic", f"stated grand total {fmt(amt)} vs sum of all line amounts {fmt(expect)} (difference {fmt(amt-expect)})")
                else:
                    windows = [prefix[here] - prefix[b] for b in boundaries]
                    if not any(abs(w - amt) <= tol for w in windows):
                        expect = windows[-1]
                        add(n, iid, "ERROR", "Total arithmetic", f"stated subtotal {fmt(amt)} vs sum of line amounts since the previous total {fmt(expect)} (difference {fmt(amt-expect)}); it also matches no larger section window")
                boundaries.append(len(prefix) - 1)
            continue
        if SUBTOTAL.match(desc) and iid and not (unit and qs):
            add(n, iid, "INFO", "Total-like description on an item", f"'{desc[:50]}' has item ID {iid!r}, so it is screened as a line item, not a subtotal - confirm")
        qv = num(qs)
        if not iid and not qs and not unit and rate is None and amt is None:
            continue  # heading / blank row
        if SUBTOTAL.match(desc) and unit and qs:
            add(n, iid, "INFO", "Looks like a total but has qty/unit", f"'{desc[:50]}' treated as a normal item, not a subtotal")
        if not iid:
            add(n, "", "WARN", "Missing item ID", f"row has data but no item ID: '{desc[:60]}'")
        else:
            k = norm_id(iid)
            if k in seen:
                add(n, iid, "ERROR", "Duplicate item ID", f"also on row {seen[k][0]} as '{seen[k][1]}'" + ("" if seen[k][1] == iid else " (equal after trimming/case/dash normalisation)") + "; not compared or merged")
            else:
                seen[k] = (n, iid)
        prov = bool(PROV.search(desc))
        if prov: add(n, iid, "INFO", "Provisional / allowance", f"'{desc[:60]}' - confirm it is excluded or separately treated")
        fam = None
        if not unit:
            if qs: add(n, iid, "ERROR", "Missing unit", "quantity present but unit blank")
        else:
            fam = unit_family(unit)
            if fam is None: add(n, iid, "ERROR", "Unrecognised unit", f"Exact source unit: '{unit}'. Do not guess, convert, price, aggregate, or reconcile this line until the user explicitly confirms its meaning.")
            else: spellings.setdefault(fam, set()).add(unit)
        if qs == "" :
            if not prov: add(n, iid, "ERROR", "Missing qty", "blank quantity; no percentage or total can be derived")
        elif qv is None:
            add(n, iid, "ERROR", "Non-numeric qty", f"'{qs[:40]}'" + (" - comma format is ambiguous (decimal vs thousands); rewrite as plain 1234.5" if "," in qs else ""))
        elif qv < 0:
            add(n, iid, "ERROR", "Negative qty", f"{qv:.6g}")
        elif qv == 0:
            add(n, iid, "WARN", "Zero qty", "check whether the item is omitted or provisional")
        if qv is not None and rate is not None and amt is not None and qv >= 0:
            if not math.isfinite(qv * rate) or abs(qv * rate - amt) > a.amount_tol + 1e-6 * abs(amt):
                add(n, iid, "ERROR", "Line arithmetic", f"qty {qv:.6g} x rate {fmt(rate)} = {fmt(qv*rate)}, stated amount {fmt(amt)}")
        if amt is not None:
            prefix.append(prefix[-1] + amt)
        n_lines += 1
        nd = norm_desc(desc)
        if nd:
            desc_units.setdefault(nd, []).append((n, iid, fam or unit.lower()))
            key = (nd, fam or unit.lower(), g(r, "system").lower(), g(r, "location").lower())
            keyseen.setdefault(key, []).append((n, iid))
    for nd, lst in desc_units.items():
        fams = {u for _, _, u in lst if u}
        if len(fams) > 1:
            add(lst[0][0], lst[0][1], "WARN", "Unit inconsistency", f"same description '{nd[:50]}' measured in {sorted(fams)} on rows {[x[0] for x in lst]}")
    for key, lst in keyseen.items():
        ids = {i for _, i in lst if i}
        if len(lst) > 1 and len(ids) > 1:
            add(lst[0][0], lst[0][1], "WARN", "Possible duplicate item", f"identical description/unit/system/location under IDs {sorted(ids)} (rows {[x[0] for x in lst]}) - may be intentional")
    for fam, sp in spellings.items():
        if len(sp) > 1: add("", "", "INFO", "Mixed unit spellings", f"{sorted(sp)} are treated as the same unit family '{fam}' - confirm")

    with open(a.o, "w", encoding="utf-8", newline="") as fh:
        cw = csv.writer(fh); cw.writerow(["row", "item_id", "severity", "check", "detail"]); cw.writerows(out)
    cnt = {s: sum(1 for x in out if x[2] == s) for s in ("ERROR", "WARN", "INFO")}
    print(f"BOQ rows read: {len(rows)}; item lines screened: {n_lines}; findings: {cnt['ERROR']} ERROR, {cnt['WARN']} WARN, {cnt['INFO']} INFO -> {a.o}")
    print("Screening only: findings are queries for the engineer; the BOQ was not changed.")

if __name__ == "__main__":
    main()
