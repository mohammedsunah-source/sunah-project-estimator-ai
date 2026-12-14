#!/usr/bin/env python3
"""Developed sheet-metal surface takeoff from DXF duct centerlines.

Only explicitly sized straight duct runs are quantified. Fittings, transitions,
insulation and wastage remain separate/unmeasured unless separately engineered.
"""
import argparse
import csv
import math
import re
import sys
from collections import defaultdict

import dxf_takeoff as dxf

RECT = re.compile(r"(?:^|[^A-Z0-9])(?:D|DUCT)[-_ ]*(\d{2,4})\s*[xX×]\s*(\d{2,4})(?:$|[^0-9])", re.I)
CIRC = re.compile(r"(?:^|[^A-Z0-9])(?:D|DUCT)[-_ ]*(?:D|DIA|Ø)?\s*(\d{2,4})(?:$|[^0-9])", re.I)
DUCT_TERMS = ("duct", "ductwork", "airduct", "مجرى", "دكت", "dct", "sheet metal")

def dimensions(row):
    """Return (shape, dimensions in mm, source); never infer size from geometry."""
    layer = (row.get("layer") or "").strip()
    for source, value in (("layer", layer), ("size_text", row.get("size_text") or "")):
        text = value.strip()
        m = RECT.search(text)
        if m:
            w, h = map(int, m.groups())
            if w <= 0 or h <= 0: return None
            return ("rect", (w, h), source)
        m = CIRC.search(text)
        if m:
            dia = int(m.group(1))
            if dia > 0: return ("round", (dia,), source)
    try:
        w, h, dia = (row.get(k, "").strip() for k in ("width_mm", "height_mm", "diameter_mm"))
        if dia:
            n = float(dia)
            if math.isfinite(n) and n > 0: return ("round", (n,), "mapping")
        if w and h:
            x, y = float(w), float(h)
            if math.isfinite(x) and math.isfinite(y) and x > 0 and y > 0:
                return ("rect", (x, y), "mapping")
    except ValueError:
        return None
    return None

def perimeter(shape, dims_mm):
    if shape == "rect":
        w, h = dims_mm
        return 2.0 * (w + h) / 1000.0
    return math.pi * dims_mm[0] / 1000.0

def calculate(path, mapping_path, units_per_m=None):
    header, entities = dxf.parse(path)
    scale, unit_name = dxf.scale(header, units_per_m)
    if scale is None:
        raise ValueError("Drawing units unknown ($INSUNITS missing/0); duct area takeoff rejected.")
    rows = []
    with open(mapping_path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        required = {"layer", "item_id", "measure", "unit", "measurement_semantics"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("Mapping requires layer,item_id,measure,unit,measurement_semantics.")
        for n, row in enumerate(reader, 2):
            sem = (row.get("measurement_semantics") or "").strip().lower()
            label = " ".join((row.get("layer",""), row.get("item_id",""), row.get("note",""))).lower()
            ductish = any(term in label for term in DUCT_TERMS) or (row.get("layer","").upper().startswith(("D-", "DUCT-")))
            if sem != "developed_surface_area_calculated":
                if ductish and (row.get("measure") or "").lower() == "area":
                    rows.append({**row, "width_mm":"", "height_mm":"", "diameter_mm":"", "centerline_length_m":"", "perimeter_m":"", "qty":"", "basis":"", "status":"Rejected — legacy plan area semantics", "evidence":f"{path}:{row.get('layer','')}"})
                continue
            if (row.get("measure") or "").lower() != "area" or dxf._norm_unit(row.get("unit")) not in dxf.AREA_UNITS:
                raise ValueError(f"Mapping row {n}: developed duct surface area requires measure=area, unit=m2.")
            dim = dimensions(row)
            if not dim:
                rows.append({**row, "width_mm":"", "height_mm":"", "diameter_mm":"", "centerline_length_m":"", "perimeter_m":"", "qty":"", "basis":"centerline_length", "status":"Unmeasured — explicit duct size missing", "evidence":f"{path}:{row.get('layer','')}"})
                continue
            shape, vals, size_source = dim
            layer = row["layer"].strip()
            total, seen, unsupported, fitting_count = 0.0, set(), [], 0
            for ent in entities:
                if ent["layer"] != layer or any(c == 67 and str(v).strip() == "1" for c,v in ent["data"]):
                    continue
                m = dxf.measure(ent)
                if m.get("annotation"): continue
                if m.get("unsupported"):
                    unsupported.append(ent["type"]); continue
                if "block" in m:
                    fitting_count += int(m.get("count",1)); continue
                if "length" not in m:
                    continue
                key = (layer, m.get("key"))
                if key in seen: continue
                seen.add(key)
                total += m["length"] * scale
            length_m = total
            p = perimeter(shape, vals)
            qty = p * length_m
            notes = [f"size read from {size_source}", "calculated from centerline length × duct perimeter", "engineer review required"]
            if unsupported: notes.append("unsupported geometry not measured: " + ",".join(sorted(set(unsupported))))
            if fitting_count: notes.append(f"{fitting_count} INSERT fitting/block instances excluded; measure separately")
            status = "Calculated from tag — engineer review required"
            if unsupported: status = "Partial — review; unsupported geometry excluded"
            if length_m <= 0:
                qty = ""
                status = "Unmeasured — no supported centerline geometry"
            common = {"duct_shape": shape, "max_dimension_mm": max(vals),
                      "width_mm": vals[0] if shape=="rect" else "", "height_mm": vals[1] if shape=="rect" else "", "diameter_mm": vals[0] if shape=="round" else "",
                      "centerline_length_m": round(length_m,6), "perimeter_m": round(p,6), "qty": round(qty,6) if qty != "" else "",
                      "pressure_class": (row.get("pressure_class") or "").strip(),
                      "material": (row.get("material") or "").strip(),
                      "material_grade": (row.get("material_grade") or "").strip(),
                      "basis":"centerline_length × perimeter", "status":status,
                      "evidence":f"{path}:{layer}; $INSUNITS={unit_name}; size_source={size_source}; fitting_blocks_excluded={fitting_count}; {'; '.join(notes)}"}
            rows.append({**row, **common})
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dxf"); p.add_argument("mapping"); p.add_argument("-o",required=True); p.add_argument("--units-per-m",type=float)
    a=p.parse_args()
    try: rows=calculate(a.dxf,a.mapping,a.units_per_m)
    except (ValueError, SystemExit) as e:
        print(str(e),file=sys.stderr); return 2
    cols=["item_id","layer","measure","measurement_semantics","unit","duct_shape","max_dimension_mm","width_mm","height_mm","diameter_mm","centerline_length_m","perimeter_m","pressure_class","material","material_grade","qty","basis","status","evidence"]
    with open(a.o,"w",encoding="utf-8",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=cols,extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    print(f"Wrote {len(rows)} duct-area rows to {a.o}")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
