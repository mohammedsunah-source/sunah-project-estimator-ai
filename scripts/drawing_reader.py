#!/usr/bin/env python3
"""SUNAH multi-format drawing intake.

Supported readers:
  DXF (ASCII and Binary) via ezdxf
  PDF vector geometry via PyMuPDF (PDF point units; calibration is explicit)
  IFC model objects and authored quantity sets via IfcOpenShell

DWG, RVT and DGN are detected but intentionally require a vendor-supported
conversion/export step. Raster PDFs are inventoried, never OCR-measured.
This tool inventories source geometry; it does not create approved BOQ quantities.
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
    ".dxf": "dxf", ".pdf": "pdf", ".ifc": "ifc",
    ".dwg": "dwg", ".rvt": "rvt", ".dgn": "dgn",
}


def detect_format(path: Path) -> str:
    suffix = path.suffix.lower()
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
        return "pdf"
    if head.startswith(b"ISO-10303-21"):
        return "ifc"
    raise ValueError(f"Unsupported or unrecognized drawing format: {suffix or 'no extension'}")


def _base(path: Path, fmt: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "source_file": path.name,
        "source_format": fmt,
        "status": "partial",
        "coverage": {"inspected": 0, "extracted": 0, "unsupported": 0, "failed": 0},
        "items": [],
        "warnings": [],
    }


def _finish(result: dict[str, Any]) -> dict[str, Any]:
    c = result["coverage"]
    c["extraction_ratio"] = round(c["extracted"] / c["inspected"], 4) if c["inspected"] else 0.0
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
                length = 2.0 * math.pi * float(entity.dxf.radius)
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
            elif kind in {"TEXT", "MTEXT", "DIMENSION", "LEADER", "MLEADER", "ATTRIB", "ATTDEF"}:
                item["measurement_status"] = "annotation_not_measured"
                result["coverage"]["extracted"] += 1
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
    result["warnings"].append(
        "INSERT blocks are inventoried but not exploded; nested blocks and XREFs are not quantified."
    )
    result["warnings"].append(
        "Paper-space/layout entities are excluded. Duplicate/overlap detection and MEP layer mapping remain separate review steps."
    )
    return _finish(result)


def read_pdf(path: Path, points_per_metre: float | None = None) -> dict[str, Any]:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PDF reader dependency missing; install 'PyMuPDF'.") from exc
    if points_per_metre is not None and (not math.isfinite(points_per_metre) or points_per_metre <= 0):
        raise ValueError("--pdf-points-per-metre must be a finite positive value.")
    try:
        document = fitz.open(str(path))
    except Exception as exc:
        raise ValueError(f"PDF parse failed: {type(exc).__name__}: {exc}") from exc

    result = _base(path, "pdf")
    result["units"] = {
        "native_unit": "PDF point (1/72 inch)",
        "points_per_metre": points_per_metre,
        "calibration": "user_supplied" if points_per_metre else "not_calibrated",
    }
    result["pages"] = []
    for page_index, page in enumerate(document, start=1):
        drawings = page.get_drawings()
        images = page.get_images(full=True)
        result["pages"].append({
            "page": page_index, "vector_paths": len(drawings), "embedded_images": len(images),
            "width_pt": float(page.rect.width), "height_pt": float(page.rect.height),
        })
        for path_index, drawing in enumerate(drawings, start=1):
            result["coverage"]["inspected"] += 1
            segments = []
            unsupported_curve = False
            for command in drawing.get("items", []):
                cmd = command[0]
                if cmd == "l":
                    a, b = command[1], command[2]
                    segments.append((float(a.x), float(a.y), float(b.x), float(b.y)))
                elif cmd in {"c", "qu"}:
                    unsupported_curve = True
                elif cmd == "re":
                    rect = command[1]
                    x0, y0, x1, y1 = float(rect.x0), float(rect.y0), float(rect.x1), float(rect.y1)
                    segments.extend([
                        (x0,y0,x1,y0), (x1,y0,x1,y1),
                        (x1,y1,x0,y1), (x0,y1,x0,y0)
                    ])
                else:
                    unsupported_curve = True
            length_pt = sum(math.hypot(x2-x1, y2-y1) for x1,y1,x2,y2 in segments)
            item = {
                "source_file": path.name, "source_format": "pdf", "page": page_index,
                "entity_id": f"page-{page_index}-path-{path_index}",
                "entity_type": "vector_path", "segment_count": len(segments),
                "length_pt": length_pt,
                "measurement_status": "vector_geometry_review_required",
            }
            if points_per_metre:
                item["length_m"] = length_pt / points_per_metre
            if unsupported_curve:
                item["measurement_status"] = "partial_curve_commands_not_measured"
                result["coverage"]["unsupported"] += 1
            elif segments:
                result["coverage"]["extracted"] += 1
            else:
                item["measurement_status"] = "empty_or_non_linear_path"
                result["coverage"]["unsupported"] += 1
            result["items"].append(item)
    if not points_per_metre:
        result["warnings"].append("PDF vector geometry is reported in points only; no scale was inferred.")
    if any(p["embedded_images"] for p in result["pages"]):
        result["warnings"].append("Embedded/raster content detected. OCR and image-based measurement are not implemented.")
    if not result["coverage"]["inspected"]:
        result["warnings"].append("No vector paths found; this may be a scanned PDF or a text/image-only document.")
    result["warnings"].append("PDF path extraction is not a substitute for CAD topology, layer semantics, or engineer-approved scale calibration.")
    document.close()
    return _finish(result)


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
        result["items"].append({
            "source_file": path.name, "source_format": "ifc",
            "entity_id": product.GlobalId, "ifc_type": product.is_a(),
            "name": getattr(product, "Name", None),
            "object_type": getattr(product, "ObjectType", None),
            "storey": storey_by_id.get(product.GlobalId),
            "quantities": quantities,
            "measurement_status": "authored_ifc_quantities" if quantities else "object_inventory_only",
        })
        if quantities:
            result["coverage"]["extracted"] += 1
        else:
            result["coverage"]["unsupported"] += 1
    result["warnings"].append(
        "IFC quantities are copied from authored quantity sets; geometry-derived quantities are not calculated. Validate unit assignments and model completeness."
    )
    return _finish(result)


def inspect(path: Path, fmt: str | None = None, pdf_points_per_metre: float | None = None) -> dict[str, Any]:
    selected = fmt or detect_format(path)
    if selected == "dxf":
        return read_dxf(path)
    if selected == "pdf":
        return read_pdf(path, pdf_points_per_metre)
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
    parser.add_argument("--pdf-points-per-metre", type=float,
                        help="Explicit PDF calibration; never inferred from page size.")
    parser.add_argument("--output", "-o", type=Path, help="Write JSON report to this path.")
    args = parser.parse_args()
    try:
        report = inspect(args.drawing, args.format, args.pdf_points_per_metre)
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
