#!/usr/bin/env python3
"""Fail-closed SMACNA-referenced duct sheet mass estimator.

This tool does NOT contain or invent SMACNA thickness tables. It consumes a
project-approved schedule whose rule values and references must be transcribed
and checked by a qualified engineer against the governing licensed standard.
The recorded verification metadata is a declaration, not cryptographic proof.
"""
import argparse
import csv
import datetime as dt
import json
import math
import sys

REQUIRED_STANDARD = ("title", "edition", "source_document", "source_page", "verified_by", "verified_on")
REQUIRED_RULE = ("shape", "pressure_class", "material", "material_grade", "max_dimension_min_mm", "max_dimension_max_mm", "thickness_mm", "density_kg_m3", "table_ref")

def finite_number(value, label, *, positive=False):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{label}: numeric value required")
    if not math.isfinite(number) or (positive and number <= 0):
        raise ValueError(f"{label}: finite {'positive ' if positive else ''}number required")
    return number

def required_text(obj, key, label):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: missing {key}")
    value = value.strip()
    if value.casefold() in {"unknown", "n/a", "na", "tbd", "verified", "smacna"}:
        raise ValueError(f"{label}: non-specific {key} is not acceptable")
    return value

def validate_schedule(data):
    if not isinstance(data, dict) or not isinstance(data.get("standard"), dict) or not isinstance(data.get("rules"), list):
        raise ValueError("Schedule must contain standard object and rules array")
    std = data["standard"]
    for key in REQUIRED_STANDARD:
        required_text(std, key, "standard")
    if "smacna" not in std["title"].casefold():
        raise ValueError("standard.title must identify SMACNA explicitly")
    try:
        dt.date.fromisoformat(std["verified_on"])
    except ValueError:
        raise ValueError("standard.verified_on must be a real ISO date YYYY-MM-DD")
    if not data["rules"]:
        raise ValueError("Schedule contains no thickness rules")
    rules = []
    for index, raw in enumerate(data["rules"], 1):
        label = f"rule {index}"
        if not isinstance(raw, dict):
            raise ValueError(f"{label}: object required")
        rule = dict(raw)
        for key in REQUIRED_RULE:
            if key not in rule:
                raise ValueError(f"{label}: missing {key}")
        rule["shape"] = str(rule["shape"]).strip().lower()
        if rule["shape"] not in {"rect", "round"}:
            raise ValueError(f"{label}: shape must be rect or round")
        for key in ("pressure_class", "material", "material_grade", "table_ref"):
            rule[key] = required_text(rule, key, label)
        for key in ("max_dimension_min_mm", "max_dimension_max_mm", "thickness_mm", "density_kg_m3"):
            rule[key] = finite_number(rule[key], f"{label}.{key}", positive=True)
        if rule["max_dimension_max_mm"] <= rule["max_dimension_min_mm"]:
            raise ValueError(f"{label}: max dimension range must be increasing")
        if rule["thickness_mm"] > 25:
            raise ValueError(f"{label}: thickness exceeds validation ceiling (25 mm)")
        if not 100 <= rule["density_kg_m3"] <= 30000:
            raise ValueError(f"{label}: density outside supported physical validation range")
        rules.append(rule)
    # Ranges are half-open [min, max); overlapping selectors are ambiguous.
    for i, a in enumerate(rules):
        for b in rules[i+1:]:
            ka = tuple(str(a[k]).casefold() for k in ("shape", "pressure_class", "material", "material_grade"))
            kb = tuple(str(b[k]).casefold() for k in ("shape", "pressure_class", "material", "material_grade"))
            overlaps = max(a["max_dimension_min_mm"], b["max_dimension_min_mm"]) < min(a["max_dimension_max_mm"], b["max_dimension_max_mm"])
            if ka == kb and overlaps:
                raise ValueError("Ambiguous schedule: overlapping dimension ranges for the same selector")
    return std, rules

def load_schedule(path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read thickness schedule: {exc}")
    return validate_schedule(data)

def choose_rule(row, rules):
    shape = (row.get("duct_shape") or "").strip().lower()
    if shape not in {"rect", "round"}:
        return None, "HOLD — duct shape missing or unsupported"
    try:
        dim = finite_number(row.get("max_dimension_mm"), "max_dimension_mm", positive=True)
    except ValueError:
        return None, "HOLD — maximum duct dimension missing or invalid"
    selectors = {}
    for key in ("pressure_class", "material", "material_grade"):
        value = (row.get(key) or "").strip()
        if not value:
            return None, f"HOLD — {key} missing; no thickness may be assumed"
        selectors[key] = value.casefold()
    matches = [r for r in rules if r["shape"] == shape
               and all(str(r[k]).casefold() == selectors[k] for k in selectors)
               and r["max_dimension_min_mm"] <= dim < r["max_dimension_max_mm"]]
    if len(matches) == 1:
        return matches[0], ""
    if not matches:
        return None, "HOLD — no exact approved thickness rule matches shape, pressure, material, grade and dimension"
    return None, "HOLD — multiple thickness rules match; schedule is ambiguous"

def estimate_rows(area_rows, std, rules):
    output = []
    for line_no, row in enumerate(area_rows, 2):
        base = {k: row.get(k, "") for k in ("item_id", "layer", "duct_shape", "max_dimension_mm", "pressure_class", "material", "material_grade")}
        source_status = (row.get("status") or "").strip()
        if not source_status.startswith("Calculated from tag"):
            output.append({**base, "status": "HOLD — area takeoff status is not an accepted complete result", "area_m2": row.get("qty", ""), "thickness_mm": "", "density_kg_m3": "", "sheet_mass_kg": "", "table_ref": "", "evidence": source_status or "Missing source status"})
            continue
        if (row.get("basis") or "").strip() != "centerline_length × perimeter":
            output.append({**base, "status": "HOLD — unrecognized area calculation basis", "area_m2": row.get("qty", ""), "thickness_mm": "", "density_kg_m3": "", "sheet_mass_kg": "", "table_ref": "", "evidence": row.get("basis", "")})
            continue
        try:
            area = finite_number(row.get("qty"), f"row {line_no} area_m2", positive=True)
            length = finite_number(row.get("centerline_length_m"), f"row {line_no} centerline_length_m", positive=True)
            perimeter = finite_number(row.get("perimeter_m"), f"row {line_no} perimeter_m", positive=True)
            if not math.isclose(area, length * perimeter, rel_tol=2e-5, abs_tol=1e-6):
                raise ValueError("area does not reconcile to centerline_length_m × perimeter_m")
        except ValueError as exc:
            output.append({**base, "status": f"HOLD — invalid area evidence: {exc}", "area_m2": row.get("qty", ""), "thickness_mm": "", "density_kg_m3": "", "sheet_mass_kg": "", "table_ref": "", "evidence": source_status})
            continue
        rule, hold = choose_rule(row, rules)
        if hold:
            output.append({**base, "status": hold, "area_m2": area, "thickness_mm": "", "density_kg_m3": "", "sheet_mass_kg": "", "table_ref": "", "evidence": "No guessed thickness or weight produced"})
            continue
        mass = area * (rule["thickness_mm"] / 1000.0) * rule["density_kg_m3"]
        if not math.isfinite(mass) or mass <= 0:
            output.append({**base, "status": "HOLD — calculated mass invalid", "area_m2": area, "thickness_mm": "", "density_kg_m3": "", "sheet_mass_kg": "", "table_ref": "", "evidence": "Numerical safety check failed"})
            continue
        output.append({**base, "status": "Calculated — engineer review required", "area_m2": round(area, 6),
                       "thickness_mm": rule["thickness_mm"], "density_kg_m3": rule["density_kg_m3"], "sheet_mass_kg": round(mass, 6),
                       "table_ref": rule["table_ref"], "standard_title": std["title"], "standard_edition": std["edition"],
                       "source_document": std["source_document"], "source_page": std["source_page"],
                       "verified_by": std["verified_by"], "verified_on": std["verified_on"],
                       "evidence": "Base sheet mass only; fittings, flanges, stiffeners, reinforcement, hangers, seams and wastage excluded unless separately quantified. Schedule verification metadata is a recorded declaration, not independently authenticated."})
    return output

def safe_csv_value(value):
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value

def run(area_path, schedule_path, output_path):
    std, rules = load_schedule(schedule_path)
    with open(area_path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        required = {"item_id", "layer", "qty", "centerline_length_m", "perimeter_m", "duct_shape", "max_dimension_mm", "pressure_class", "material", "material_grade", "status", "basis"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("Area CSV missing required columns: " + ", ".join(sorted(required - set(reader.fieldnames or []))))
        rows = estimate_rows(reader, std, rules)
    fields = ["item_id", "layer", "duct_shape", "pressure_class", "material", "material_grade", "area_m2", "max_dimension_mm", "thickness_mm", "density_kg_m3", "sheet_mass_kg", "table_ref", "standard_title", "standard_edition", "source_document", "source_page", "verified_by", "verified_on", "status", "evidence"]
    with open(output_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: safe_csv_value(v) for k, v in row.items()})
    return rows

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("area_csv")
    parser.add_argument("approved_schedule_json")
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()
    try:
        rows = run(args.area_csv, args.approved_schedule_json, args.output)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    calculated = sum(1 for r in rows if r.get("sheet_mass_kg") not in ("", None))
    print(f"Wrote {len(rows)} duct mass rows: {calculated} calculated, {len(rows)-calculated} HOLD")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
