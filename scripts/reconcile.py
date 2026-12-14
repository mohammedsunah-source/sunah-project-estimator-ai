#!/usr/bin/env python3
"""Drawing-to-BOQ reconciliation (screening only; not contractual entitlement).

Usage: reconcile.py boq.csv takeoff.csv -o reconciliation.csv [--tolerance 5]
boq.csv columns:     item_id,description,unit,qty
takeoff.csv columns: item_id,unit,qty,evidence   (dxf_takeoff.py output is accepted)
Variance = (drawing - BOQ) / BOQ * 100; the denominator is the BOQ quantity.
The tolerance is a provisional screening threshold, never an acceptance criterion:
use the contract/BOQ-preamble value when one exists.
Statuses: Matched - tolerance screen | Review Required | Unit mismatch |
          Potential missing BOQ item | Potential drawing omission | BOQ qty missing
Original BOQ rows are never modified. Duplicate IDs are reported, not merged.
Item IDs are matched after trimming surrounding whitespace only (case is significant).
Several takeoff rows for one item (e.g. one layer per floor) are summed only when every row
is accepted (no rejected/held status), numeric and non-negative, in the same canonical unit
with the same measurement semantics, and comes from a different layer. Otherwise the item is
reported as "Multiple takeoff rows" with the reason, and nothing is compared.
"""
import argparse, csv, sys, math, re, os
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unit_registry import canonical_unit

THOUSANDS = re.compile(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?")

def safe(value):
    """Neutralize spreadsheet formula payloads while preserving plain numeric values."""
    s = "" if value is None else str(value)
    stripped = s.lstrip()
    lead = stripped[:1]
    numeric_text = stripped[:-1] if stripped.endswith("%") else stripped
    try:
        numeric = math.isfinite(float(numeric_text))
    except (ValueError, TypeError):
        numeric = False
    if lead in ("=", "@") or (lead in ("+", "-") and not numeric):
        return "'" + s
    return s

def load(p):
    with open(p, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))

def num(x):
    """Strict numeric parser; accept US thousands, reject ambiguous decimal commas."""
    s = str(x).replace("\u00a0", "").replace(" ", "").strip()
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

REJECTED_MARKERS = ("rejected", "unverified", "partial", "not measured",
                    "unsupported", "failed", "mapping-dependent", "hold")

def merge_takeoff_rows(rows):
    """Sum several takeoff rows for one item, or return (None, reason)."""
    units = {canonical_unit(r.get("unit")) for r in rows}
    if None in units or len(units) != 1:
        return None, "Takeoff rows use different or unrecognised units: not summed"
    sems = {str(r.get("measurement_semantics", "") or "").strip().lower() for r in rows}
    measures = {str(r.get("measure", "") or "").strip().lower() for r in rows}
    if len(sems) != 1 or len(measures) != 1:
        return None, "Takeoff rows have different measures/semantics: not summed"
    for r in rows:
        st = str(r.get("status", "") or "").lower()
        if any(m in st for m in REJECTED_MARKERS):
            return None, f"A takeoff row has status '{r.get('status')}': resolve it before summing"
    layers = [str(r.get("layer", "") or "").strip() for r in rows]
    if any(layers) and len(set(layers)) != len(layers):
        return None, "The same layer appears in more than one takeoff row: possible double count, not summed"
    total = 0.0
    for r in rows:
        q = num(r.get("qty"))
        if q is None or q < 0:
            return None, "A takeoff row quantity is missing, non-numeric or negative: not summed"
        total += q
    first = rows[0]
    merged = {"unit": first.get("unit"), "qty": repr(round(total, 6)), "status": "",
              "measure": first.get("measure", ""), "measurement_semantics": first.get("measurement_semantics", ""),
              "evidence": " + ".join(str(r.get("evidence", "") or r.get("layer", "")) for r in rows)}
    note = f"Drawing qty is the sum of {len(rows)} takeoff rows ({', '.join(l for l in layers if l) or 'layers not stated'}); confirm no overlap. "
    return merged, note

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("boq"); ap.add_argument("takeoff"); ap.add_argument("-o", required=True)
    ap.add_argument("--tolerance", type=float, default=5.0, help="provisional screening %% (default 5)")
    a = ap.parse_args()
    if not math.isfinite(a.tolerance) or a.tolerance < 0:
        raise SystemExit("--tolerance must be a finite non-negative percentage.")
    boq, tk = load(a.boq), load(a.takeoff)
    for label, rows, required in [
        ("BOQ", boq, {"item_id", "description", "unit", "qty"}),
        ("Takeoff", tk, {"item_id", "unit", "qty"}),
    ]:
        if rows and not required.issubset(rows[0].keys()):
            raise SystemExit(f"{label} CSV missing required columns: {sorted(required - set(rows[0].keys()))}")
    # Stray spaces from spreadsheet exports must not turn one item into a false
    # "omission" plus a false "missing BOQ item". Only outer whitespace is trimmed.
    for rows in (boq, tk):
        for r in rows: r["item_id"] = (r.get("item_id") or "").strip()
    dup = {k for k, n in Counter(r["item_id"] for r in boq).items() if n > 1}
    tkd = {}
    for r in tk: tkd.setdefault(r["item_id"], []).append(r)
    boq_ids = {r["item_id"] for r in boq}
    out = []
    for r in boq:
        i = r["item_id"]; bq = num(r["qty"]); t = tkd.get(i)
        row = {"item_id": i, "description": r["description"], "boq_unit": r["unit"], "boq_qty": r["qty"],
               "drawing_unit": "", "drawing_qty": "", "variance_pct": "", "status": "", "evidence": "", "action": ""}
        if i in dup:
            row.update(status="Duplicate BOQ item ID", action="Resolve duplicate ID before reconciling")
        elif not t:
            row.update(status="Potential drawing omission", action="No takeoff for this BOQ item: confirm scope/mapping")
        else:
            merge_note = ""
            if len(t) > 1:
                merged, reason = merge_takeoff_rows(t)
                if merged is None:
                    row.update(status="Multiple takeoff rows", action=reason)
                    out.append(row)
                    continue
                t, merge_note = merged, reason
            else:
                t = t[0]
            row["evidence"] = t.get("evidence", "")
            source_status = str(t.get("status", "") or "").strip()
            semantics = str(t.get("measurement_semantics", "") or "").strip().lower()
            measure = str(t.get("measure", "") or "").strip().lower()

            # A numeric cell is not sufficient evidence: honor explicit rejection
            # and mapping-review states emitted by the takeoff stage.
            rejected_markers = REJECTED_MARKERS
            if source_status and any(marker in source_status.lower() for marker in rejected_markers):
                row.update(status="Drawing measurement not accepted",
                           action=f"Takeoff status is '{source_status}'; resolve its review/rejection before comparison")
            # A closed DXF polygon's geometric area is not automatically duct
            # developed sheet area. Never compare it under that semantic label.
            elif measure == "area" and semantics in {"developed_surface_area", "duct_developed_area",
                                                       "developed_sheet_area"}:
                row.update(status="Measurement semantics mismatch",
                           action="DXF polygon area is not proof of duct developed area; use perimeter × centerline length and account for fittings separately")
            else:
                row.update(drawing_unit=t["unit"], drawing_qty=t["qty"])
                dq = num(t["qty"])
                boq_unit = canonical_unit(r["unit"])
                takeoff_unit = canonical_unit(t["unit"])
                if not boq_unit or not takeoff_unit or boq_unit != takeoff_unit:
                    row.update(status="Unit mismatch", action="Apply a documented conversion; do not compare raw numbers")
                elif dq is None:
                    row.update(status="Drawing qty invalid/missing", action="Takeoff quantity must be finite numeric")
                elif dq < 0:
                    row.update(status="Negative drawing quantity", action="Resolve invalid negative quantity")
                elif bq is None:
                    row.update(status="BOQ qty missing", action="Confirm finite numeric BOQ quantity")
                elif bq < 0:
                    row.update(status="Negative BOQ quantity", action="Resolve invalid negative quantity")
                elif bq == 0:
                    row.update(status="Zero BOQ quantity", action="Confirm zero quantity; percentage variance is undefined")
                else:
                    v = (dq - bq) / bq * 100
                    row["variance_pct"] = f"{v:+.2f}"
                    if abs(v) <= a.tolerance:
                        row.update(status="Matched - tolerance screen", action="Confirm spec/unit/system boundary")
                    else:
                        row.update(status="Review Required", action=f"Outside ±{a.tolerance:g}% screen: engineer review")
            if merge_note:
                row["action"] = merge_note + row["action"]
        out.append(row)
    for i, t in tkd.items():
        if i not in boq_ids:
            for r in t:
                out.append({"item_id": i, "description": "(not in BOQ)", "boq_unit": "", "boq_qty": "",
                            "drawing_unit": r["unit"], "drawing_qty": r["qty"], "variance_pct": "",
                            "status": "Potential missing BOQ item", "evidence": r.get("evidence", ""),
                            "action": "Scope exception: verify contract responsibility; not an approved variation"})
    cols = ["item_id", "description", "boq_unit", "boq_qty", "drawing_unit", "drawing_qty",
            "variance_pct", "status", "evidence", "action"]
    with open(a.o, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
        for record in out:
            w.writerow({k: safe(v) for k, v in record.items()})
    for k, n in Counter(r["status"] for r in out).items(): print(f"{n:>3}  {k}")

if __name__ == "__main__":
    main()
