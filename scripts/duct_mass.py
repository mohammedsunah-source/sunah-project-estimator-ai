#!/usr/bin/env python3
"""Evidence-gated theoretical duct sheet mass from developed area and SMACNA lookup.

No SMACNA thickness table is embedded. The lookup must be transcribed from the
project-adopted licensed standard and approved project specification. The tool
selects only exact matching approved rows; it never interpolates or guesses.
"""
import argparse
import csv
import math
import sys

SPEC_FIELDS = {"item_id", "standard", "edition", "material", "material_grade",
               "pressure_class_pa", "construction_type", "density_kg_m3",
               "density_source", "project_spec_ref", "approval_status"}
TABLE_FIELDS = {"standard", "edition", "material", "material_grade", "pressure_class_pa",
                "shape", "construction_type", "min_dimension_mm", "max_dimension_mm",
                "gauge", "thickness_mm", "reinforcement_type", "reinforcement_spacing_mm",
                "source_table", "source_page", "approval_status"}
AREA_UNITS = {"m2", "m²", "sqm", "sq m", "square metre", "square meter"}

def number(value, field, positive=False):
    try:
        n = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{field} must be numeric.")
    if not math.isfinite(n) or (positive and n <= 0):
        raise ValueError(f"{field} must be finite" + (" and positive." if positive else "."))
    return n

def text(value, field):
    result = (value or "").strip()
    if not result:
        raise ValueError(f"{field} is required.")
    return result

def read_csv(path, required):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)):
            raise ValueError(f"{path}: duplicate CSV column names are not allowed.")
        if not fields or not required.issubset(set(fields)):
            missing = sorted(required - set(fields))
            raise ValueError(f"{path}: missing columns: {', '.join(missing)}")
        rows = []
        for line, row in enumerate(reader, 2):
            if None in row:
                raise ValueError(f"{path}:{line}: extra unlabelled CSV values.")
            rows.append(row)
        return rows

def load_specs(path):
    rows = read_csv(path, SPEC_FIELDS)
    result = {}
    for i, row in enumerate(rows, 2):
        key = text(row.get("item_id"), f"{path}:{i}: item_id")
        if key in result:
            raise ValueError(f"{path}:{i}: duplicate item_id {key!r}.")
        standard = text(row.get("standard"), f"{path}:{i}: standard")
        if "smacna" not in standard.casefold():
            raise ValueError(f"{path}:{i}: standard must explicitly identify SMACNA.")
        for field in ("edition", "material", "material_grade", "construction_type",
                      "density_source", "project_spec_ref", "approval_status"):
            text(row.get(field), f"{path}:{i}: {field}")
        pressure = number(row["pressure_class_pa"], "pressure_class_pa")
        density = number(row["density_kg_m3"], "density_kg_m3", positive=True)
        if pressure == 0:
            raise ValueError(f"{path}:{i}: pressure_class_pa must not be zero.")
        if not 100 <= density <= 30000:
            raise ValueError(f"{path}:{i}: density outside supported physical validation range.")
        result[key] = {**row, "pressure_class_pa_num": pressure, "density_kg_m3_num": density}
    return result

def load_table(path):
    rows = read_csv(path, TABLE_FIELDS)
    for i, row in enumerate(rows, 2):
        for field in ("standard", "edition", "material", "material_grade",
                      "construction_type", "gauge", "source_table", "source_page",
                      "approval_status"):
            text(row.get(field), f"{path}:{i}: {field}")
        if "smacna" not in row["standard"].casefold():
            raise ValueError(f"{path}:{i}: table standard must explicitly identify SMACNA.")
        shape = row["shape"].strip().casefold()
        if shape not in {"rectangular", "rect", "round", "circular"}:
            raise ValueError(f"{path}:{i}: unsupported shape.")
        row["shape"] = "rectangular" if shape in {"rectangular", "rect"} else "round"
        lo = number(row["min_dimension_mm"], "min_dimension_mm")
        hi = number(row["max_dimension_mm"], "max_dimension_mm")
        thick = number(row["thickness_mm"], "thickness_mm", positive=True)
        pressure = number(row["pressure_class_pa"], "pressure_class_pa")
        if lo < 0 or hi <= lo or pressure == 0:
            raise ValueError(f"{path}:{i}: invalid dimension interval or pressure class.")
        if not 0.1 <= thick <= 25:
            raise ValueError(f"{path}:{i}: thickness outside supported validation range (0.1–25 mm).")
        reinforcement = (row.get("reinforcement_type") or "").strip()
        spacing = (row.get("reinforcement_spacing_mm") or "").strip()
        if bool(reinforcement) != bool(spacing):
            raise ValueError(f"{path}:{i}: reinforcement type and spacing must be supplied together.")
        if spacing and number(spacing, "reinforcement_spacing_mm", positive=True) <= 0:
            raise ValueError(f"{path}:{i}: reinforcement spacing must be positive.")
    return rows

def duct_shape_and_dimension(row):
    status = (row.get("status") or "").strip()
    if not (status.startswith("Calculated from tag") or status.startswith("Calculated from text label")):
        return None, None
    number(row.get("qty"), "developed area", positive=True)
    dia = (row.get("diameter_mm") or "").strip()
    width = (row.get("width_mm") or "").strip()
    height = (row.get("height_mm") or "").strip()
    if dia:
        diameter = number(dia, "diameter_mm", positive=True)
        if width or height:
            raise ValueError("conflicting circular and rectangular duct dimensions.")
        shape = "round"
        if (row.get("duct_shape") or "").strip() and row["duct_shape"].strip().casefold() not in {"round", "circular"}:
            raise ValueError("duct_shape conflicts with diameter_mm.")
        return shape, diameter
    if width and height:
        w = number(width, "width_mm", positive=True)
        h = number(height, "height_mm", positive=True)
        if (row.get("duct_shape") or "").strip() and row["duct_shape"].strip().casefold() not in {"rect", "rectangular"}:
            raise ValueError("duct_shape conflicts with width_mm/height_mm.")
        return "rectangular", max(w, h)
    return None, None

def lookup(spec, shape, dimension, table):
    matches = []
    for row in table:
        selector = (
            row["standard"].strip().casefold(), row["edition"].strip().casefold(),
            row["material"].strip().casefold(), row["material_grade"].strip().casefold(),
            number(row["pressure_class_pa"], "pressure_class_pa"),
            row["shape"].strip().casefold(), row["construction_type"].strip().casefold()
        )
        target = (
            spec["standard"].strip().casefold(), spec["edition"].strip().casefold(),
            spec["material"].strip().casefold(), spec["material_grade"].strip().casefold(),
            spec["pressure_class_pa_num"], shape, spec["construction_type"].strip().casefold()
        )
        if selector != target:
            continue
        if number(row["min_dimension_mm"], "min_dimension_mm") <= dimension <= number(row["max_dimension_mm"], "max_dimension_mm"):
            matches.append(row)
    if not matches:
        return None, "Pending — no exact matching approved gauge/thickness row in supplied SMACNA lookup"
    if len(matches) > 1:
        return None, "Pending — ambiguous overlapping gauge lookup rows"
    row = matches[0]
    if row["approval_status"].strip().casefold() != "approved":
        return None, "Pending — matching gauge lookup row is not approved"
    return row, ""

def safe_csv_value(value):
    if isinstance(value, str) and value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
        return "'" + value
    return value

def calculate(area_csv, spec_csv, table_csv):
    areas = read_csv(area_csv, {"item_id", "qty", "status", "width_mm", "height_mm", "diameter_mm", "unit"})
    specs = load_specs(spec_csv)
    table = load_table(table_csv)
    id_counts = {}
    for row in areas:
        key = (row.get("item_id") or "").strip()
        id_counts[key] = id_counts.get(key, 0) + 1
    output = []
    for index, area_row in enumerate(areas, 2):
        item = (area_row.get("item_id") or "").strip()
        common = {"gauge": "", "thickness_mm": "", "density_kg_m3": "", "net_sheet_mass_kg": "",
                  "reinforcement_type": "", "reinforcement_spacing_mm": "", "mass_basis": "",
                  "mass_status": "", "mass_evidence": ""}
        def pending(reason):
            output.append({**area_row, **common, "mass_status": reason})
        if not item:
            pending("Pending — item_id is missing")
            continue
        if id_counts[item] > 1:
            pending("Pending — duplicate area item_id; split or reconcile source rows before assigning material specifications")
            continue
        if (area_row.get("unit") or "").strip().casefold() not in AREA_UNITS:
            pending("Pending — developed area unit is not m²")
            continue
        try:
            area = number(area_row.get("qty"), "developed area", positive=True)
            shape, dimension = duct_shape_and_dimension(area_row)
            if not shape:
                pending("Pending — area is partial, unmeasured or duct dimensions are missing")
                continue
            if "centerline_length_m" in area_row and "perimeter_m" in area_row:
                length = number(area_row.get("centerline_length_m"), "centerline_length_m", positive=True)
                perimeter = number(area_row.get("perimeter_m"), "perimeter_m", positive=True)
                if not math.isclose(area, length * perimeter, rel_tol=2e-5, abs_tol=1e-6):
                    pending("Pending — developed area does not reconcile to centerline length × perimeter")
                    continue
        except ValueError as exc:
            pending(f"Pending — invalid area/dimension evidence: {exc}")
            continue
        spec = specs.get(item)
        if not spec:
            pending("Pending — approved material/pressure specification missing")
            continue
        if spec["approval_status"].strip().casefold() != "approved":
            pending("Pending — material/pressure specification is not approved")
            continue
        gauge, reason = lookup(spec, shape, dimension, table)
        if not gauge:
            pending(reason)
            continue
        thickness = number(gauge["thickness_mm"], "thickness_mm", positive=True)
        density = spec["density_kg_m3_num"]
        mass = area * (thickness / 1000.0) * density
        if not math.isfinite(mass) or mass <= 0:
            pending("Pending — calculated net sheet mass is non-finite or non-positive")
            continue
        evidence = (
            f'{spec["standard"]} {spec["edition"]}; pressure={spec["pressure_class_pa"]} Pa; '
            f'material={spec["material"]} / grade={spec["material_grade"]}; '
            f'construction={spec["construction_type"]}; lookup={gauge["source_table"]}, page={gauge["source_page"]}; '
            f'project spec={spec["project_spec_ref"]}; density source={spec["density_source"]}; '
            "lookup/spec approval status is a recorded project declaration and is not independently authenticated"
        )
        output.append({**area_row, **common, "gauge": gauge["gauge"], "thickness_mm": thickness,
                       "density_kg_m3": density, "net_sheet_mass_kg": round(mass, 3),
                       "reinforcement_type": gauge["reinforcement_type"],
                       "reinforcement_spacing_mm": gauge["reinforcement_spacing_mm"],
                       "mass_basis": "developed_area_m2 × thickness_mm/1000 × density_kg_m3",
                       "mass_status": "Calculated theoretical net sheet mass — engineer review required",
                       "mass_evidence": evidence + "; excludes reinforcement mass, flanges, ties, accessories, insulation and wastage"})
    return output

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("duct_area_csv")
    parser.add_argument("material_specs_csv")
    parser.add_argument("smacna_lookup_csv")
    parser.add_argument("-o", required=True)
    args = parser.parse_args()
    try:
        rows = calculate(args.duct_area_csv, args.material_specs_csv, args.smacna_lookup_csv)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    base = ["item_id", "layer", "qty", "unit", "width_mm", "height_mm", "diameter_mm", "status",
            "gauge", "thickness_mm", "density_kg_m3", "net_sheet_mass_kg", "reinforcement_type",
            "reinforcement_spacing_mm", "mass_basis", "mass_status", "mass_evidence"]
    extra = []
    for row in rows:
        for key in row:
            if key not in base and key not in extra:
                extra.append(key)
    with open(args.o, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=base + extra, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: safe_csv_value(value) for key, value in row.items()})
    print(f"Wrote {len(rows)} duct mass rows to {args.o}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
