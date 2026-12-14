#!/usr/bin/env python3
"""Build the standard SUNAH comparison workbook (.xlsx) from quotation-lines CSV.

Usage: build_workbook.py quotation_lines.csv -o out.xlsx [--suppliers suppliers.csv]
                         [--reconciliation reconciliation.csv] [--exceptions exceptions.csv]
                         [--boq boq.csv]
quotation_lines.csv columns:
  supplier,boq_ref,description,manufacturer_model,compliance,unit,qty,unit_rate,currency,
  tax_pct,freight,lead_time,validity,source,verification,
  tax_basis,tax_source,tax_date,tax_jurisdiction,tax_effective_date,tax_publisher,tax_applicability,tax_confidence,
  freight_basis,freight_source,freight_date,freight_scope,freight_publisher,freight_inclusions,freight_exclusions,freight_confidence
Sheets: Supplier Register, RFQ Tracker, Quotation Lines, Commercial Comparison,
        Exceptions & Clarifications, Assumptions & Evidence (+ Reconciliation when supplied).
Extended amounts, tax and delivered totals are live Excel formulas. Original rates and
currency are kept untouched; no currency conversion is performed. The comparison sheet
shows status next to price and never ranks non-compliant offers as equivalent.

Quantity cross-check (v1.10.0): every offer line is checked against the BOQ quantity/unit
when --boq is given (item_id/qty/unit columns), otherwise against the other offers for the
same boq_ref. A line whose quantity differs is logged as an exception and is excluded from
the "LOWEST" flag, because totals for different quantities are not comparable.

"LOWEST (preliminary)" flag (v1.11.0): a separate, clearly labelled screening flag for early
budgeting. It needs only the core gates - positive qty, non-negative rate, currency, known
unit, quantity check passed, Comply, numeric tax 0-100 and numeric freight (any basis) - and
ranks extended + tax + freight. It is never an award recommendation; the strict "LOWEST"
flag below is unchanged.

"LOWEST" flag: shown only when at least two offers for the same BOQ item and currency
pass every commercial eligibility gate: positive quantity, non-negative unit rate,
recognized/matching unit, matching BOQ quantity when supplied, currency, explicit tax
(0-100) with tax evidence, supplier-quoted freight with provenance, Comply status, verification=verified, source,
supplier and BOQ reference. Missing/invalid tax or freight remains blank; supplier delivered total is calculated only for supplier-quoted freight. Public/engineer estimates use a separate estimated-delivered-cost formula. A sole eligible offer is not labelled LOWEST.
The flag is a screening aid, not an award recommendation. The script cannot authenticate
that a source or verification status is genuine; an engineer must inspect the evidence.
"""
import argparse, csv, io, math, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unit_registry import canonical_unit, is_known_unit
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

H = PatternFill("solid", fgColor="1F3864"); HF = Font(bold=True, color="FFFFFF")

REQUIRED = ["supplier", "boq_ref", "description", "manufacturer_model", "compliance", "unit", "qty", "unit_rate", "currency",
            "tax_pct", "freight", "lead_time", "validity", "source", "verification"]
OPTIONAL_EVIDENCE = ["tax_basis", "tax_source", "tax_date", "tax_jurisdiction", "tax_effective_date", "tax_publisher", "tax_applicability", "tax_confidence",
                     "freight_basis", "freight_source", "freight_date", "freight_scope", "freight_publisher", "freight_inclusions", "freight_exclusions", "freight_confidence"]

def load(p, quiet=False):
    """Read CSV with encoding fallback and delimiter detection; clean error if the file cannot be read."""
    if not p: return []
    try: raw = open(p, "rb").read()
    except OSError as e:
        sys.exit(f"ERROR: cannot read {p}: {e.strerror or e}")
    if raw[:2] == b"PK": sys.exit(f"ERROR: {p} is a zipped/Excel file (.xlsx), not CSV - export the sheet as CSV first")
    if b"\x00" in raw and not raw.startswith((b"\xff\xfe", b"\xfe\xff")): sys.exit(f"ERROR: {p} contains binary data, not CSV text")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")): text = raw.decode("utf-16")
    else:
        try: text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1256", errors="replace"); print(f"NOTE: {p} is not UTF-8; decoded as Windows-1256 - verify characters", file=sys.stderr)
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    delim = max([",", ";", "\t", "|"], key=lambda d: first.count(d))
    if first.count(delim) == 0: delim = ","
    if delim != ",": print(f"NOTE: {p}: delimiter detected as {delim!r}", file=sys.stderr)
    return list(csv.DictReader(io.StringIO(text, newline=""), delimiter=delim))

def header(ws, cols):
    ws.append([safe_text(x) for x in cols])
    for c in ws[1]: c.fill, c.font, c.alignment = H, HF, Alignment(wrap_text=True, vertical="center")
    ws.freeze_panes = "A2"

def widths(ws):
    """Set practical widths from headers and a bounded sample; avoid scanning huge sheets."""
    sample_end = min(ws.max_row, 250)
    max_cols = ws.max_column
    maxima = [0] * max_cols
    for row in ws.iter_rows(min_row=1, max_row=sample_end, max_col=max_cols, values_only=True):
        for i, value in enumerate(row):
            maxima[i] = max(maxima[i], len(str(value or "")))
    for i, width in enumerate(maxima, 1):
        ws.column_dimensions[get_column_letter(i)].width = min(48, max(12, width + 2))

THOUSANDS = re.compile(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?")

def num(x):
    """Strict parser: '1,234.5' accepted; ambiguous decimal commas ('1,5', '1.234,50') are rejected, never guessed."""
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

def canon_unit(u):
    return canonical_unit(u) or (u or "").strip().lower()

def normalize_freight_basis(value):
    raw = re.sub(r"\s+", " ", (value or "").strip().lower().replace("—", "-").replace("–", "-"))
    if raw in {"supplier quoted", "supplier-quoted", "quoted by supplier", "supplier quotation"}:
        return "Supplier quoted"
    if raw in {"carrier published", "published carrier tariff", "carrier tariff"}:
        return "Carrier published"
    if raw in {"web benchmark estimate", "web benchmark estimated", "web benchmark - estimated"}:
        return "Web benchmark estimate"
    if raw in {"engineer allowance estimate", "engineer allowance estimated", "engineer allowance - estimated"}:
        return "Engineer allowance estimate"
    return (value or "").strip()

KNOWN_UNITS = set(__import__("unit_registry").UNIT_ALIASES)

def safe_text(value):
    """Prevent untrusted CSV text from becoming an Excel formula."""
    s = "" if value is None else str(value)
    first = s.lstrip(" \t\r\n")[:1]
    if first in ("=", "+", "-", "@"):
        return "'" + s
    return s

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("lines"); ap.add_argument("-o", required=True)
    ap.add_argument("--suppliers"); ap.add_argument("--reconciliation"); ap.add_argument("--exceptions"); ap.add_argument("--boq")
    a = ap.parse_args()
    lines = load(a.lines)
    if lines:
        miss = [c for c in REQUIRED if c not in lines[0]]
        if miss: sys.exit(f"ERROR: quotation file is missing required column(s): {miss}. Found (first 10): {[str(k)[:30] for k in list(lines[0].keys())[:10]]}")
    for r in lines:  # normalise only for grouping; originals of text fields are preserved elsewhere
        for k in REQUIRED + OPTIONAL_EVIDENCE: r[k] = (r.get(k) or "")
        r["freight_basis"] = normalize_freight_basis(r["freight_basis"])
    wb = Workbook()

    cur_of = lambda r: r["currency"].strip().upper()
    bad = []
    # ---- data hygiene: currency, freight, repeated supplier lines ----
    nofreight = {}
    for n, r in enumerate(lines, start=2):
        if not cur_of(r): bad.append((f"CUR-{n}", f"{r['supplier']} / {r['boq_ref']}: currency missing - line not ranked"))
        f = num(r["freight"])
        if f is None or f < 0: nofreight.setdefault(r["supplier"], []).append(n)
    for sup_, rows_ in nofreight.items():
        bad.append((f"FREIGHT-{sup_}", f"{sup_}: freight blank/invalid/negative on {len(rows_)} line(s) (rows {rows_[:8]}{'...' if len(rows_) > 8 else ''}) - not replaced with zero; affected lines are held from commercial ranking"))
    pair = {}
    for n, r in enumerate(lines, start=2): pair.setdefault((r["supplier"].strip().lower(), r["boq_ref"].strip()), []).append(n)
    for (sup_, ref_), rows_ in pair.items():
        if len(rows_) > 1: bad.append((f"DUPLINE-{ref_}", f"supplier '{sup_}' has {len(rows_)} lines for {ref_} (rows {rows_}) - alternates or duplicates? confirm which one is the offer"))
    # ---- quantity cross-check (per offer line) ----
    boq = {}; boq_dup = set()
    for br in load(a.boq):
        low = {k.strip().lower(): v for k, v in br.items() if k}
        bid = (low.get("item_id") or low.get("item") or low.get("id") or "").strip()
        if not bid: continue
        if bid in boq: boq_dup.add(bid)
        boq[bid] = (num(low.get("qty") or low.get("quantity")), canon_unit(low.get("unit")))
    qtys = {}
    for r in lines:
        if num(r["qty"]) is not None and num(r["qty"]) >= 0: qtys.setdefault(r["boq_ref"], []).append(num(r["qty"]))
    qty_check = []; qty_ok = []
    units_by_ref = {}
    for r in lines: units_by_ref.setdefault(r["boq_ref"], set()).add(canon_unit(r["unit"]))
    for r in lines:
        q = num(r["qty"]); ref = r["boq_ref"]; u = canon_unit(r["unit"])
        if not u: msg, ok = "Offer unit missing - not compared", False
        elif u not in KNOWN_UNITS: msg, ok = f"Offer unit unrecognised ({u}) - not compared", False
        elif q is None or q <= 0: msg, ok = "Qty not numeric or not positive", False
        elif a.boq:
            if ref not in boq: msg, ok = "Ref not found in BOQ - not compared", False
            elif ref in boq_dup: msg, ok = "BOQ ID duplicated - not compared", False
            elif boq[ref][0] is None or boq[ref][0] <= 0: msg, ok = "BOQ qty missing or not positive - not compared", False
            elif not boq[ref][1]: msg, ok = "BOQ unit missing - not compared", False
            elif boq[ref][1] not in KNOWN_UNITS: msg, ok = f"BOQ unit unrecognised ({boq[ref][1]}) - not compared", False
            elif boq[ref][1] != u: msg, ok = f"Unit differs from BOQ ({boq[ref][1]})", False
            elif abs(q - boq[ref][0]) > 1e-9 + 1e-6 * abs(boq[ref][0]): msg, ok = f"Differs from BOQ (BOQ qty {boq[ref][0]:g})", False
            else: msg, ok = "OK vs BOQ", True
        else:
            vals = qtys.get(ref, [])
            if len(units_by_ref.get(ref, set())) != 1: msg, ok = "Offer units differ or missing - not compared", False
            elif len(vals) < 2: msg, ok = "Single offer - no cross-check", True
            elif len(set(vals)) == 1: msg, ok = "Consistent across offers", True
            else: msg, ok = f"Differs between offers (values {sorted(set(vals))})", False
        qty_check.append(msg); qty_ok.append(ok)

    ws = wb.active; ws.title = "Supplier Register"
    sup = load(a.suppliers)
    if sup:
        header(ws, list(sup[0].keys())); [ws.append([safe_text(v) for v in r.values()]) for r in sup]
    else:
        header(ws, ["supplier", "contact", "website", "source", "contact_status", "notes"])
        for s in sorted({r["supplier"] for r in lines}): ws.append([safe_text(s), "Not provided", "", "From quotation lines", "Lead — verify", ""])
    widths(ws)

    ws = wb.create_sheet("RFQ Tracker")
    header(ws, ["supplier", "rfq_no", "status", "sent_date", "response_due", "reply_received", "next_action"])
    for s in sorted({r["supplier"] for r in lines}): ws.append([safe_text(s), "", "Quote extracted — pending engineer verification", "", "", "", ""])
    widths(ws)

    ql = wb.create_sheet("Quotation Lines")
    cols = ["supplier", "boq_ref", "description", "manufacturer_model", "compliance", "unit", "qty", "unit_rate",
            "currency", "extended_amount", "tax_pct", "tax_amount", "freight", "delivered_total",
            "lead_time", "validity", "source", "verification", "qty_check", "ranking_eligibility", "ranking_blockers", "tax_basis", "tax_source", "tax_date", "tax_jurisdiction", "tax_effective_date", "tax_publisher", "tax_applicability", "tax_confidence",
            "freight_basis", "freight_source", "freight_date", "freight_scope", "freight_publisher", "freight_inclusions", "freight_exclusions", "freight_confidence", "estimated_delivered_cost",
            "preliminary_eligibility", "preliminary_blockers"]
    header(ql, cols)
    eligibility = []; preliminary = []; preliminary_blockers = []
    for n, r in enumerate(lines, start=2):
        q, rate = num(r["qty"]), num(r["unit_rate"])
        tax, freight = num(r["tax_pct"]), num(r["freight"])
        blockers = []
        if q is None or q <= 0: blockers.append("quantity missing/invalid/non-positive")
        if rate is None or rate < 0: blockers.append("unit rate missing/invalid/negative")
        if not cur_of(r): blockers.append("currency missing")
        if not is_known_unit(r["unit"]): blockers.append("unit missing/unrecognised")
        if tax is None or not 0 <= tax <= 100: blockers.append("tax_pct missing/invalid/outside 0-100")
        if freight is None or freight < 0: blockers.append("freight missing/invalid/negative")
        freight_basis = r["freight_basis"].strip()
        if freight_basis != "Supplier quoted":
            blockers.append("freight basis is not supplier-quoted - an estimate cannot qualify for LOWEST supplier quote")
        if not r["freight_source"].strip(): blockers.append("freight evidence source missing")
        if not r["freight_date"].strip(): blockers.append("freight evidence date missing")
        if not r["freight_publisher"].strip(): blockers.append("freight publisher missing")
        if not r["freight_scope"].strip(): blockers.append("freight route/scope not documented")
        tax_basis = r["tax_basis"].strip()
        if not tax_basis: blockers.append("tax basis missing")
        if not r["tax_source"].strip(): blockers.append("tax evidence source missing")
        if not r["tax_date"].strip(): blockers.append("tax evidence date missing")
        if not r["tax_publisher"].strip(): blockers.append("tax publisher missing")
        if not r["tax_applicability"].strip(): blockers.append("tax applicability not documented")
        if r["compliance"].strip().lower() != "comply": blockers.append("technical compliance not confirmed")
        if r["verification"].strip().lower() != "verified": blockers.append("quotation not verified")
        if not r["source"].strip(): blockers.append("source evidence missing")
        if not r["supplier"].strip() or not r["boq_ref"].strip(): blockers.append("supplier or BOQ reference missing")
        if not qty_ok[n - 2]: blockers.append(qty_check[n - 2])
        eligible = not blockers
        eligibility.append(eligible)
        core = []
        if q is None or q <= 0: core.append("quantity missing/invalid/non-positive")
        if rate is None or rate < 0: core.append("unit rate missing/invalid/negative")
        if not cur_of(r): core.append("currency missing")
        if not is_known_unit(r["unit"]): core.append("unit missing/unrecognised")
        if tax is None or not 0 <= tax <= 100: core.append("tax_pct missing/invalid/outside 0-100")
        if freight is None or freight < 0: core.append("freight missing/invalid/negative")
        if r["compliance"].strip().lower() != "comply": core.append("technical compliance not confirmed")
        if not r["supplier"].strip() or not r["boq_ref"].strip(): core.append("supplier or BOQ reference missing")
        if not qty_ok[n - 2]: core.append(qty_check[n - 2])
        preliminary.append(not core); preliminary_blockers.append(core)
        if tax is None or not 0 <= tax <= 100: bad.append((n, "tax_pct missing/invalid/outside 0-100 — no commercial ranking"))
        if not all(r[k].strip() for k in ("tax_basis", "tax_source", "tax_date", "tax_publisher", "tax_applicability")):
            bad.append((f"TAX-EVIDENCE-{r['supplier']}", f"{r['supplier']}: tax evidence incomplete (basis/source/date/publisher/applicability) — affected offers held"))
        if freight is None or freight < 0: bad.append((n, "freight missing/invalid/negative — no commercial ranking; not replaced with zero"))
        if r["freight_basis"].strip() != "Supplier quoted":
            bad.append((f"FREIGHT-BASIS-{r['supplier']}-{r['freight_basis']}", f"{r['supplier']}: freight basis '{r['freight_basis'] or 'Pending'}' is estimate/non-supplier source — excluded from supplier quote ranking"))
        if not all(r[k].strip() for k in ("freight_source", "freight_date", "freight_publisher", "freight_scope")):
            bad.append((f"FREIGHT-EVIDENCE-{r['supplier']}", f"{r['supplier']}: freight evidence source/date/publisher/scope incomplete — affected offers held"))
        if r["verification"].strip().lower() != "verified": bad.append((f"VERIFY-{r['supplier']}-{r['verification']}", f"{r['supplier']}: verification status '{r['verification']}' is not verified — affected offers held"))
        if not r["source"].strip(): bad.append((n, "source evidence missing — HOLD; no commercial ranking"))
        if not is_known_unit(r["unit"]): bad.append((n, "unit missing/unrecognised — no commercial ranking"))
        if q is None or q <= 0 or rate is None or rate < 0:
            detail = "negative qty/unit_rate rejected" if ((q is not None and q < 0) or (rate is not None and rate < 0)) else "qty/unit_rate not numeric or finite"
            if "," in (r["qty"] + r["unit_rate"]): detail += " — ambiguous decimal/thousands format; resupply as plain 1234.5"
            bad.append((n, detail + " — no commercial ranking; values not inferred"))
        valid_q = q if q is not None and q > 0 else None
        valid_rate = rate if rate is not None and rate >= 0 else None
        valid_tax = tax if tax is not None and 0 <= tax <= 100 else None
        valid_freight = freight if freight is not None and freight >= 0 else None
        ql.append([safe_text(r["supplier"]), safe_text(r["boq_ref"]), safe_text(r["description"]), safe_text(r["manufacturer_model"]), safe_text(r["compliance"]), safe_text(r["unit"]),
                   valid_q, valid_rate, safe_text(r["currency"]),
                   f'=IF(AND(ISNUMBER(G{n}),ISNUMBER(H{n})),G{n}*H{n},"")',
                   valid_tax, f'=IF(AND(ISNUMBER(J{n}),ISNUMBER(K{n})),J{n}*K{n}/100,"")',
                   valid_freight, f'=IF(AND(AD{n}="Supplier quoted",ISNUMBER(J{n}),ISNUMBER(L{n}),ISNUMBER(M{n})),J{n}+L{n}+M{n},"")',
                   safe_text(r["lead_time"]), safe_text(r["validity"]), safe_text(r["source"]), safe_text(r["verification"] or "Pending engineer verification"), qty_check[n - 2],
                   "ELIGIBLE" if eligible else "HOLD", safe_text("; ".join(blockers)),
                   safe_text(r["tax_basis"]), safe_text(r["tax_source"]), safe_text(r["tax_date"]), safe_text(r["tax_jurisdiction"]), safe_text(r["tax_effective_date"]), safe_text(r["tax_publisher"]), safe_text(r["tax_applicability"]), safe_text(r["tax_confidence"]),
                   safe_text(r["freight_basis"] or "Pending"), safe_text(r["freight_source"]), safe_text(r["freight_date"]), safe_text(r["freight_scope"]), safe_text(r["freight_publisher"]), safe_text(r["freight_inclusions"]), safe_text(r["freight_exclusions"]), safe_text(r["freight_confidence"]),
                   f'=IF(AND(ISNUMBER(J{n}),ISNUMBER(K{n}),ISNUMBER(L{n}),ISNUMBER(M{n}),OR(AD{n}="Carrier published",AD{n}="Web benchmark estimate",AD{n}="Engineer allowance estimate")),J{n}+L{n}+M{n},"")',
                   "PRELIMINARY" if preliminary[n - 2] else "HOLD", safe_text("; ".join(preliminary_blockers[n - 2]))])
    widths(ql)

    cc = wb.create_sheet("Commercial Comparison")
    header(cc, ["boq_ref", "supplier", "compliance", "currency", "supplier_quoted_delivered_total", "comparable_note", "qty_check", "rank_basis", "rank_flag", "estimated_delivered_cost_not_for_supplier_ranking",
                "preliminary_basis", "preliminary_flag_not_for_award"])
    refs = sorted({r["boq_ref"] for r in lines}); next_row = 2  # tracked manually: ws.max_row is O(n) in openpyxl
    by_ref = {}
    for n, r in enumerate(lines, start=2): by_ref.setdefault(r["boq_ref"], []).append((n, r))
    curmap = {}
    for r in lines: curmap.setdefault(r["boq_ref"], set()).add(cur_of(r))
    for ref in refs:
        grp = sorted(by_ref[ref], key=lambda t: cur_of(t[1]))
        base = next_row; ranges = {}
        for k, (n, r) in enumerate(grp):
            cur_ = cur_of(r)
            ranges.setdefault(cur_, [base + k, base + k])[1] = base + k
        for k_, (n, r) in enumerate(grp):
            ok = r["compliance"].strip().lower() == "comply"; qok = eligibility[n - 2]; row = base + k_
            cur_ = cur_of(r); a0, b0 = ranges[cur_]
            priced = num(r["qty"]) is not None and num(r["unit_rate"]) is not None
            note = "Eligible for comparison after all gates passed" if qok and priced else "HOLD — " + "; ".join([x for x in ["technical status not Comply" if not ok else "", "commercial validation failed" if not qok else "", "price missing" if not priced else ""] if x])
            basis = f"=IF(AND('Quotation Lines'!T{n}=\"ELIGIBLE\",ISNUMBER('Quotation Lines'!N{n})),'Quotation Lines'!N{n},\"\")"
            suffix = "; not comparable across currencies" if len(curmap[ref]) > 1 else ""
            flag = f"=IF(AND(ISNUMBER(H{row}),COUNT(H{a0}:H{b0})>=2),IF(H{row}=MIN(H{a0}:H{b0}),\"LOWEST compliant in \"&D{row}&\"{suffix}\",\"\"),\"\")"
            pbasis = (f"=IF(AND('Quotation Lines'!AM{n}=\"PRELIMINARY\",ISNUMBER('Quotation Lines'!J{n}),ISNUMBER('Quotation Lines'!L{n}),"
                      f"ISNUMBER('Quotation Lines'!M{n})),'Quotation Lines'!J{n}+'Quotation Lines'!L{n}+'Quotation Lines'!M{n},\"\")")
            pflag = (f"=IF(AND(ISNUMBER(K{row}),COUNT(K{a0}:K{b0})>=2),IF(K{row}=MIN(K{a0}:K{b0}),"
                     f"\"LOWEST (preliminary - evidence incomplete, not for award) in \"&D{row}&\"{suffix}\",\"\"),\"\")")
            cc.append([safe_text(ref), safe_text(r["supplier"]), safe_text(r["compliance"]), safe_text(r["currency"]), f"='Quotation Lines'!N{n}", note, qty_check[n - 2], basis, flag, f"='Quotation Lines'!AL{n}", pbasis, pflag])
        cc.append([])
        next_row = base + len(grp) + 1
    cur = {}
    for r in lines:
        if cur_of(r): cur.setdefault(r["boq_ref"], set()).add(cur_of(r))
    for ref, c in cur.items():
        if len(c) > 1: bad.append((ref, f"mixed currencies {sorted(c)} — no conversion applied; supply a sourced rate"))
    # Repeated project/supplier-level evidence gaps are reported once, not once per BOQ line.
    bad = list(dict.fromkeys(bad))
    widths(cc)

    ex = wb.create_sheet("Exceptions & Clarifications")
    header(ex, ["ref", "issue", "required_action", "owner", "status"])
    for r in load(a.exceptions): ex.append([safe_text(r.get(k, "")) for k in ["ref", "issue", "required_action", "owner", "status"]])
    for ref, msg in bad: ex.append([f"AUTO-{ref}", msg, "Engineer to resolve", "", "Open"])
    for n, r in enumerate(lines, start=2):
        if not qty_ok[n - 2] and not qty_check[n - 2].startswith("Qty not numeric"):
            ex.append([f"AUTO-QTY-{n}", safe_text(f"{r['supplier']} / {r['boq_ref']}: {qty_check[n - 2]} (offer qty {r['qty']} {r['unit']})"), "Align quantity with BOQ/RFQ basis or request a re-quote; excluded from LOWEST flag", "", "Open"])
        if r["compliance"].strip().lower() != "comply":
            ex.append([f"AUTO-TBE-{n}", safe_text(f"{r['supplier']} / {r['boq_ref']}: compliance '{r['compliance']}'"), "Close TBE before commercial ranking", "", "Open"])
    widths(ex)

    rec = load(a.reconciliation)
    if rec:
        rs = wb.create_sheet("Reconciliation"); header(rs, list(rec[0].keys())); [rs.append([safe_text(v) for v in r.values()]) for r in rec]; widths(rs)
    ev = wb.create_sheet("Assumptions & Evidence")
    header(ev, ["boq_ref", "supplier", "parameter", "value", "classification", "jurisdiction_or_route", "source_url_or_reference", "publisher_or_provider", "date_checked", "effective_date", "scope_and_applicability", "assumptions_inclusions_exclusions", "confidence", "notes"])
    seen_tax_evidence = set(); seen_freight_evidence = set()
    for r in lines:
        tax_key = tuple(r[k].strip() for k in ("tax_pct", "tax_basis", "tax_source", "tax_date", "tax_jurisdiction", "tax_effective_date", "tax_publisher", "tax_applicability", "tax_confidence"))
        if any(tax_key) and tax_key not in seen_tax_evidence:
            seen_tax_evidence.add(tax_key)
            ev.append([safe_text(r["boq_ref"]), safe_text(r["supplier"]), "Tax rate", r["tax_pct"], safe_text(r["tax_basis"]), safe_text(r["tax_jurisdiction"]), safe_text(r["tax_source"]), safe_text(r["tax_publisher"]), safe_text(r["tax_date"]), safe_text(r["tax_effective_date"]), safe_text(r["tax_applicability"]), "", safe_text(r["tax_confidence"] or "Unverified"), "Deduplicated identical tax evidence; verify scope before reuse"])
        freight_key = tuple(r[k].strip() for k in ("freight", "freight_basis", "freight_source", "freight_date", "freight_scope", "freight_publisher", "freight_inclusions", "freight_exclusions", "freight_confidence"))
        if any(freight_key) and freight_key not in seen_freight_evidence:
            seen_freight_evidence.add(freight_key)
            ev.append([safe_text(r["boq_ref"]), safe_text(r["supplier"]), "Freight", r["freight"], safe_text(r["freight_basis"] or "Pending"), safe_text(r["freight_scope"]), safe_text(r["freight_source"]), safe_text(r["freight_publisher"]), safe_text(r["freight_date"]), "", safe_text(r["freight_scope"]), "Inclusions: " + r["freight_inclusions"] + "; Exclusions: " + r["freight_exclusions"], safe_text(r["freight_confidence"] or "Unverified"), "Only Supplier quoted freight can qualify for supplier-quote LOWEST ranking"])
    widths(ev)

    wb.save(a.o); print(f"Saved {a.o}; {len(bad)} data issue(s) logged")

if __name__ == "__main__":
    main()
