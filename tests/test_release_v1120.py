#!/usr/bin/env python3
"""Tests for v1.12.0: size labels from MLEADER / LEADER / block attributes, MULTILEADER as
annotation, shared helpers (scripts/common.py) with Excel input, and run_estimate.py."""
import csv, glob, json, math, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
import common, duct_area, dxf_takeoff  # noqa: E402

passed = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f" :: {detail}"))
    if not cond: raise AssertionError(name)
    passed.append(name)

def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True)

import ezdxf, openpyxl
from ezdxf.math import Vec2
from ezdxf.render.mleader import ConnectionSide, TextAlignment

with tempfile.TemporaryDirectory() as d:
    p = lambda n: os.path.join(d, n)

    # ---------- size labels from leaders and tag-block attributes ----------
    doc = ezdxf.new("R2013"); doc.header["$INSUNITS"] = 4; ms = doc.modelspace()
    L, T = "M-DUCT", "M-DUCT-TAG"
    ms.add_line((0, 0), (10000, 0), dxfattribs={"layer": L})          # 10 m, MLEADER (text 3 m away)
    ms.add_line((0, 5000), (6000, 5000), dxfattribs={"layer": L})     # 6 m, tag block attribute
    ms.add_line((0, 9000), (4000, 9000), dxfattribs={"layer": L})     # 4 m, LEADER + MTEXT
    ml = ms.add_multileader_mtext("Standard", dxfattribs={"layer": T})
    ml.set_content(r"{\fArial|b0;800x500}", alignment=TextAlignment.left)
    ml.add_leader_line(ConnectionSide.left, [Vec2(5000, 0)])
    ml.build(insert=Vec2(5000, 3000))
    blk = doc.blocks.new("DTAG"); blk.add_attdef("SIZE", (0, 0))
    ins = ms.add_blockref("DTAG", (3000, 5000), dxfattribs={"layer": L})
    ins.add_attrib("SIZE", "%%c400", (3000, 5300), dxfattribs={"layer": T})
    mt = ms.add_mtext("600x300", dxfattribs={"layer": T, "insert": (2000, 11000)})
    ld = ms.add_leader([(2000, 9000), (2000, 11000)], dxfattribs={"layer": T}); ld.dxf.annotation_handle = mt.dxf.handle
    doc.saveas(p("lead.dxf"))
    with open(p("m.csv"), "w") as fh:
        fh.write("layer,item_id,measure,unit,measurement_semantics,size_source,label_layer,label_max_distance_mm\n"
                 f"{L},DCT-1,area,m2,developed_surface_area_calculated,text_labels,{T},500\n")
    rows = {r["item_id"]: r for r in duct_area.calculate(p("lead.dxf"), p("m.csv"))}
    check("MLEADER label sized by its arrowhead, not its distant text: 10 m × 2.6 = 26 m²",
          abs(float(rows["DCT-1@800x500"]["qty"]) - 26) < 1e-9, rows.keys())
    check("tag-block attribute %%c400 sizes the 6 m run: π × 0.4 × 6", abs(float(rows["DCT-1@Ø400"]["qty"]) - math.pi * 2.4) < 1e-6)
    check("LEADER + MTEXT annotation sizes the 4 m run: 4 × 1.8 = 7.2 m²", abs(float(rows["DCT-1@600x300"]["qty"]) - 7.2) < 1e-9)
    check("size-tag block on the duct layer is a label, not a fitting row", not any("@FIT:" in k for k in rows), rows.keys())
    ev = " ".join(r.get("evidence", "") for r in rows.values())
    check("evidence lists label kinds read", all(k in ev for k in ("1 ATTRIB", "1 LEADER", "1 MLEADER")), ev[-200:])

    # MLEADER with block content has no text: disclosed, not silently ignored.
    doc2 = ezdxf.new("R2013"); doc2.header["$INSUNITS"] = 4; m2 = doc2.modelspace()
    m2.add_line((0, 0), (5000, 0), dxfattribs={"layer": L})
    b2 = doc2.blocks.new("BUBBLE"); b2.add_circle((0, 0), 100)
    mb = m2.add_multileader_block("Standard", dxfattribs={"layer": T})
    mb.set_content("BUBBLE"); mb.add_leader_line(ConnectionSide.left, [Vec2(2500, 0)]); mb.build(insert=Vec2(2500, 1000))
    doc2.saveas(p("blockml.dxf"))
    r2 = {r["item_id"]: r for r in duct_area.calculate(p("blockml.dxf"), p("m.csv"))}
    check("block-content MLEADER reported as unreadable; its run stays UNSIZED",
          "without readable text" in r2["DCT-1@UNSIZED"]["evidence"] and r2["DCT-1@UNSIZED"]["qty"] == "", r2)

    # MULTILEADER on a measured layer is annotation, not unsupported geometry.
    doc3 = ezdxf.new("R2013"); doc3.header["$INSUNITS"] = 4; m3 = doc3.modelspace()
    m3.add_line((0, 0), (10000, 0), dxfattribs={"layer": "D-800x500"})
    ml3 = m3.add_multileader_mtext("Standard", dxfattribs={"layer": "D-800x500"})
    ml3.set_content("SUPPLY"); ml3.add_leader_line(ConnectionSide.left, [Vec2(5000, 0)]); ml3.build(insert=Vec2(5000, 2000))
    doc3.saveas(p("mlayer.dxf"))
    with open(p("mt.csv"), "w") as fh:
        fh.write("layer,item_id,measure,unit,measurement_semantics\nD-800x500,DCT-9,area,m2,developed_surface_area_calculated\n")
    r3 = duct_area.calculate(p("mlayer.dxf"), p("mt.csv"))[0]
    check("MULTILEADER on the duct layer no longer turns the row Partial", r3["status"].startswith("Calculated") and abs(float(r3["qty"]) - 26) < 1e-9, r3)
    _, ents = dxf_takeoff.parse(p("mlayer.dxf"))
    check("dxf_takeoff treats MULTILEADER as annotation", all(dxf_takeoff.measure(e).get("annotation") for e in ents if e["type"] == "MULTILEADER"))

    # ---------- shared helpers ----------
    sn = common.strict_number
    check("strict_number: thousands accepted, decimal comma refused, non-finite refused",
          sn("1,234.5") == 1234.5 and sn("1,5") is None and sn("1.234,5") is None and sn("inf") is None and sn(7) == 7.0 and sn(True) is None)
    fs = common.formula_safe_text
    check("formula_safe_text neutralizes =,+,-,@ after whitespace",
          fs("=1+1") == "'=1+1" and fs(" \t@x") == "' \t@x" and fs("-5") == "'-5" and fs("abc") == "abc" and fs(None) == "")
    check("keep_numeric leaves signed numbers and percentages", fs("-5", True) == "-5" and fs("+2.5%", True) == "+2.5%" and fs("-cmd", True) == "'-cmd")
    check("formula_safe_cell leaves numbers", common.formula_safe_cell(-3.5) == -3.5 and common.formula_safe_cell("=x") == "'=x")
    dup = []
    for f in glob.glob(os.path.join(SCRIPTS, "*.py")):
        if f.endswith("common.py"): continue
        src = open(f, encoding="utf-8").read()
        dup += [f"{os.path.basename(f)}:{n}" for n in ("num", "safe_csv_value", "safe_text", "read_rows")
                if re.search(rf"^def {n}\(", src, re.M)] + ([os.path.basename(f) + ":THOUSANDS"] if re.search(r"^THOUSANDS\s*=", src, re.M) else [])
    check("no duplicated number/CSV/formula helpers left in the scripts", not dup, dup)

    # ---------- Excel input ----------
    boq_rows = [["item_id", "description", "unit", "qty", "rate", "amount"],
                ["P-1", "Pipe DN25", "m", 120, 10.5, 1260], ["P-2", "=HYPERLINK(\"x\")", "m", 1234.5, 2, 2469]]
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Cover"; ws.append(["see BOQ sheet"])
    wb2 = wb.create_sheet("BOQ"); wb2.append(["Project X — Bill of Quantities"]); wb2.append([])
    for r in boq_rows: wb2.append(r)
    wb2["B5"].data_type = "s"            # formula-looking TEXT, as typed in a quoted cell
    wb2.merge_cells("A1:F1"); wb.save(p("boq.xlsx"))
    with open(p("boq.csv"), "w", newline="", encoding="utf-8") as fh: csv.writer(fh).writerows(boq_rows)
    heads, rows, notes = common.read_table(p("boq.xlsx"), "BOQ")
    check("xlsx: title row skipped, header found, numbers as plain text",
          heads == boq_rows[0] and rows[0]["qty"] == "120" and rows[0]["rate"] == "10.5" and rows[1]["qty"] == "1234.5", (heads, rows))
    check("xlsx: notes report header row, skipped title and merged cells",
          any("header row is row 3" in n for n in notes) and any("skipped as titles" in n for n in notes) and any("merged" in n for n in notes), notes)
    try: common.read_table(p("boq.xlsx"), "Nope"); bad = None
    except ValueError as e: bad = str(e)
    check("unknown sheet name refused with the list of sheets", bad and "Cover" in bad and "BOQ" in bad, bad)
    _, _, n1 = common.read_table(p("boq.xlsx"))
    check("several sheets: the first is read and the choice is reported", any("read the first ('Cover')" in n for n in n1), n1)
    wbf = openpyxl.Workbook(); wf = wbf.active; wf.append(["item_id", "unit", "qty"]); wf.append(["A", "m", "=2*3"]); wbf.save(p("f.xlsx"))
    try: common.read_table(p("f.xlsx")); bad = None
    except ValueError as e: bad = str(e)
    check("formula cell without a stored result is refused, not read as blank", bad and "C2" in bad, bad)
    with open(p("old.xls"), "wb") as fh: fh.write(b"\xd0\xcf\x11\xe0" + b"\0" * 60)
    try: common.read_table(p("old.xls")); bad = None
    except ValueError as e: bad = str(e)
    check("legacy .xls refused with a clear message", bad and ".xls" in bad, bad)

    r_x = run("boq_validate.py", p("boq.xlsx"), "--sheet", "BOQ", "-o", p("fx.csv"))
    r_c = run("boq_validate.py", p("boq.csv"), "-o", p("fc.csv"))
    check("boq_validate reads .xlsx directly with --sheet", r_x.returncode == 0 and "Excel sheet 'BOQ'" in r_x.stderr, r_x.stderr)
    check("boq_validate findings identical for the .xlsx and .csv BOQ", open(p("fx.csv")).read() == open(p("fc.csv")).read())
    wbd = openpyxl.Workbook(); wd = wbd.active; wd.append(["item_id", "description", "unit", "qty"])
    for _ in range(2): wd.append(["@X1", "dup", "m", 1])
    wd["A2"].data_type = wd["A3"].data_type = "s"; wbd.save(p("dup.xlsx"))
    run("boq_validate.py", p("dup.xlsx"), "-o", p("fd.csv"))
    fd = list(csv.DictReader(open(p("fd.csv"), encoding="utf-8-sig")))
    check("formula-looking item ID from an Excel BOQ is neutralized in findings",
          any(r["item_id"] == "'@X1" for r in fd) and not any(r["item_id"] == "@X1" for r in fd), fd)

    # ---------- run_estimate.py ----------
    V = os.path.join(ROOT, "examples", "villa-300m-pipes-1120m2-ducts", "inputs")
    vb = list(csv.reader(open(os.path.join(V, "boq.csv"), encoding="utf-8-sig")))
    wbv = openpyxl.Workbook(); wv = wbv.active; wv.append(["Villa BOQ"]); wv.append([])
    for r in vb: wv.append(r)
    wbv.save(p("villa.xlsx"))
    out = p("run1")
    r = run("run_estimate.py", "--out", out, "--boq", p("villa.xlsx"), "--dxf", os.path.join(V, "villa_complete_mep.dxf"),
            "--mapping", os.path.join(V, "mapping.csv"), "--duct-mapping", os.path.join(V, "mapping.csv"),
            "--quotations", os.path.join(V, "quotation_lines.csv"))
    files = set(os.listdir(out)) if os.path.isdir(out) else set()
    check("pipeline writes every step output for the given inputs",
          {"00_boq_from_excel.csv", "01_boq_findings.csv", "03_takeoff.csv", "04_duct_area.csv", "06_reconciliation.csv",
           "07_commercial_comparison.xlsx", "run_summary.md", "run_manifest.json"} <= files, (files, r.stderr))
    man = json.load(open(os.path.join(out, "run_manifest.json"), encoding="utf-8"))
    import hashlib
    check("manifest records input SHA-256", man["inputs"]["boq"]["sha256"] == hashlib.sha256(open(p("villa.xlsx"), "rb").read()).hexdigest())
    steps = {s["step"]: s for s in man["steps"]}
    check("duct mass skipped (no approved specs/lookup), not guessed", "skipped" in steps["Duct sheet mass"] and "05_duct_mass.csv" not in files)
    check("strict reader failure falls back to the takeoff parser's inventory, and says so",
          steps["Drawing inventory"]["exit_code"] != 0 and "02_drawing_inspect.txt" in files and any("fallback" in s for s in steps)
          and any("ezdxf could not read" in n for n in man["notes"]))
    check("rejected mapping rows give exit code 2 and are counted in the summary",
          r.returncode == 2 and "Rejected: 9" in open(os.path.join(out, "run_summary.md"), encoding="utf-8").read())
    direct = p("direct.csv")
    run("reconcile.py", os.path.join(V, "boq.csv"), os.path.join(out, "03_takeoff.csv"), "-o", direct)
    strip = lambda f: [row[:4] + row[7:] for row in csv.reader(open(f, encoding="utf-8"))]
    check("reconciliation from the Excel BOQ matches the CSV BOQ (except number formatting)",
          [x[:1] + x[2:] for x in strip(direct)] == [x[:1] + x[2:] for x in strip(os.path.join(out, "06_reconciliation.csv"))])
    r = run("run_estimate.py", "--out", out, "--boq", p("villa.xlsx"))
    check("non-empty output folder refused without --overwrite", r.returncode == 1 and "not empty" in r.stderr)
    with open(p("plan.pdf"), "wb") as fh: fh.write(b"%PDF-1.4")
    r = run("run_estimate.py", "--out", p("run2"), "--dxf", p("plan.pdf"))
    check("PDF drawing refused", r.returncode == 1 and "PDF is not an accepted drawing input" in r.stderr)
    r = run("run_estimate.py", "--out", p("run3"), "--material-specs", p("boq.csv"))
    check("mass inputs without duct mapping refused", r.returncode == 1 and "duct mass needs" in r.stderr)

print(f"RESULT: {len(passed)}/{len(passed)} v1.12.0 checks passed")
