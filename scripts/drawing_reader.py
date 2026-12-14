#!/usr/bin/env python3
"""SUNAH multi-format drawing intake.

Supported readers:
  DXF (ASCII and Binary) via ezdxf
  IFC model objects and authored quantity sets via IfcOpenShell

PDF is not an accepted drawing input and is rejected. DWG, RVT and DGN
require a vendor-supported conversion/export step. This tool inventories
source geometry; it does not create approved BOQ quantities.

Coverage: annotation (TEXT, MTEXT, DIMENSION, ...) is counted separately and excluded
from the extraction ratio, which is extracted / (inspected - annotation). Fixed reader
limitations are listed under "limitations"; "warnings" holds only findings about this
file (missing units, INSERT blocks present, ...), so "complete" is reachable.
CIRCLE entities are counted (count = 1, radius reported), consistent with dxf_takeoff.py;
their circumference is not reported as a length quantity.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0"
DXF_TO_M = {1: 0.0254, 2: 0.3048, 3: 1609.344, 4: 0.001, 5: 0.01, 6: 1.0, 7: 1000.0}
FORMAT_BY_SUFFIX = {
    ".dxf": "dxf", ".ifc": "ifc",
    ".dwg": "dwg", ".rvt": "rvt", ".dgn": "dgn",
}


def detect_format(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        raise ValueError("PDF is not an accepted drawing input format; provide DXF or IFC, or convert the source drawing through a supported vendor workflow.")
    if suffix in FORMAT_BY_SUFFIX:
        return FORMAT_BY_SUFFIX[suffix]
    try:
        with path.open("rb") as stream:
            head = stream.read(32)
    except OSError as exc:
        raise ValueError(f"Cannot read source file: {exc}") from exc
    if head.startswith(b"AutoCAD Binary DXF"):
        return "dxf"
    if head.startswith(b"%PDF-"):
        raise ValueError("PDF content is not accepted as a drawing input; provide DXF or IFC, or convert the source drawing through a supported vendor workflow.")
    if head.startswith(b"ISO-10303-21"):
        return "ifc"
    raise ValueError(f"Unsupported or unrecognized drawing format: {suffix or 'no extension'}")


def _base(path: Path, fmt: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "source_file": path.name,
        "source_format": fmt,
        "status": "partial",
        "coverage": {"inspected": 0, "extracted": 0, "annotation": 0, "unsupported": 0, "failed": 0},
        "items": [],
        "warnings": [],
        "limitations": [],
    }


def _finish(result: dict[str, Any]) -> dict[str, Any]:
    c = result["coverage"]
    measurable = c["inspected"] - c["annotation"]
    c["extraction_ratio"] = round(c["extracted"] / measurable, 4) if measurable else 0.0
    if c["failed"]:
        result["status"] = "failed"
    elif c["unsupported"] or result["warnings"]:
        result["status"] = "partial"
    else:
        result["status"] = "complete"
    return result


def read_dxf(path: Path) -> dict[str, Any]:
    try:
        import ezdxf
    except ImportError as exc:
        raise RuntimeError("DXF reader dependency missing; install 'ezdxf'.") from exc
    try:
        doc = ezdxf.readfile(str(path))
    except Exception as exc:
        raise ValueError(f"DXF parse failed: {type(exc).__name__}: {exc}") from exc

    result = _base(path, "dxf")
    units_code = int(doc.header.get("$INSUNITS", 0) or 0)
    metres_per_unit = DXF_TO_M.get(units_code)
    result["units"] = {"insunits_code": units_code, "metres_per_drawing_unit": metres_per_unit}
    if metres_per_unit is None:
        result["warnings"].append("DXF units are missing or unitless; no SI conversion or BOQ takeoff is authorized.")

    model = doc.modelspace()
    types = Counter(entity.dxftype() for entity in model)
    result["entity_inventory"] = dict(sorted(types.items()))
    for entity in model:
        result["coverage"]["inspected"] += 1
        kind = entity.dxftype()
        item = {
            "source_file": path.name, "source_format": "dxf",
            "entity_id": getattr(entity.dxf, "handle", None),
            "layer": getattr(entity.dxf, "layer", "0"),
            "entity_type": kind, "space": "model",
            "measurement_status": "inventory_only",
        }
        try:
            length = None
            if kind == "LINE":
                length = entity.dxf.start.distance(entity.dxf.end)
            elif kind == "ARC":
                sweep = (float(entity.dxf.end_angle) - float(entity.dxf.start_angle)) % 360.0
                length = float(entity.dxf.radius) * math.radians(sweep)
            elif kind == "CIRCLE":
                radius = float(entity.dxf.radius)
                if not math.isfinite(radius) or radius <= 0:
                    raise ValueError("invalid circle radius")
                item["count"] = 1
                item["radius_drawing_units"] = radius
                item["measurement_status"] = "symbol_counted_review_required"
                result["coverage"]["extracted"] += 1
                result["items"].append(item)
                continue
            elif kind in {"LWPOLYLINE", "POLYLINE"}:
                if kind == "LWPOLYLINE":
                    if entity.has_arc:  # curved segments need a dedicated geometry audit
                        item["measurement_status"] = "unsupported_curved_polyline"
                        result["coverage"]["unsupported"] += 1
                        result["items"].append(item)
                        continue
                    points = [(float(p[0]), float(p[1])) for p in entity.get_points("xy")]
                    closed = bool(entity.closed)
                else:
                    if entity.is_3d_polyline or entity.is_polygon_mesh or entity.is_poly_face_mesh:
                        item["measurement_status"] = "unsupported_3d_or_mesh_polyline"
                        result["coverage"]["unsupported"] += 1
                        result["items"].append(item)
                        continue
                    points = [(float(v.dxf.location.x), float(v.dxf.location.y)) for v in entity.vertices]
                    closed = bool(entity.is_closed)
                if len(points) >= 2:
                    length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
                    if closed:
                        length += math.dist(points[-1], points[0])
                    if closed and len(points) >= 3:
                        area2 = sum(points[i][0] * points[(i+1) % len(points)][1] -
                                    points[(i+1) % len(points)][0] * points[i][1]
                                    for i in range(len(points)))
                        item["area_drawing_units2"] = abs(area2) / 2.0
            elif kind in {"TEXT", "MTEXT", "DIMENSION", "LEADER", "MLEADER", "MULTILEADER", "ATTRIB", "ATTDEF"}:
                item["measurement_status"] = "annotation_not_measured"
                result["coverage"]["annotation"] += 1
                result["items"].append(item)
                continue
            else:
                item["measurement_status"] = "inventory_only_unsupported_geometry"
                result["coverage"]["unsupported"] += 1
                result["items"].append(item)
                continue
            if length is not None and math.isfinite(length):
                item["length_drawing_units"] = length
                if metres_per_unit is not None:
                    item["length_m"] = length * metres_per_unit
                item["measurement_status"] = "geometry_measured_review_required"
                result["coverage"]["extracted"] += 1
            else:
                item["measurement_status"] = "invalid_or_empty_geometry"
                result["coverage"]["failed"] += 1
            result["items"].append(item)
        except Exception as exc:
            item["measurement_status"] = "entity_read_error"
            item["error"] = f"{type(exc).__name__}: {exc}"
            result["coverage"]["failed"] += 1
            result["items"].append(item)
    if types.get("INSERT"):
        result["warnings"].append(
            f"{types['INSERT']} INSERT block reference(s) are inventoried but not exploded; nested blocks and XREFs are not quantified."
        )
    result["limitations"].append(
        "INSERT blocks are never exploded; nested blocks and XREFs are not quantified."
    )
    result["limitations"].append(
        "Paper-space/layout entities are excluded. Duplicate/overlap detection and MEP layer mapping remain separate review steps."
    )
    return _finish(result)


PSET_LENGTH_TOL_M = 0.005     # absolute tolerance of a property-set length against geometry
PSET_LENGTH_TOL_REL = 0.02    # relative tolerance


def _segment_axis_length(shape_verts) -> float | None:
    """Length of a straight segment's tessellated body along its principal axis (metres)."""
    pts = [shape_verts[i:i + 3] for i in range(0, len(shape_verts), 3)]
    if len(pts) < 2:
        return None
    n = len(pts)
    cx = sum(p[0] for p in pts) / n; cy = sum(p[1] for p in pts) / n; cz = sum(p[2] for p in pts) / n
    c = [(p[0] - cx, p[1] - cy, p[2] - cz) for p in pts]
    cov = [[sum(a[i] * a[j] for a in c) / n for j in range(3)] for i in range(3)]
    v = [1.0, 0.7, 0.3]                       # power iteration for the dominant axis
    for _ in range(60):
        w = [sum(cov[i][j] * v[j] for j in range(3)) for i in range(3)]
        norm = math.sqrt(sum(x * x for x in w))
        if norm == 0:
            return None
        v = [x / norm for x in w]
    proj = [a[0] * v[0] + a[1] * v[1] + a[2] * v[2] for a in c]
    return max(proj) - min(proj)


def _pset_length(product, unit_scale):
    """A 'Length' property of a segment, in metres, from the first property set holding one."""
    import ifcopenshell.util.element as ue
    for pset_name, props in sorted(ue.get_psets(product, psets_only=True).items()):
        value = props.get("Length")
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0:
            size = props.get("Size")
            return float(value) * unit_scale, float(value), pset_name, size if isinstance(size, str) else None
    return None


def read_ifc(path: Path) -> dict[str, Any]:
    try:
        import ifcopenshell
        import ifcopenshell.util.unit
    except ImportError as exc:
        raise RuntimeError("IFC reader dependency missing; install 'ifcopenshell'.") from exc
    try:
        model = ifcopenshell.open(str(path))
    except Exception as exc:
        raise ValueError(f"IFC parse failed: {type(exc).__name__}: {exc}") from exc

    result = _base(path, "ifc")
    try:
        unit_scale = float(ifcopenshell.util.unit.calculate_unit_scale(model))
    except Exception:
        unit_scale = None
    result["units"] = {"project_length_unit_to_metre": unit_scale}
    if unit_scale is None:
        result["warnings"].append("IFC project length unit could not be resolved.")
    storey_by_id = {}
    for rel in model.by_type("IfcRelContainedInSpatialStructure"):
        structure = getattr(rel, "RelatingStructure", None)
        if structure and structure.is_a("IfcBuildingStorey"):
            for product in getattr(rel, "RelatedElements", []) or []:
                storey_by_id[getattr(product, "GlobalId", "")] = getattr(structure, "Name", None)

    try:
        import ifcopenshell.geom
        geom_settings = ifcopenshell.geom.settings()
        geom_settings.set("use-world-coords", True)
    except Exception:
        geom_settings = None
    pset_verified = pset_rejected = 0
    for product in model.by_type("IfcProduct"):
        if not getattr(product, "GlobalId", None):
            continue
        result["coverage"]["inspected"] += 1
        quantities = []
        for relation in getattr(product, "IsDefinedBy", []) or []:
            definition = getattr(relation, "RelatingPropertyDefinition", None)
            if not definition or not definition.is_a("IfcElementQuantity"):
                continue
            for quantity in getattr(definition, "Quantities", []) or []:
                qtype = quantity.is_a()
                value = None
                for attr in ("LengthValue", "AreaValue", "VolumeValue", "CountValue", "WeightValue", "TimeValue"):
                    if hasattr(quantity, attr):
                        value = getattr(quantity, attr)
                        break
                if value is not None:
                    quantities.append({
                        "quantity_name": getattr(quantity, "Name", None),
                        "quantity_type": qtype,
                        "value": float(value),
                        "unit_assigned": bool(getattr(quantity, "Unit", None)),
                    })
        item = {
            "source_file": path.name, "source_format": "ifc",
            "entity_id": product.GlobalId, "ifc_type": product.is_a(),
            "name": getattr(product, "Name", None),
            "object_type": getattr(product, "ObjectType", None),
            "storey": storey_by_id.get(product.GlobalId),
            "quantities": quantities,
            "measurement_status": "authored_ifc_quantities" if quantities else "object_inventory_only",
        }
        result["items"].append(item)
        if quantities:
            result["coverage"]["extracted"] += 1
            continue
        # Exporters such as Revit put segment length in a property set, not a quantity set.
        # Accept it only when it agrees with the element's own geometry; other numeric
        # properties (diameter, width, height) are not read: their units are not reliable.
        found = _pset_length(product, unit_scale) if product.is_a("IfcFlowSegment") and unit_scale else None
        if not found:
            result["coverage"]["unsupported"] += 1
            continue
        length_m, raw, pset_name, size_text = found
        item["size_text"] = size_text
        geo = None
        if geom_settings is not None:
            try:
                geo = _segment_axis_length(ifcopenshell.geom.create_shape(geom_settings, product).geometry.verts)
            except Exception as exc:
                item["geometry_error"] = f"{type(exc).__name__}: {exc}"[:200]
        item["pset_length"] = {"property_set": pset_name, "value": raw, "length_m": length_m, "geometry_length_m": geo}
        if geo is None:
            item["measurement_status"] = "pset_length_unverified_no_geometry"
            result["coverage"]["unsupported"] += 1
        elif abs(geo - length_m) <= max(PSET_LENGTH_TOL_M, PSET_LENGTH_TOL_REL * geo):
            item["quantities"] = [{"quantity_name": "Length", "quantity_type": "PropertySetLength(geometry-verified)",
                                   "value": length_m, "unit": "m", "source": pset_name, "unit_assigned": False}]
            item["measurement_status"] = "pset_length_geometry_verified_review_required"
            result["coverage"]["extracted"] += 1
            pset_verified += 1
        else:
            item["measurement_status"] = "pset_length_rejected_geometry_mismatch"
            result["coverage"]["unsupported"] += 1
            pset_rejected += 1
    result["limitations"].append(
        "IFC quantities are copied from authored quantity sets; geometry-derived quantities are not calculated. Validate unit assignments and model completeness."
    )
    result["limitations"].append(
        "For flow segments without a quantity set, a property-set 'Length' (e.g. Revit PSet_Revit_Dimensions) is used only when it "
        f"agrees with the element geometry within {PSET_LENGTH_TOL_M * 1000:g} mm or {PSET_LENGTH_TOL_REL:.0%}. Other numeric properties "
        "(diameter, width, height) are not read: exporters have stored them in other units than the project (Revit 2011 wrote "
        "diameters in feet in a metre project). Sizes are reported only as the exporter's size text."
    )
    if pset_verified or pset_rejected:
        result["warnings"].append(
            f"{pset_verified} segment length(s) taken from property sets after matching geometry; {pset_rejected} rejected "
            "because the property value disagrees with the geometry. Review before use.")
    return _finish(result)


def inspect(path: Path, fmt: str | None = None) -> dict[str, Any]:
    selected = fmt or detect_format(path)
    if selected == "pdf":
        raise ValueError("PDF is not an accepted drawing input format.")
    if selected == "dxf":
        return read_dxf(path)
    if selected == "ifc":
        return read_ifc(path)
    if selected in {"dwg", "rvt", "dgn"}:
        result = _base(path, selected)
        result["status"] = "conversion_required"
        result["conversion_guidance"] = {
            "dwg": "Export to DXF using Autodesk/ODA-supported tooling, then inspect the exported DXF.",
            "rvt": "Export IFC for model/quantity exchange, or use a Revit API/Autodesk Platform Services workflow.",
            "dgn": "Export to DXF/IFC using a Bentley/ODA-supported converter; retain the conversion log.",
        }[selected]
        result["warnings"].append("No native reader is claimed for this proprietary format.")
        return result
    raise ValueError(f"Reader not implemented for format: {selected}")


def main() -> int:
    parser = argparse.ArgumentParser(description="SUNAH multi-format drawing inventory and geometry intake.")
    parser.add_argument("drawing", type=Path)
    parser.add_argument("--format", choices=sorted(FORMAT_BY_SUFFIX.values()))
    parser.add_argument("--output", "-o", type=Path, help="Write JSON report to this path.")
    args = parser.parse_args()
    try:
        report = inspect(args.drawing, args.format)
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0 if report["status"] in {"complete", "partial", "conversion_required"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
