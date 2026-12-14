#!/usr/bin/env python3
"""Developed sheet-metal surface takeoff from DXF duct centerlines.

Only explicitly sized straight duct runs are quantified. Fittings, transitions,
insulation and wastage remain separate/unmeasured unless separately engineered.

Size tags read from layer names / size_text are millimetres with 3-4 digits:
  rectangular  D-800x500, DUCT_800X500 (layer); 800×500 also accepted in size_text
  round        D-500 (whole layer name), or an explicit marker: Ø500, DIA500, DIA 500
A bare number after DUCT (e.g. M-DUCT-2024) is not a size.

Size from drawing labels: set size_source=text_labels and label_max_distance_mm (and
optionally label_layer) in the mapping. Each centerline takes the size of the label(s)
within that distance (%%c is read as Ø). Labels are TEXT/MTEXT (insertion point), MLEADER
and LEADER+MTEXT (arrowhead point) and tag-block attributes (block insertion point); results are one row per size
(item_id@800x500). Centerlines with no label, or labels of different sizes in range, are
reported as item_id@UNSIZED and never given a guessed size.

Fittings: INSERT blocks on a duct layer are reported as item_id@FIT:<block> rows with their
count. Area is calculated only from an approved table passed with --fittings
(block_name,size,area_m2_each,source,approval_status); otherwise the rows stay Pending. Sizes below 100 mm or in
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

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dxf_takeoff as dxf

from common import formula_safe_cell as safe_csv_value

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

def parallel_pairs(segments, ranges_m):
    """Parallel, overlapping segment pairs whose perpendicular spacing lies in one of the
    (low, high) ranges (metres). Returns (pair count, indices of segments in a pair).

    Segments are grouped by direction and sorted by perpendicular offset, so the search
    is O(n log n) rather than all pairs.
    """
    groups = defaultdict(list)
    for idx, ((x1, y1), (x2, y2)) in enumerate(segments):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length <= 0: continue
        ux, uy = dx / length, dy / length
        if ux < -1e-12 or (abs(ux) <= 1e-12 and uy < 0): ux, uy = -ux, -uy
        angle = round(math.degrees(math.atan2(uy, ux)) * 2) / 2   # 0.5° bins
        nx, ny = -uy, ux
        t1, t2 = sorted((x1 * ux + y1 * uy, x2 * ux + y2 * uy))
        groups[angle].append((x1 * nx + y1 * ny, t1, t2, ux, uy, idx))
    found, members = 0, set()
    for angle, segs in groups.items():
        candidates = segs + [s for a in (angle - 0.5, angle + 0.5) for s in groups.get(a, [])]
        candidates.sort()
        keys = [c[0] for c in candidates]
        for c, t1, t2, ux, uy, i in segs:
            hit = False
            for lo_m, hi_m in ranges_m:
                lo = bisect.bisect_left(keys, c + lo_m)
                hi = bisect.bisect_right(keys, c + hi_m)
                for c2, s1, s2, vx, vy, j in candidates[lo:hi]:
                    if j == i or abs(ux * vy - uy * vx) > PARALLEL_SIN: continue
                    if min(t2, s2) - max(t1, s1) > 0:
                        members.update((i, j)); hit = True; break
                if hit: break
            found += hit
    return found, members

def double_line_pairs(segments, offsets_m, tol=DOUBLE_LINE_TOL):
    """Count parallel, overlapping segment pairs whose separation matches a duct dimension.

    That is the signature of a duct drawn by its two edges instead of its centerline.
    """
    return parallel_pairs(segments, [(o * (1 - tol), o * (1 + tol)) for o in offsets_m])[0]

# Air-system tags written in duct labels ("400x400 SA"). Words map to the same codes.
SYSTEM_CODES = {"SA": "SA", "RA": "RA", "EA": "EA", "FA": "FA", "OA": "OA", "TA": "TA",
                "SUPPLY": "SA", "RETURN": "RA", "EXHAUST": "EA", "EXTRACT": "EA", "FRESH": "FA", "OUTSIDE": "OA", "TRANSFER": "TA"}
# A tag stands alone ("SA") or is fused with a duct word ("SARISER", "RADUCT"); "SAND" is not a tag.
SYSTEM_TAG = re.compile(r"(?<![A-Z0-9])(" + "|".join(sorted(SYSTEM_CODES, key=len, reverse=True))
                        + r")(?=RISER|DUCT|MAIN|BRANCH|DROP|(?![A-Z0-9]))")
MIN_EDGE_SPACING_M = 0.08     # below this, parallel lines are line weight / detail, not duct edges

def label_system(text):
    """System code(s) named in a label: one code, None when untagged, or 'MIXED'."""
    codes = {SYSTEM_CODES[m] for m in SYSTEM_TAG.findall(text.upper())}
    return None if not codes else (codes.pop() if len(codes) == 1 else "MIXED")

def _inside(pt, poly, tol):
    """Point inside or within tol of a closed polygon (ray casting + edge distance)."""
    x, y = pt; inside = False
    n = len(poly)
    for k in range(n):
        (x1, y1), (x2, y2) = poly[k], poly[(k + 1) % n]
        if _point_segment_distance(x, y, ((x1, y1), (x2, y2))) <= tol: return True
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside

def split_symbols(ents, scale, tol=0.002):
    """Separate a duct layer's entities into centerline candidates, closed outlines and
    symbol linework (open lines whose every vertex lies inside a closed outline on the
    same layer, e.g. the X of a diffuser square). Returns (open, closed_count, symbol_count)."""
    polys, open_ents = [], []
    for e in ents:
        m = dxf.measure(e)
        if "area" in m and "length" in m:
            key = m.get("key") or ()
            if key and key[0] in ("LW", "PL"):
                polys.append([(p[0] * scale, p[1] * scale) for p in key[1]])
            else:
                polys.append(None)
        else:
            open_ents.append((e, m))
    closed = len(polys); polys = [q for q in polys if q and len(q) >= 3]
    keep, symbols = [], 0
    for e, m in open_ents:
        segs = _segments(m, scale) if "length" in m else []
        pts = [p for sg in segs for p in sg]
        if pts and polys and any(all(_inside(p, q, tol) for p in pts) for q in polys):
            symbols += 1; continue
        keep.append(e)
    return keep, closed, symbols

TEXT_FORMAT = re.compile(r"\\[A-Za-z][^;\\]*;|\\[A-Za-z]")

def label_text(ent):
    """Plain text of a TEXT/MTEXT entity: MTEXT formatting removed, %%c read as Ø."""
    parts = [v for c, v in ent["data"] if c == 3] + [v for c, v in ent["data"] if c == 1]
    text = "".join(parts).replace("\\P", " ").replace("\\~", " ")
    text = TEXT_FORMAT.sub("", text).replace("{", "").replace("}", "")
    return re.sub(r"%%[cC]", "Ø", text).strip()

def label_size(text):
    """Duct size written in a drawing label (mm, 3-4 digits), or None."""
    m = RECT_TEXT.search(text)
    if m:
        w, h = map(int, m.groups())
        return ("rect", (w, h)) if w > 0 and h > 0 else None
    m = CIRC_MARKED.search(text)
    if m and int(m.group(1)) > 0:
        return ("round", (int(m.group(1)),))
    return None

def _point_segment_distance(px, py, seg):
    (x1, y1), (x2, y2) = seg
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

def size_key(shape, vals):
    return f"{vals[0]}x{vals[1]}" if shape == "rect" else f"Ø{vals[0]}"

def load_fittings(path):
    """Approved fitting developed-area table: block_name,size,area_m2_each,source,approval_status.

    size is a duct size key (800x500, Ø500) or * for any size. Values must come from an
    approved fabrication/project source; none are embedded in this tool.
    """
    if not path: return None
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        need = {"block_name", "size", "area_m2_each", "source", "approval_status"}
        if not reader.fieldnames or not need.issubset(reader.fieldnames):
            raise ValueError(f"{path}: fittings table requires columns {', '.join(sorted(need))}.")
        table = []
        for n, r in enumerate(reader, 2):
            try:
                area = float(r["area_m2_each"])
            except (TypeError, ValueError):
                raise ValueError(f"{path}:{n}: area_m2_each must be numeric.")
            if not math.isfinite(area) or area <= 0:
                raise ValueError(f"{path}:{n}: area_m2_each must be finite and positive.")
            if not (r.get("block_name") or "").strip() or not (r.get("size") or "").strip() or not (r.get("source") or "").strip():
                raise ValueError(f"{path}:{n}: block_name, size and source are required.")
            table.append({**r, "area": area, "block_key": r["block_name"].strip().casefold(),
                          "size_key": r["size"].strip().replace("X", "x").replace("×", "x")})
        return table

def fitting_rows(row, path, layer, blocks, size, dims, table):
    """One row per fitting block type; area only from one exact approved table row."""
    out = []
    for block, count in sorted(blocks.items()):
        base = {**row, "item_id": f"{row['item_id'].strip()}@FIT:{block}", "fitting_block": block, "fitting_count": count,
                "centerline_length_m": "", "perimeter_m": "", "basis": "fitting count × approved area per fitting",
                **dims}
        if table is None:
            out.append({**base, "qty": "", "area_each_m2": "", "status": "Pending — fitting counted; no fitting area table supplied (--fittings)",
                        "evidence": f"{path}:{layer}; {count} INSERT '{block}'"})
            continue
        matches = [t for t in table if t["block_key"] == block.casefold() and t["size_key"] in {size, "*"}]
        exact = [t for t in matches if t["size_key"] == size] or matches
        if len(exact) != 1:
            why = "no matching row" if not exact else "ambiguous matching rows"
            out.append({**base, "qty": "", "area_each_m2": "", "status": f"Pending — {why} in fitting table for '{block}' size {size or 'unknown'}",
                        "evidence": f"{path}:{layer}; {count} INSERT '{block}'"})
            continue
        t = exact[0]
        if (t.get("approval_status") or "").strip().casefold() != "approved":
            out.append({**base, "qty": "", "area_each_m2": t["area"], "status": "Pending — fitting table row is not approved",
                        "evidence": f"{path}:{layer}; {count} INSERT '{block}'; source={t['source']}"})
            continue
        out.append({**base, "qty": round(count * t["area"], 6), "area_each_m2": t["area"],
                    "status": "Calculated from approved fitting table — engineer review required",
                    "evidence": f"{path}:{layer}; {count} INSERT '{block}' × {t['area']} m² ({t['source']}); fitting area is a declared table value"})
    return out

def _layer_entities(entities, layer):
    return [e for e in entities if e["layer"] == layer and not any(c == 67 and str(v).strip() == "1" for c, v in e["data"])]

def evaluate(row, path, layer, ents, shape, vals, size_source, scale, unit_name):
    """Developed area of one duct size from the given entities (the original per-row logic)."""
    total, seen, unsupported, closed_outlines = 0.0, set(), [], 0
    segments = []; blocks = defaultdict(int)
    keep, _, symbol_lines = split_symbols(ents, scale)
    keep_ids = {id(e) for e in keep}
    for ent in ents:
        m = dxf.measure(ent)
        if "length" in m and "area" not in m and id(ent) not in keep_ids:
            continue      # symbol linework inside a closed outline (counted in symbol_lines)
        if m.get("annotation"): continue
        if m.get("unsupported"):
            unsupported.append(ent["type"]); continue
        if "block" in m:
            blocks[m["block"]] += int(m.get("count", 1)); continue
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
    fitting_count = sum(blocks.values())
    length_m = total
    p = perimeter(shape, vals)
    qty = p * length_m
    notes = [f"size read from {size_source}", "calculated from centerline length × duct perimeter", "engineer review required"]
    if unsupported: notes.append("unsupported geometry not measured: " + ",".join(sorted(set(unsupported))))
    if fitting_count: notes.append(f"{fitting_count} INSERT fitting/block instances excluded; reported as separate fitting rows")
    if closed_outlines:
        notes.append(f"{closed_outlines} closed polyline outline(s) excluded: a closed outline's perimeter is not a duct centerline length")
    if symbol_lines:
        notes.append(f"{symbol_lines} line(s) lying inside closed outlines excluded as symbol linework (e.g. diffuser crosses)")
    status = "Calculated from tag — engineer review required" if size_source != "text_label" else "Calculated from text label — engineer review required"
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
    return {**row, **common}, blocks

def _first_xy(data, xcode=10, ycode=20):
    x = y = None
    for c, v in data:
        if c == xcode and x is None: x = v
        elif c == ycode and x is not None and y is None: y = v; break
    try:
        return float(x), float(y)
    except (TypeError, ValueError):
        return None

def _mleader_parts(ent):
    """Text, text location and arrowhead points of an MLEADER (DXF group-code structure).

    CONTEXT_DATA{ (300) holds the MText content (304) and text location (12/22); each
    LEADER_LINE{ (304 marker) starts with its vertices (10/20), the first being the
    arrowhead, which is the point the label refers to.
    """
    depth, text, loc, arrows, line_open = [], [], None, [], False
    xs = None
    for c, v in ent["data"]:
        if c in (300, 302) and v.endswith("{"):
            depth.append(v); continue
        if c == 304 and v == "LEADER_LINE{":
            depth.append(v); line_open = True; continue
        if c in (301, 303, 305) and v == "}":
            if depth: depth.pop()
            continue
        top = depth[-1] if depth else ""
        if top == "CONTEXT_DATA{":
            if c == 304: text.append(v)
            elif c == 12: xs = v
            elif c == 22 and xs is not None and loc is None:
                try: loc = (float(xs), float(v))
                except ValueError: pass
        elif top == "LEADER_LINE{" and line_open:
            if c == 10: xs = v
            elif c == 20 and xs is not None:
                try: arrows.append((float(xs), float(v)))
                except ValueError: pass
                line_open = False
    return " ".join(text), loc, arrows

def collect_labels(entities, label_layer, scale):
    """Duct size labels on label_layer as (x, y, size, system) points in metres.

    TEXT/MTEXT: insertion point. MLEADER: each arrowhead (text location if it has no leader
    line). LEADER + MTEXT annotation: the leader's first vertex. ATTRIB of a tag block: the
    block insertion point. Returns labels, counts per kind, and the ids of tag INSERTs.
    """
    clean = lambda s: label_text({"data": [(1, s)]})
    labels, stats, tag_inserts = [], {"read": defaultdict(int), "unreadable_mleader": 0}, set()
    on_layer = _layer_entities(entities, label_layer)
    by_handle, attrib_owner, current = {}, {}, None
    for e in entities:
        for c, v in e["data"]:
            if c == 5: by_handle[v] = e; break
        # ATTRIBs follow their INSERT (66=1) in the file, up to SEQEND.
        if e["type"] == "INSERT":
            current = e if any(c == 66 and str(v).strip() == "1" for c, v in e["data"]) else None
        elif e["type"] == "ATTRIB":
            if current is not None: attrib_owner[id(e)] = current
        else:
            current = None
    def add(x, y, size, kind, text):
        x, y = x * scale, y * scale
        if math.isfinite(x) and math.isfinite(y):
            labels.append((x, y, size, label_system(text))); stats["read"][kind] += 1
    leader_texts = set()
    for e in on_layer:
        if e["type"] == "LEADER":
            ann = next((v for c, v in e["data"] if c == 340), None)
            mt = by_handle.get(ann)
            pt = _first_xy(e["data"])
            if mt is not None and pt and mt["type"] == "MTEXT":
                txt = label_text(mt); size = label_size(txt)
                if size:
                    add(pt[0], pt[1], size, "LEADER", txt); leader_texts.add(id(mt))
    for e in on_layer:
        if e["type"] in ("TEXT", "MTEXT"):
            if id(e) in leader_texts: continue
            txt = label_text(e); size = label_size(txt); pt = _first_xy(e["data"])
            if size and pt: add(pt[0], pt[1], size, e["type"], txt)
        elif e["type"] in ("MULTILEADER", "MLEADER"):
            text, loc, arrows = _mleader_parts(e)
            if not text.strip():
                stats["unreadable_mleader"] += 1; continue
            txt = clean(text); size = label_size(txt)
            if not size: continue
            for x, y in (arrows or ([loc] if loc else [])):
                add(x, y, size, "MLEADER", txt)
        elif e["type"] == "ATTRIB":
            txt = clean(next((v for c, v in e["data"] if c == 1), "")); size = label_size(txt)
            if not size: continue
            owner = by_handle.get(next((v for c, v in e["data"] if c == 330), None))
            if owner is None or owner["type"] != "INSERT": owner = attrib_owner.get(id(e))
            pt = _first_xy(owner["data"]) if owner is not None and owner["type"] == "INSERT" else _first_xy(e["data"])
            if owner is not None and owner["type"] == "INSERT": tag_inserts.add(id(owner))
            if pt: add(pt[0], pt[1], size, "ATTRIB", txt)
    return labels, stats, tag_inserts

def by_text_labels(row, path, layer, entities, scale, unit_name):
    """Split a duct layer into size groups using the nearest size labels.

    Each centerline entity takes the size of the label(s) within label_max_distance_mm.
    No label -> unsized; labels of different sizes in range -> ambiguous. Unsized and
    ambiguous lengths are reported, never assigned a guessed size.

    label_system (SA, RA, EA, FA, OA, TA) restricts the labels to that air system; labels
    naming another system are ignored and counted. Without it, labels of more than one
    system hold the sized rows. A size group whose lines form parallel pairs at a duct
    dimension used on the drawing, or closer than the labelled size allows, is held as a
    possible double-line (edge) drawing. Closed outlines and symbol linework inside them
    are excluded and disclosed.
    """
    item = row["item_id"].strip()
    try:
        maxd = float(row.get("label_max_distance_mm") or "")
    except ValueError:
        maxd = float("nan")
    if not math.isfinite(maxd) or maxd <= 0:
        return [{**row, "qty": "", "status": "Rejected — size_source=text_labels requires a positive label_max_distance_mm",
                 "evidence": f"{path}:{layer}"}], {}
    wanted = (row.get("label_system") or "").strip().upper()
    if wanted and wanted not in SYSTEM_CODES:
        return [{**row, "qty": "", "status": "Rejected — label_system must be one of SA, RA, EA, FA, OA, TA",
                 "evidence": f"{path}:{layer}; label_system={wanted!r}"}], {}
    wanted = SYSTEM_CODES.get(wanted, "")
    maxd_m = maxd / 1000.0
    label_layer = (row.get("label_layer") or "").strip() or layer
    all_labels, label_stats, tag_inserts = collect_labels(entities, label_layer, scale)
    systems_seen = sorted({lb[3] for lb in all_labels if lb[3]})
    if wanted:
        labels = [lb for lb in all_labels if lb[3] in (None, wanted)]
        other_system = len(all_labels) - len(labels)
        untagged = sum(1 for lb in labels if lb[3] is None)
    else:
        labels, other_system, untagged = all_labels, 0, 0
    layer_ents = _layer_entities(entities, layer)
    candidates, closed_outlines, symbol_lines = split_symbols(layer_ents, scale)
    candidate_ids = {id(e) for e in candidates}
    groups = defaultdict(list); other = []
    unsized_len = ambiguous_len = 0.0; used = set()
    seg_owner, all_segs = [], []
    for e in layer_ents:
        m = dxf.measure(e)
        if id(e) not in candidate_ids or "length" not in m or "area" in m or m.get("unsupported") or m.get("annotation"):
            if "length" not in m or m.get("unsupported") or m.get("annotation"):
                other.append(e)
            continue
        segs = _segments(m, scale)
        for sg in segs:
            all_segs.append(sg); seg_owner.append(id(e))
        sizes = {}
        for i, (x, y, size, _sys) in enumerate(labels):
            d = min((_point_segment_distance(x, y, sg) for sg in segs), default=float("inf"))
            if d <= maxd_m:
                sizes[size] = True; used.add(i)
        if len(sizes) == 1:
            groups[next(iter(sizes))].append(e)
        elif not sizes:
            unsized_len += m["length"] * scale
        else:
            ambiguous_len += m["length"] * scale
    # Double-line screen over the whole layer: spacing equal to any duct dimension written
    # on the drawing (not only the label this run took), so a wrong label cannot hide it.
    drawing_dims = sorted({v / 1000.0 for lb in all_labels for v in lb[2][1]})
    _, members = parallel_pairs(all_segs, [(o * (1 - DOUBLE_LINE_TOL), o * (1 + DOUBLE_LINE_TOL)) for o in drawing_dims])
    paired_ents = {seg_owner[i] for i in members}
    representation = (row.get("duct_representation") or "").strip().lower()
    mixed = not wanted and len(systems_seen) > 1
    out = []
    for (shape, vals), ents in sorted(groups.items(), key=lambda kv: size_key(*kv[0])):
        r, _ = evaluate({**row, "item_id": f"{item}@{size_key(shape, vals)}"}, path, layer, ents, shape, vals, "text_label", scale, unit_name)
        notes = []
        segs = [sg for en in ents for sg in _segments(dxf.measure(en), scale)]
        # Two separate ducts of this size cannot run closer than its smaller dimension.
        too_close, _ = parallel_pairs(segs, [(MIN_EDGE_SPACING_M, min(vals) / 1000.0 * (1 - DOUBLE_LINE_TOL))])
        in_pairs = sum(1 for en in ents if id(en) in paired_ents)
        if representation != "centerline" and r["qty"] != "" and (in_pairs or too_close):
            r["qty"] = ""
            r["status"] = "Hold — possible double-line duct drawing; centerline not confirmed"
            if in_pairs:
                notes.append(f"{in_pairs} line(s) of this group run parallel to another line on the layer at a spacing equal to a duct "
                             f"dimension written on the drawing ({', '.join(f'{d*1000:g}' for d in drawing_dims)} mm): they may be duct "
                             "edges, which doubles the length and can mean the label belongs to another duct")
            if too_close:
                notes.append(f"{too_close} parallel line pair(s) closer than {min(vals):g} mm, the smaller labelled dimension: two "
                             "ducts of this size cannot run that close, so the lines are likely edges or the label is wrong")
        if mixed:
            if r["qty"] != "":
                r["status"] = "Hold — size labels of several air systems on the label layer; set label_system in the mapping"
            r["qty"] = ""
            notes.append(f"labels name systems {', '.join(systems_seen)}; without label_system a label of another system can size this run")
        if closed_outlines and r["qty"] != "":
            r["status"] = "Partial — review; closed outline geometry excluded"
        if notes:
            r["evidence"] = r.get("evidence", "") + "; " + "; ".join(notes)
        out.append(r)
    blocks = defaultdict(int)
    for e in other:
        if id(e) in tag_inserts: continue      # a size-tag block is a label, not a fitting
        m = dxf.measure(e)
        if "block" in m: blocks[m["block"]] += int(m.get("count", 1))
    if unsized_len > 0 or ambiguous_len > 0:
        out.append({**row, "item_id": f"{item}@UNSIZED", "qty": "", "centerline_length_m": round(unsized_len + ambiguous_len, 6),
                    "status": "Unmeasured — centerline without one unambiguous size label",
                    "evidence": f"{path}:{layer}; label_layer={label_layer}; max_distance={maxd:g} mm; "
                                f"{unsized_len:.3f} m with no label in range; {ambiguous_len:.3f} m with labels of different sizes in range"})
    orphan = len(labels) - len(used)
    if not groups and not out:
        out.append({**row, "qty": "", "status": "Unmeasured — no centerline geometry on layer", "evidence": f"{path}:{layer}"})
    extra = []
    if orphan:
        extra.append(f"{orphan} size label(s) on {label_layer} not within range of any centerline")
    found = ", ".join(f"{n} {k}" for k, n in sorted(label_stats["read"].items()))
    extra.append(f"size labels read: {found or 'none'}")
    if wanted:
        extra.append(f"label_system={wanted}: {other_system} label(s) of another system ignored; {untagged} label(s) without a system tag used")
    if closed_outlines:
        extra.append(f"{closed_outlines} closed outline(s) on the duct layer excluded (a closed outline's perimeter is not a centerline)")
    if symbol_lines:
        extra.append(f"{symbol_lines} line(s) lying inside closed outlines excluded as symbol linework (e.g. diffuser crosses)")
    unread = label_stats["unreadable_mleader"]
    if unread:
        extra.append(f"{unread} MLEADER(s) on {label_layer} without readable text content (block-content leaders are not read) — check them on the drawing")
    if out:
        out[0]["evidence"] = out[0].get("evidence", "") + "; " + "; ".join(extra)
    return out, blocks

def calculate(path, mapping_path, units_per_m=None, fittings_path=None):
    header, entities = dxf.parse(path)
    scale, unit_name = dxf.scale(header, units_per_m)
    if scale is None:
        raise ValueError("Drawing units unknown ($INSUNITS missing/0); duct area takeoff rejected.")
    table = load_fittings(fittings_path)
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
            layer = row["layer"].strip()
            if (row.get("size_source") or "").strip().lower() == "text_labels":
                out, blocks = by_text_labels(row, path, layer, entities, scale, unit_name)
                rows.extend(out)
                rows.extend(fitting_rows(row, path, layer, blocks, "", {}, table))
                continue
            dim = dimensions(row)
            if not dim:
                rows.append({**row, "width_mm":"", "height_mm":"", "diameter_mm":"", "centerline_length_m":"", "perimeter_m":"", "qty":"", "basis":"centerline_length", "status":"Unmeasured — explicit duct size missing", "evidence":f"{path}:{row.get('layer','')}"})
                continue
            shape, vals, size_source = dim
            r, blocks = evaluate(row, path, layer, _layer_entities(entities, layer), shape, vals, size_source, scale, unit_name)
            rows.append(r)
            dims = {k: r[k] for k in ("duct_shape", "max_dimension_mm", "width_mm", "height_mm", "diameter_mm")}
            rows.extend(fitting_rows(row, path, layer, blocks, size_key(shape, vals), dims, table))
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dxf"); p.add_argument("mapping"); p.add_argument("-o",required=True); p.add_argument("--units-per-m",type=float)
    p.add_argument("--fittings", help="approved fitting area table: block_name,size,area_m2_each,source,approval_status")
    a=p.parse_args()
    try: rows=calculate(a.dxf,a.mapping,a.units_per_m,a.fittings)
    except (ValueError, SystemExit, OSError) as e:
        print(str(e),file=sys.stderr); return 2
    cols=["item_id","layer","measure","measurement_semantics","unit","duct_shape","max_dimension_mm","width_mm","height_mm","diameter_mm","centerline_length_m","perimeter_m","fitting_block","fitting_count","area_each_m2","qty","basis","status","evidence"]
    with open(a.o,"w",encoding="utf-8",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=cols,extrasaction="ignore"); w.writeheader()
        for row in rows: w.writerow({k:safe_csv_value(v) for k,v in row.items()})
    print(f"Wrote {len(rows)} duct-area rows to {a.o}")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
