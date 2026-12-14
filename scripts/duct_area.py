#!/usr/bin/env python3
"""Developed sheet-metal surface takeoff from DXF duct centerlines.

Only explicitly sized straight duct runs are quantified. Fittings, transitions,
insulation and wastage remain separate/unmeasured unless separately engineered.

Size tags read from layer names / size_text are millimetres with 3-4 digits:
  rectangular  D-800x500, DUCT_800X500 (layer); 800×500 also accepted in size_text
  round        D-500 (whole layer name), or an explicit marker: Ø500, DIA500, DIA 500
A bare number after DUCT (e.g. M-DUCT-2024) is not a size. Sizes below 100 mm or in
other units must be given explicitly in the mapping (width_mm/height_mm/diameter_mm).

Ducts drawn as two parallel edge lines (double-line) instead of a centerline would
double the length. When parallel overlapping segments are found at an offset equal
to a duct dimension (±5 %), the row is HELD unless the mapping declares
duct_representation=centerline (an engineer's explicit declaration, reported as such).

Closed polylines are outlines (a duct plan outline, a flattened sheet panel, a room), never
centerlines: their perimeter is not a run length. They are excluded from the length and
disclosed; a layer that holds only closed outlines is left unmeasured.
"""
import argparse
import bisect
import csv
import math
import re
import sys
from collections import defaultdict

import dxf_takeoff as dxf

RECT = re.compile(r"(?:^|[^A-Z0-9.])(?:D|DUCT)[-_ ]*(\d{3,4})\s*[xX×]\s*(\d{3,4})(?:$|[^0-9.])", re.I)
RECT_TEXT = re.compile(r"(?:^|[^A-Z0-9.])(?:(?:D|DUCT)[-_ ]*)?(\d{3,4})\s*[xX×]\s*(\d{3,4})(?:$|[^0-9.])", re.I)  # size_text only
CIRC_MARKED = re.compile(r"(?:^|[^A-Z0-9])(?:Ø|⌀|DIA\.?)[-_ ]*(\d{3,4})(?:$|[^0-9.])", re.I)
CIRC_LAYER = re.compile(r"D[-_ ]?(\d{3,4})", re.I)   # whole layer name only, e.g. D-500
DOUBLE_LINE_TOL = 0.05        # relative tolerance on the edge offset vs duct dimension
PARALLEL_SIN = 1e-3           # |sin(angle)| below which two segments count as parallel
DUCT_TERMS = ("duct", "ductwork", "airduct", "مجرى", "دكت", "dct", "sheet metal")

def dimensions(row):
    """Return (shape, dimensions in mm, source); never infer size from geometry."""
    layer = (row.get("layer") or "").strip()
    for source, value in (("layer", layer), ("size_text", row.get("size_text") or "")):
        text = value.strip()
        m = (RECT if source == "layer" else RECT_TEXT).search(text)
        if m:
            w, h = map(int, m.groups())
            if w <= 0 or h <= 0: return None
            return ("rect", (w, h), source)
        m = CIRC_MARKED.search(text) or (CIRC_LAYER.fullmatch(text) if source == "layer" else None)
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

def _segments(m, scale):
    """Straight segments (metres) of a measured LINE/polyline key; arcs are skipped."""
    key = m.get("key") or ()
    if not key: return []
    if key[0] == "LINE":
        (a, b) = key[1]
        return [((a[0]*scale, a[1]*scale), (b[0]*scale, b[1]*scale))]
    if key[0] in ("LW", "PL"):
        pts, closed = key[1], key[2]
        seq = list(pts) + ([pts[0]] if closed and len(pts) > 2 else [])
        return [((p[0]*scale, p[1]*scale), (q[0]*scale, q[1]*scale))
                for p, q in zip(seq, seq[1:]) if not (len(p) > 2 and abs(p[2]) > 1e-12)]
    return []

def double_line_pairs(segments, offsets_m, tol=DOUBLE_LINE_TOL):
    """Count parallel, overlapping segment pairs whose separation matches a duct dimension.

    That is the signature of a duct drawn by its two edges instead of its centerline.
    Segments are grouped by direction and sorted by perpendicular offset, so the check
    is O(n log n) rather than all pairs.
    """
    groups = defaultdict(list)
    for (x1, y1), (x2, y2) in segments:
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length <= 0: continue
        ux, uy = dx / length, dy / length
        if ux < -1e-12 or (abs(ux) <= 1e-12 and uy < 0): ux, uy = -ux, -uy
        angle = round(math.degrees(math.atan2(uy, ux)) * 2) / 2   # 0.5° bins
        nx, ny = -uy, ux
        t1, t2 = sorted((x1 * ux + y1 * uy, x2 * ux + y2 * uy))
        groups[angle].append((x1 * nx + y1 * ny, t1, t2, ux, uy))
    found = 0
    for angle, segs in groups.items():
        candidates = segs + [s for a in (angle - 0.5, angle + 0.5) for s in groups.get(a, [])]
        candidates.sort()
        keys = [c[0] for c in candidates]
        for c, t1, t2, ux, uy in segs:
            for target in offsets_m:
                lo = bisect.bisect_left(keys, c + target * (1 - tol))
                hi = bisect.bisect_right(keys, c + target * (1 + tol))
                for c2, s1, s2, vx, vy in candidates[lo:hi]:
                    if abs(ux * vy - uy * vx) > PARALLEL_SIN: continue
                    if min(t2, s2) - max(t1, s1) > 0:
                        found += 1; break
    return found

def safe_csv_value(value):
    if isinstance(value, str) and value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
        return "'" + value
    return value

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
            total, seen, unsupported, fitting_count, closed_outlines = 0.0, set(), [], 0, 0
            segments = []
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
                if "area" in m:
                    # Closed outline: its perimeter is not a centerline length.
                    closed_outlines += 1; continue
                key = (layer, m.get("key"))
                if key in seen: continue
                seen.add(key)
                total += m["length"] * scale
                segments.extend(_segments(m, scale))
            length_m = total
            p = perimeter(shape, vals)
            qty = p * length_m
            notes = [f"size read from {size_source}", "calculated from centerline length × duct perimeter", "engineer review required"]
            if unsupported: notes.append("unsupported geometry not measured: " + ",".join(sorted(set(unsupported))))
            if fitting_count: notes.append(f"{fitting_count} INSERT fitting/block instances excluded; measure separately")
            if closed_outlines:
                notes.append(f"{closed_outlines} closed polyline outline(s) excluded: a closed outline's perimeter is not a duct centerline length")
            status = "Calculated from tag — engineer review required"
            if unsupported: status = "Partial — review; unsupported geometry excluded"
            if closed_outlines: status = "Partial — review; closed outline geometry excluded"
            representation = (row.get("duct_representation") or "").strip().lower()
            offsets = sorted({v / 1000.0 for v in vals})
            pairs = double_line_pairs(segments, offsets)
            if pairs and representation != "centerline":
                qty = ""
                status = "Hold — possible double-line duct drawing; centerline not confirmed"
                notes.append(f"{pairs} parallel overlapping segment pair(s) offset by a duct dimension: the layer may show duct "
                             "edges, which would double the length. Provide a centerline layer, or declare "
                             "duct_representation=centerline in the mapping after checking the drawing")
            elif pairs:
                notes.append(f"{pairs} parallel segment pair(s) at a duct-dimension offset; centerline representation declared "
                             "in mapping (duct_representation=centerline) — engineer declaration, not verified by the tool")
            if length_m <= 0:
                qty = ""
                status = ("Unmeasured — layer holds closed outlines only, no centerline geometry" if closed_outlines
                          else "Unmeasured — no supported centerline geometry")
            common = {"duct_shape": "rectangular" if shape=="rect" else "round", "max_dimension_mm": max(vals),
                      "width_mm": vals[0] if shape=="rect" else "", "height_mm": vals[1] if shape=="rect" else "", "diameter_mm": vals[0] if shape=="round" else "",
                      "centerline_length_m": round(length_m,6), "perimeter_m": round(p,6), "qty": round(qty,6) if qty != "" else "",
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
    cols=["item_id","layer","measure","measurement_semantics","unit","duct_shape","max_dimension_mm","width_mm","height_mm","diameter_mm","centerline_length_m","perimeter_m","qty","basis","status","evidence"]
    with open(a.o,"w",encoding="utf-8",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=cols,extrasaction="ignore"); w.writeheader()
        for row in rows: w.writerow({k:safe_csv_value(v) for k,v in row.items()})
    print(f"Wrote {len(rows)} duct-area rows to {a.o}")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
