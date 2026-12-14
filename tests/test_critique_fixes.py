#!/usr/bin/env python3
"""Regression tests for defects found in the methodical review (branch fix/critique-findings).

Each check reproduces a defect that previously produced a wrong-but-confident result:
  1. estimated_delivered_cost formula had an extra parenthesis (#VALUE! in every row)
  2. safe_text stripped the letters t/r/n/backslash instead of tab/CR/LF
  3. reconcile treated "P-01 " and "P-01" as two different items
  4. nested closed polylines were summed silently as "net" area
  5. one layer mapped to two items was counted twice without warning
  6. cp1256 (Arabic) DXF layer names were replaced with U+FFFD and could merge
  7. duct size tags: "M-DUCT-2024" read as Ø2024 mm, "D-24x12" (inches) read as mm
  8. double-line (edge-drawn) ducts doubled the length and area
"""
import csv, os, shutil, subprocess, sys, tempfile, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
import duct_area, duct_mass, build_workbook  # noqa: E402

passed = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f" :: {detail}"))
    if not cond: raise AssertionError(name)
    passed.append(name)

def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True)

def pairs(*items): return "".join(f"{c}\n{v}\n" for c, v in items)
def dxf_text(entities, units=6, extra_header=""):
    return (pairs((0, "SECTION"), (2, "HEADER"), (9, "$INSUNITS"), (70, units)) + extra_header +
            pairs((0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES")) + entities + pairs((0, "ENDSEC"), (0, "EOF")))
def line(layer, x1, y1, x2, y2):
    return pairs((0, "LINE"), (8, layer), (10, x1), (20, y1), (30, 0), (11, x2), (21, y2), (31, 0))
def square(layer, x0, y0, s):
    return pairs((0, "LWPOLYLINE"), (8, layer), (90, 4), (70, 1), (10, x0), (20, y0), (10, x0 + s), (20, y0),
                 (10, x0 + s), (20, y0 + s), (10, x0), (20, y0 + s))
def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
def read_csv(path):
    with open(path, encoding="utf-8") as fh: return list(csv.DictReader(fh))

with tempfile.TemporaryDirectory() as d:
    p = lambda n: os.path.join(d, n)

    # 1. Workbook formula is syntactically valid and evaluates.
    write_csv(p("q.csv"), build_workbook.REQUIRED + ["tax_basis", "tax_source", "tax_date", "tax_publisher", "tax_applicability",
                                                     "freight_basis", "freight_source", "freight_date", "freight_scope", "freight_publisher"],
              [{"supplier": "A", "boq_ref": "P1", "description": "pipe", "manufacturer_model": "x", "compliance": "Comply", "unit": "m",
                "qty": "10", "unit_rate": "5", "currency": "SAR", "tax_pct": "15", "freight": "20", "lead_time": "2w", "validity": "30d",
                "source": "q1", "verification": "verified", "tax_basis": "VAT", "tax_source": "s", "tax_date": "2026-01-01",
                "tax_publisher": "p", "tax_applicability": "yes", "freight_basis": "Carrier published", "freight_source": "s",
                "freight_date": "2026-01-01", "freight_scope": "site", "freight_publisher": "c"}])
    r = run("build_workbook.py", p("q.csv"), "-o", p("wb.xlsx"))
    check("workbook builds", r.returncode == 0, r.stderr)
    import openpyxl
    formula = openpyxl.load_workbook(p("wb.xlsx"))["Quotation Lines"]["AL2"].value
    check("estimated_delivered_cost formula has balanced parentheses",
          formula.count("(") == formula.count(")") and formula.startswith("=IF(AND("), formula)
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "xlsx", "--outdir", p("recalc"), p("wb.xlsx")],
                       capture_output=True, timeout=180)
        ws = openpyxl.load_workbook(p("recalc/wb.xlsx"), data_only=True)["Quotation Lines"]
        # extended 50 + tax 7.5 + freight 20
        check("estimated_delivered_cost recalculates to 77.5 (was #VALUE!)", ws["AL2"].value == 77.5, ws["AL2"].value)
    else:
        print("SKIP LibreOffice recalculation (soffice not installed); formula syntax checked above")

    # 2. safe_text strips real whitespace only and keeps letters.
    check("safe_text keeps leading letters t/r/n intact", build_workbook.safe_text("n-hexane") == "n-hexane"
          and build_workbook.safe_text("tr=1") == "tr=1")
    check("safe_text neutralizes tab/CR/LF-prefixed formulas", build_workbook.safe_text("\t=1+1").startswith("'")
          and build_workbook.safe_text("\r\n@SUM(A1)").startswith("'"))

    # 3. Reconciliation trims surrounding whitespace in item IDs.
    write_csv(p("b.csv"), ["item_id", "description", "unit", "qty"], [{"item_id": "P-01 ", "description": "pipe", "unit": "m", "qty": "10"}])
    write_csv(p("t.csv"), ["item_id", "unit", "qty", "evidence", "status"], [{"item_id": " P-01", "unit": "m", "qty": "10", "evidence": "x", "status": "Measured"}])
    r = run("reconcile.py", p("b.csv"), p("t.csv"), "-o", p("rc.csv")); rows = read_csv(p("rc.csv"))
    check("'P-01 ' and ' P-01' reconcile as one item", r.returncode == 0 and len(rows) == 1
          and rows[0]["status"] == "Matched - tolerance screen", rows)
    write_csv(p("t2.csv"), ["item_id", "unit", "qty", "evidence", "status"],
              [{"item_id": "P-01", "unit": "m", "qty": "10", "evidence": "x", "status": "Hold — layer mapped to multiple items"}])
    run("reconcile.py", p("b.csv"), p("t2.csv"), "-o", p("rc2.csv"))
    check("reconcile refuses held takeoff rows", read_csv(p("rc2.csv"))[0]["status"] == "Drawing measurement not accepted")

    # 4. Nested closed polylines are flagged, not reported as net area.
    open(p("nest.dxf"), "w").write(dxf_text(square("A-AREA", 0, 0, 10) + square("A-AREA", 2, 2, 4)))
    mapf = ["layer", "item_id", "measure", "unit", "measurement_semantics"]
    write_csv(p("nm.csv"), mapf, [{"layer": "A-AREA", "item_id": "FL1", "measure": "area", "unit": "m2", "measurement_semantics": "plan_polygon_area"}])
    r = run("dxf_takeoff.py", "takeoff", p("nest.dxf"), p("nm.csv"), "-o", p("nt.csv")); row = read_csv(p("nt.csv"))[0]
    check("nested polylines -> Partial status with disclosure", r.returncode == 0 and row["status"].startswith("Partial")
          and "NOT subtracted" in row["notes"] and float(row["qty"]) == 116.0, row)
    open(p("apart.dxf"), "w").write(dxf_text(square("A-AREA", 0, 0, 10) + square("A-AREA", 20, 0, 4)))
    run("dxf_takeoff.py", "takeoff", p("apart.dxf"), p("nm.csv"), "-o", p("at.csv")); row = read_csv(p("at.csv"))[0]
    check("separate (non-nested) rooms are not flagged", not row["status"].startswith("Partial") and float(row["qty"]) == 116.0, row)

    # 5. One layer mapped to two items with the same measure is held.
    open(p("pipe.dxf"), "w").write(dxf_text(line("P-CW", 0, 0, 10, 0)))
    write_csv(p("pm.csv"), mapf, [{"layer": "P-CW", "item_id": "PIP-1", "measure": "length", "unit": "m", "measurement_semantics": ""},
                                  {"layer": "P-CW", "item_id": "PIP-2", "measure": "length", "unit": "m", "measurement_semantics": ""}])
    run("dxf_takeoff.py", "takeoff", p("pipe.dxf"), p("pm.csv"), "-o", p("pt.csv")); rows = read_csv(p("pt.csv"))
    check("layer mapped to two items is held, no quantity", len(rows) == 2 and all(x["qty"] == "" and x["status"].startswith("Hold") for x in rows), rows)
    write_csv(p("pm2.csv"), mapf, [{"layer": "P-CW", "item_id": "PIP-1", "measure": "length", "unit": "m", "measurement_semantics": ""},
                                   {"layer": "P-CW", "item_id": "FIT-1", "measure": "count", "unit": "nr", "measurement_semantics": ""}])
    run("dxf_takeoff.py", "takeoff", p("pipe.dxf"), p("pm2.csv"), "-o", p("pt2.csv")); rows = read_csv(p("pt2.csv"))
    check("same layer with different measures (length + count) is still allowed",
          rows[0]["qty"] == "10.0" and not rows[0]["status"].startswith("Hold"), rows)

    # 6. Arabic cp1256 layer names survive; undeclared non-UTF-8 is rejected, not corrupted.
    ar = dxf_text(line("تكييف", 0, 0, 5, 0) + line("حريق1", 0, 0, 7, 0), extra_header=pairs((9, "$DWGCODEPAGE"), (3, "ANSI_1256")))
    open(p("ar.dxf"), "wb").write(ar.encode("cp1256"))
    import json
    r = run("dxf_takeoff.py", "inspect", p("ar.dxf"), "--json")
    layers = json.loads(r.stdout)["layers"] if r.returncode == 0 else {}
    check("cp1256 DXF with $DWGCODEPAGE keeps Arabic layer names", set(layers) == {"تكييف", "حريق1"}, r.stdout + r.stderr)
    noncp = dxf_text(line("تكييف", 0, 0, 5, 0))
    open(p("ar2.dxf"), "wb").write(noncp.encode("cp1256"))
    r = run("dxf_takeoff.py", "inspect", p("ar2.dxf"), "--json")
    check("non-UTF-8 DXF without $DWGCODEPAGE is rejected (no replacement chars)", r.returncode != 0 and "--encoding" in r.stderr, r.stdout + r.stderr)
    r = run("dxf_takeoff.py", "inspect", p("ar2.dxf"), "--json", "--encoding", "cp1256")
    check("--encoding override decodes confirmed cp1256", r.returncode == 0 and "تكييف" in json.loads(r.stdout)["layers"], r.stderr)
    open(p("u8.dxf"), "w", encoding="utf-8").write(dxf_text(line("تكييف", 0, 0, 5, 0)))
    r = run("dxf_takeoff.py", "inspect", p("u8.dxf"), "--json")
    check("UTF-8 DXF still reads", r.returncode == 0 and "تكييف" in json.loads(r.stdout)["layers"])

    # 7. Duct size tags.
    dim = lambda layer, **kw: duct_area.dimensions({"layer": layer, **kw})
    check("M-DUCT-2024 is not a Ø2024 duct", dim("M-DUCT-2024") is None)
    check("D-24x12 (inch-like, 2 digits) is not read as mm", dim("D-24x12") is None)
    check("A-GRID-1200x1200 layer is not a duct size", dim("A-GRID-1200x1200") is None)
    check("D-800x500 still parsed", dim("D-800x500") == ("rect", (800, 500), "layer"))
    check("D-500 whole-name round convention still parsed", dim("D-500") == ("round", (500,), "layer"))
    check("explicit Ø / DIA markers parsed", dim("DUCT-Ø450-SUP") == ("round", (450,), "layer") and dim("X", size_text="DIA 315") == ("round", (315,), "size_text"))
    check("size_text 800×500 parsed", dim("X", size_text="800×500") == ("rect", (800, 500), "size_text"))
    check("small or inch sizes accepted only through explicit mapping columns", dim("DUCT-MAIN", width_mm="24", height_mm="12") == ("rect", (24.0, 12.0), "mapping"))

    # 8. Double-line duct drawings are held instead of doubled.
    dmf = ["layer", "item_id", "measure", "unit", "measurement_semantics", "duct_representation"]
    def duct_map(rep=""):
        write_csv(p("dm.csv"), dmf, [{"layer": "D-600x400", "item_id": "DU1", "measure": "area", "unit": "m2",
                                      "measurement_semantics": "developed_surface_area_calculated", "duct_representation": rep}])
    open(p("dbl.dxf"), "w").write(dxf_text(line("D-600x400", 0, 0, 10, 0) + line("D-600x400", 0, 0.6, 10, 0.6)))
    duct_map(); row = duct_area.calculate(p("dbl.dxf"), p("dm.csv"))[0]
    check("edge lines 600 mm apart -> HOLD, no doubled area", row["qty"] == "" and row["status"].startswith("Hold"), row)
    open(p("dbl2.dxf"), "w").write(dxf_text(line("D-600x400", 0, 0, 0, 10) + line("D-600x400", 0.4, 2, 0.4, 8)))
    row = duct_area.calculate(p("dbl2.dxf"), p("dm.csv"))[0]
    check("vertical edge lines at the 400 mm dimension also detected", row["status"].startswith("Hold"), row)
    duct_map("centerline"); row = duct_area.calculate(p("dbl.dxf"), p("dm.csv"))[0]
    check("declared centerline representation calculates and discloses the declaration",
          abs(float(row["qty"]) - 40.0) < 1e-9 and "engineer declaration" in row["evidence"], row)
    duct_map()
    open(p("par.dxf"), "w").write(dxf_text(line("D-600x400", 0, 0, 10, 0) + line("D-600x400", 0, 3, 10, 3)))
    row = duct_area.calculate(p("par.dxf"), p("dm.csv"))[0]
    check("two parallel ducts 3 m apart are not mistaken for edges", abs(float(row["qty"]) - 40.0) < 1e-9 and row["status"].startswith("Calculated"), row)
    open(p("off.dxf"), "w").write(dxf_text(line("D-600x400", 0, 0, 10, 0) + line("D-600x400", 20, 0.6, 30, 0.6)))
    row = duct_area.calculate(p("off.dxf"), p("dm.csv"))[0]
    check("parallel segments that do not overlap are not flagged", row["status"].startswith("Calculated"), row)
    duct_map()
    with open(p("da.csv"), "w", newline="", encoding="utf-8") as fh:
        rows = duct_area.calculate(p("dbl.dxf"), p("dm.csv"))
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    spec = os.path.join(ROOT, "templates", "duct_material_specs.csv"); table = os.path.join(ROOT, "templates", "smacna_gauge_lookup.csv")
    mass = duct_mass.calculate(p("da.csv"), spec, table)[0]
    check("held duct area never reaches the mass stage", mass["net_sheet_mass_kg"] == "" and mass["mass_status"].startswith("Pending"), mass)

print(f"RESULT: {len(passed)}/{len(passed)} review-fix regression checks passed")
