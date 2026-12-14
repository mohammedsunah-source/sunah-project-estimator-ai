# SUNAH Drawing Reader — format support and safety contract

## Purpose
`scripts/drawing_reader.py` is a multi-format intake and inventory layer. It is not an automatic BOQ generator and does not replace engineer-approved layer mappings, model validation, or drawing-to-BOQ reconciliation.

## Reader matrix

| Format | Status | Engine / boundary | Quantity policy |
|---|---|---|---|
| DXF ASCII | Supported | ezdxf | LINE, ARC, CIRCLE and straight 2D polylines are inventoried/measured; unsupported entities remain visible. |
| DXF Binary | Supported | ezdxf binary reader | Same entity coverage and limitations as DXF ASCII. |
| PDF | **Unsupported as a drawing input** | No drawing reader | Reject as a drawing source; do not extract geometry, infer scale, OCR, measure, or generate takeoff quantities from PDF content. |

| IFC | Supported, authored quantities | IfcOpenShell | Reads IfcProduct identity, storey and authored IfcElementQuantity values. Does not silently derive missing quantities from geometry. |
| DWG | Conversion required | Autodesk/ODA converter | Convert to DXF with a retained conversion log; no native DWG parser is claimed. |
| RVT | Conversion required | Revit API / Autodesk Platform Services | Prefer IFC export for exchange; native Revit data needs an authorized Revit/APS workflow. |
| DGN | Conversion required | Bentley/ODA-supported converter | Convert to DXF/IFC and retain conversion provenance. |

## Install optional readers

Install only the adapters needed by the job:

```bash
python -m pip install ezdxf
python -m pip install ifcopenshell
```

## Usage

```bash
python scripts/drawing_reader.py plan.dxf --output plan.inventory.json
python scripts/drawing_reader.py model.ifc --output model.ifc.json
python scripts/drawing_reader.py model.rvt
```

## Canonical record and coverage

Every item preserves source file, source format, model identity where available, entity ID, layer/type, native measurement units and a measurement status. The report includes inspected, extracted, unsupported and failed counts plus an extraction ratio. A partial or failed report must never be described as a complete takeoff.

## Mandatory engineering safeguards

- Do not mutate the source drawing.
- Do not infer scale or units.
- Do not count paper space as model quantities.
- INSERT blocks, nested blocks and XREFs are not expanded by this first adapter.
- No automatic duplicate deletion or geometry merging.
- No developed sheet-metal duct surface area from plan polygons.
- IFC authored quantities retain their original values and unit-assignment evidence.
- A successful parse is not an engineering approval or proof of drawing completeness.
- BOQ Only mode must not invoke this reader. BOQ + Drawings may invoke it, but parser failure must not suppress the independent BOQ review.
