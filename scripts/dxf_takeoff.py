#!/usr/bin/env python3
"""Dependency-free ASCII DXF inspector and layer-based takeoff for the SUNAH skill.

Usage:
  dxf_takeoff.py inspect drawing.dxf [--json]
  dxf_takeoff.py takeoff drawing.dxf mapping.csv -o takeoff.csv

mapping.csv columns: layer,item_id,measure,unit,confidence,note
  measure: length | count | area   (area = closed polylines only, net plan area)
Lengths are centerline/entity length in drawing units converted to metres using
$INSUNITS (override with --units-per-m). Nothing is inferred from layer names:
only layers listed in the engineer-approved mapping are quantified.
Text, attributes, dimensions and leaders are annotation: ignored, not counted as unsupported.
Limitations (reported, never hidden): arcs/splines/ellipses/hatches, bulged
polyline segments and binary DXF/DWG are not measured; INSERT blocks are counted,
not exploded; XREFs are not followed.
"""
import argparse, csv, json, math, sys, re
from datetime import date
from collections import defaultdict

INSUNITS_TO_M = {1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0, 7: 1000.0, 3: 1609.344}
ANNOTATION = {"TEXT", "MTEXT", "ATTRIB", "ATTDEF", "DIMENSION", "LEADER", "MLEADER", "VIEWPORT"}  # carry no quantity; ignored, not "unsupported"
UNIT_NAMES = {0: "unitless", 1: "in", 2: "ft", 3: "mi", 4: "mm", 5: "cm", 6: "m", 7: "km"}

def read_pairs(path):
    with open(path, "rb") as fh:
        head = fh.read(22)
    if head.startswith(b"AutoCAD Binary DXF"):
        raise SystemExit("Binary DXF not supported: export ASCII DXF.")
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    if len(lines) % 2:
        raise SystemExit(f"Malformed DXF: odd number of group-code/value lines ({len(lines)}).")
    for i in range(0, len(lines), 2):
        try:
            code = int(lines[i].strip())
        except ValueError:
            raise SystemExit(f"Malformed DXF group code at line {i+1}: {lines[i]!r}")
        yield code, lines[i + 1].strip()

def parse(path):
    header, entities = {}, []
    section = None
    cur = None
    last_var = None
    in_poly = None
    for code, val in read_pairs(path):
        if code == 0:
            if val == "SECTION":
                section = "?"
            elif val == "ENDSEC":
                section = None
            cur = None
            if section == "ENTITIES" and val not in ("SECTION", "ENDSEC", "EOF"):
                cur = {"type": val, "layer": "0", "data": []}
                if val == "VERTEX" and in_poly is not None:
                    in_poly["verts"].append(cur); cur["_vertex"] = True
                else:
                    entities.append(cur)
                if val == "POLYLINE":
                    cur["verts"] = []; in_poly = cur
                if val == "SEQEND":
                    in_poly = None
            continue
        if section == "?" and code == 2:
            section = val; continue
        if section == "HEADER":
            if code == 9: last_var = val
            elif last_var and code == 70: header[last_var] = int(val); last_var = None
            continue
        if cur is not None:
            if code == 8: cur["layer"] = val
            cur["data"].append((code, val))
    return header, [e for e in entities if e["type"] != "SEQEND"]

def f(x): return float(x)

def lw_points(e):
    """Return vertices (x, y, bulge), with bulge attached to its start vertex."""
    pts, closed, x = [], False, None
    pending_bulge = 0.0
    for c, v in e["data"]:
        if c == 70: closed = bool(int(v) & 1)
        elif c == 10:
            x = f(v); pending_bulge = 0.0
        elif c == 20 and x is not None:
            pts.append((x, f(v), pending_bulge)); x = None
        elif c == 42:
            if pts:
                px, py, _ = pts[-1]; pts[-1] = (px, py, f(v))
            else:
                pending_bulge = f(v)
    return pts, closed

def _segment_length(a, b):
    chord = math.dist(a[:2], b[:2])
    bulge = a[2] if len(a) > 2 else 0.0
    if not math.isfinite(chord) or not math.isfinite(bulge):
        raise SystemExit("DXF contains non-finite geometry.")
    if abs(bulge) < 1e-12: return chord
    return chord * (1.0 + bulge * bulge) * math.atan(abs(bulge)) / abs(bulge)

def poly_len(pts, closed):
    if len(pts) < 2: return 0.0
    n = sum(_segment_length(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    if closed and len(pts) > 2: n += _segment_length(pts[-1], pts[0])
    return n

def area(pts):
    """Absolute polygon area including circular-segment correction for bulges."""
    if len(pts) < 3: return 0.0
    a2 = 0.0
    for i, p0 in enumerate(pts):
        p1 = pts[(i + 1) % len(pts)]
        a2 += p0[0] * p1[1] - p1[0] * p0[1]
        b = p0[2] if len(p0) > 2 else 0.0
        chord = math.dist(p0[:2], p1[:2])
        if abs(b) > 1e-12 and chord:
            theta = 4.0 * math.atan(b)
            radius = chord * (1.0 + b*b) / (4.0 * abs(b))
            a2 += radius * radius * (theta - math.sin(theta))
    return abs(a2) / 2.0

def measure(e):
    """Return dict(length, area, count, unsupported, warn, key) in drawing units."""
    t = e["type"]; d = e["data"]
    if t == "LINE":
        g = {}
        for c, v in d: g.setdefault(c, v)
        p1 = (f(g.get(10, 0)), f(g.get(20, 0)), f(g.get(30, 0)))
        p2 = (f(g.get(11, 0)), f(g.get(21, 0)), f(g.get(31, 0)))
        if not all(math.isfinite(v) for v in (*p1, *p2)):
            raise SystemExit("DXF LINE contains non-finite coordinates.")
        return dict(length=math.dist(p1, p2), key=("LINE", tuple(sorted((p1, p2)))))
    if t == "LWPOLYLINE":
        g = {}
        for c, v in d: g.setdefault(c, v)
        try:
            normal = tuple(float(g.get(c, default)) for c, default in ((210, 0), (220, 0), (230, 1)))
        except ValueError:
            raise SystemExit("DXF LWPOLYLINE contains an invalid extrusion vector.")
        if not all(math.isfinite(v) for v in normal) or any(abs(a-b) > 1e-9 for a,b in zip(normal, (0.0,0.0,1.0))):
            return dict(unsupported=True)
        pts, closed = lw_points(e)
        r = dict(length=poly_len(pts, closed), key=("LW", tuple(pts), closed))
        if closed and len(pts) > 2: r["area"] = area(pts)
        return r
    if t == "POLYLINE":
        flags = next((int(v) for c, v in d if c == 70), 0)
        # 3D polylines, polygon meshes and polyface meshes need dedicated
        # 3D/topology handling; do not silently flatten them into 2D lengths.
        if flags & (8 | 16 | 64):
            return dict(unsupported=True)
        pts = []
        for v in e.get("verts", []):
            g = {}
            for c, val in v["data"]: g.setdefault(c, val)
            bulge = f(g.get(42, 0))
            if abs(bulge) > 1e-12:
                return dict(unsupported=True)
            pts.append((f(g.get(10, 0)), f(g.get(20, 0)), 0.0))
        closed = bool(flags & 1)
        r = dict(length=poly_len(pts, closed), key=("PL", tuple(pts), closed))
        if closed and len(pts) > 2: r["area"] = area(pts)
        return r
    if t == "INSERT":
        g = {}
        for c, v in d: g.setdefault(c, v)
        transform = tuple((c, g.get(c, "0")) for c in (10,20,30,41,42,43,44,45,50,70,71,210,220,230))
        try:
            numeric = [float(v) for c, v in transform]
            columns = int(float(g.get(70, 1)))
            rows = int(float(g.get(71, 1)))
        except (ValueError, OverflowError):
            raise SystemExit("DXF INSERT contains an invalid transform or array count.")
        if not all(math.isfinite(v) for v in numeric):
            raise SystemExit("DXF INSERT contains non-finite transform values.")
        if columns < 1 or rows < 1:
            raise SystemExit("DXF INSERT array row/column counts must be positive integers.")
        return dict(count=columns * rows, block=g.get(2, "?"), key=("INS", g.get(2), transform))
    if t in ANNOTATION:
        return dict(annotation=True, key=None)
    if t in ("CIRCLE", "POINT"):
        return dict(count=1, key=(t, tuple(v for c, v in d if c in (10, 20))))
    return dict(unsupported=True, key=None)

def summarize(entities):
    layers = defaultdict(lambda: defaultdict(float))
    seen = set(); dups = defaultdict(int); warns = defaultdict(set); uns = defaultdict(int)
    blocks = defaultdict(lambda: defaultdict(int)); paper = defaultdict(int)
    for e in entities:
        L = e["layer"]
        # Group code 67=1 identifies paper-space entities. Never mix sheet/layout
        # geometry with model-space quantities; it can be plotted at a different scale.
        if any(c == 67 and str(v).strip() == "1" for c, v in e["data"]):
            paper[L] += 1
            continue
        m = measure(e)
        if m.get("annotation"): continue
        if m.get("unsupported"):
            uns[(L, e["type"])] += 1; continue
        k = (L, m["key"])
        if k in seen:
            dups[L] += 1; continue          # duplicate geometry is skipped and reported
        seen.add(k)
        s = layers[L]
        s["entities"] += 1; s["length"] += m.get("length", 0); s["area"] += m.get("area", 0)
        s["count"] += m.get("count", 0)
        if "block" in m: blocks[L][m["block"]] += 1
        if "warn" in m: warns[L].add(m["warn"])
    return layers, dups, warns, uns, blocks, paper

def scale(header, override):
    if override is not None:
        if not math.isfinite(override) or override <= 0:
            raise SystemExit("--units-per-m must be a finite positive number.")
        return 1.0 / override, "override"
    u = header.get("$INSUNITS", 0)
    if u in INSUNITS_TO_M: return INSUNITS_TO_M[u], UNIT_NAMES.get(u)
    return None, UNIT_NAMES.get(u, str(u))

def cmd_inspect(a):
    header, ents = parse(a.dxf)
    layers, dups, warns, uns, blocks, paper = summarize(ents)
    sc, un = scale(header, a.units_per_m)
    out = {"file": a.dxf, "insunits": un, "metres_per_unit": sc,
           "layers": {L: {k: round(v, 3) for k, v in s.items()} for L, s in layers.items()},
           "duplicate_entities_skipped": dict(dups),
           "unsupported_entities": {f"{L}:{t}": n for (L, t), n in uns.items()},
           "warnings": {L: sorted(w) for L, w in warns.items()},
           "blocks": {L: dict(b) for L, b in blocks.items()},
           "paper_space_entities_ignored": dict(paper)}
    if sc is None:
        out["warning_units"] = "Drawing units unknown ($INSUNITS missing/0): confirm units before using any length."
    if a.json: print(json.dumps(out, indent=2)); return
    print(f"File: {a.dxf}\nDrawing units: {un}  (metres per unit: {sc})")
    if sc is None: print("!! " + out["warning_units"])
    print(f"{'Layer':<24}{'Ents':>6}{'Length(du)':>14}{'Area(du2)':>14}{'Count':>7}")
    for L, s in sorted(layers.items()):
        print(f"{L:<24}{int(s['entities']):>6}{s['length']:>14.2f}{s['area']:>14.2f}{int(s['count']):>7}")
    for k, v in out.items():
        if k in ("duplicate_entities_skipped", "unsupported_entities", "warnings", "paper_space_entities_ignored") and v: print(k, v)

def _norm_unit(value):
    return re.sub(r"[\s._-]+", "", (value or "").strip().lower()).replace("²", "2").replace("³", "3")

LENGTH_UNITS = {"m", "lm", "metre", "metres", "meter", "meters"}
AREA_UNITS = {"m2", "sqm", "sqmtr", "squaremetre", "squaremetres", "squaremeter", "squaremeters"}
COUNT_UNITS = {"no", "nos", "ea", "each", "pc", "pcs", "unit", "units", "nr"}
DUCT_TERMS = ("duct", "ductwork", "airduct", "مجرى", "دكت", "dct", "sheet metal", "sheetmetal", "unfolded", "developed surface")

def validate_mapping(m, line_no):
    layer = (m.get("layer") or "").strip()
    item_id = (m.get("item_id") or "").strip()
    measure = (m.get("measure") or "").strip().lower()
    unit = _norm_unit(m.get("unit"))
    semantic = (m.get("measurement_semantics") or "").strip().lower()
    if not layer or not item_id:
        raise SystemExit(f"Mapping row {line_no}: layer and item_id are required.")
    allowed = {"length": LENGTH_UNITS, "area": AREA_UNITS, "count": COUNT_UNITS}
    if measure not in allowed:
        raise SystemExit(f"Mapping row {line_no}: unsupported measure {measure!r}.")
    if unit not in allowed[measure]:
        raise SystemExit(f"Mapping row {line_no}: unit {m.get('unit')!r} is incompatible with measure={measure!r}; expected a recognized {measure} unit.")
    if measure == "area":
        if semantic != "plan_polygon_area":
            raise SystemExit(f"Mapping row {line_no}: area requires measurement_semantics=plan_polygon_area. Developed duct surface area is not calculated by this DXF parser.")
        label = (layer + " " + item_id + " " + (m.get("note") or "")).lower()
        if any(term in label for term in DUCT_TERMS):
            raise SystemExit(f"Mapping row {line_no}: duct-related area is blocked. Plan polygon area cannot represent developed sheet-metal surface area.")
    elif semantic and semantic not in ({"centerline_length", "developed_centerline_length"} if measure == "length" else {"equipment_count", "fixture_count", "block_count"}):
        raise SystemExit(f"Mapping row {line_no}: measurement_semantics {semantic!r} is incompatible with measure={measure!r}.")
    confidence = (m.get("confidence") or "").strip().lower()
    if confidence and confidence not in {"low", "medium", "high"}:
        raise SystemExit(f"Mapping row {line_no}: confidence must be low, medium, or high; free-text verification claims are prohibited.")
    approver = (m.get("mapping_approved_by") or "").strip()
    approved_at = (m.get("mapping_approved_at") or "").strip()
    revision = (m.get("mapping_revision") or "").strip()
    approval_declared = bool(approver and approved_at and revision)
    if approval_declared:
        try: date.fromisoformat(approved_at)
        except ValueError: raise SystemExit(f"Mapping row {line_no}: mapping_approved_at must be YYYY-MM-DD.")
    return approval_declared

def cmd_takeoff(a):
    header, ents = parse(a.dxf)
    layers, dups, warns, uns, blocks, paper = summarize(ents)
    sc, un = scale(header, a.units_per_m)
    if sc is None:
        raise SystemExit("Drawing units unknown: re-run with --units-per-m after confirming units.")
    rows = []
    with open(a.mapping, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or not {"layer", "item_id", "measure", "unit"}.issubset(set(reader.fieldnames)):
            raise SystemExit("Mapping CSV requires columns: layer,item_id,measure,unit.")
        for line_no, m in enumerate(reader, start=2):
            approved = validate_mapping(m, line_no)
            L = m["layer"].strip(); s = layers.get(L)
            notes = []
            if s is None:
                unsupported_here = [(t, n) for (UL, t), n in uns.items() if UL == L]
                if paper.get(L):
                    rows.append({**m, "qty": "", "status": "Paper-space only — not measured",
                                 "notes": f"{paper[L]} paper-space entities excluded; no model-space geometry on this layer"})
                elif unsupported_here:
                    note = "; ".join(f"{n} unsupported {t} entities NOT measured" for t, n in unsupported_here)
                    rows.append({**m, "qty": "", "status": "Partial — review", "notes": note})
                else:
                    rows.append({**m, "qty": "", "status": "Layer not found in drawing", "notes": ""})
                continue
            meas = m["measure"].strip().lower()
            if meas == "length": q = s["length"] * sc
            elif meas == "area": q = s["area"] * sc * sc
            elif meas == "count": q = s["count"]
            else: raise SystemExit(f"Unknown measure {meas!r} for layer {L}")
            if dups.get(L): notes.append(f"{dups[L]} duplicate entities skipped")
            if paper.get(L): notes.append(f"{paper[L]} paper-space entities excluded")
            if warns.get(L): notes += sorted(warns[L])
            for (UL, t), n in uns.items():
                if UL == L: notes.append(f"{n} unsupported {t} entities NOT measured")
            if not approved:
                notes.append("Mapping approval not evidenced: mapping_approved_by, mapping_approved_at and mapping_revision are required for approval status")
            status = ("Measured (mapping approval declared; engineer review still required)" if approved else "Unverified mapping — review")
            if any("NOT measured" in n for n in notes): status = "Partial — review"
            rows.append({"layer": L, "item_id": m["item_id"], "measure": meas, "measurement_semantics": m.get("measurement_semantics", ""), "unit": m["unit"],
                         "confidence": m.get("confidence", ""), "mapping_approved_by": m.get("mapping_approved_by", ""),
                         "mapping_approved_at": m.get("mapping_approved_at", ""), "mapping_revision": m.get("mapping_revision", ""),
                         "qty": round(q, 3), "status": status,
                         "notes": "; ".join(notes), "evidence": f"{a.dxf}:{L} ({un})"})
    cols = ["item_id", "layer", "measure", "measurement_semantics", "unit", "qty", "confidence", "mapping_approved_by", "mapping_approved_at", "mapping_revision", "status", "notes", "evidence"]
    with open(a.o, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    print(f"Wrote {len(rows)} rows to {a.o}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); sp = p.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("inspect"); i.add_argument("dxf"); i.add_argument("--json", action="store_true"); i.add_argument("--units-per-m", type=float)
    t = sp.add_parser("takeoff"); t.add_argument("dxf"); t.add_argument("mapping"); t.add_argument("-o", required=True); t.add_argument("--units-per-m", type=float)
    a = p.parse_args()
    {"inspect": cmd_inspect, "takeoff": cmd_takeoff}[a.cmd](a)
