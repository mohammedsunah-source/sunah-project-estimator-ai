#!/usr/bin/env python3
"""Regression tests for the second review round (realistic inputs, not adversarial ones).

  1. boq_validate: multi-level totals, Arabic grand-total phrases, items whose description
     starts with "Total" but which have an item ID
  2. dxf_takeoff: one invalid mapping row no longer discards every valid row
  3. reconcile: an item drawn on several layers is summed under strict conditions
  4. build_workbook: blocker text contains no internal ';' (the list separator)
  5. drawing_reader: annotation is not counted as extracted geometry, CIRCLE is a count,
     and "complete" is reachable
"""
import csv, json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

passed = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f" :: {detail}"))
    if not cond: raise AssertionError(name)
    passed.append(name)

def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True)
def read_csv(path):
    with open(path, encoding="utf-8") as fh: return list(csv.DictReader(fh))
def pairs(*items): return "".join(f"{c}\n{v}\n" for c, v in items)
def dxf_text(entities, units=6):
    return (pairs((0, "SECTION"), (2, "HEADER"), (9, "$INSUNITS"), (70, units), (0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES"))
            + entities + pairs((0, "ENDSEC"), (0, "EOF")))
def line(layer, x1, y1, x2, y2):
    return pairs((0, "LINE"), (8, layer), (10, x1), (20, y1), (30, 0), (11, x2), (21, y2), (31, 0))

with tempfile.TemporaryDirectory() as d:
    p = lambda n: os.path.join(d, n)
    def boq(text):
        open(p("b.csv"), "w", encoding="utf-8").write(text)
        r = run("boq_validate.py", p("b.csv"), "-o", p("i.csv"))
        return r, read_csv(p("i.csv")) if os.path.exists(p("i.csv")) else []
    arith = lambda f: [x for x in f if x["check"] == "Total arithmetic"]

    # 1. BOQ totals
    r, f = boq("item_id,description,unit,qty,rate,amount\n1.1,Pipe DN25,m,10,10,100\n1.2,Pipe DN32,m,10,20,200\n"
               ",Sub-total 1.A,,,,300\n1.3,Valve,nr,2,50,100\n,Sub-total 1.B,,,,100\n,Total Section 1,,,,400\n"
               "2.1,Duct,m2,1,50,50\n,Total Section 2,,,,50\n,Grand Total,,,,450\n")
    check("correct multi-level BOQ (sub-totals -> section total -> grand total) has no arithmetic error", r.returncode == 0 and not arith(f), f)
    r, f = boq("item_id,description,unit,qty,rate,amount\n1.1,Pipe,m,10,10,100\n,Sub-total A,,,,100\n1.2,Valve,nr,1,50,50\n,Total Section 1,,,,170\n")
    check("wrong section total is still an ERROR", len(arith(f)) == 1 and "170.00" in arith(f)[0]["detail"], f)
    r, f = boq("item_id,description,unit,qty,rate,amount\n1.1,Pipe,m,10,10,100\n1.2,Valve,nr,1,50,50\n,المجموع الكلي,,,,150\n")
    check("Arabic 'المجموع الكلي' is checked as a grand total", not arith(f), f)
    r, f = boq("item_id,description,unit,qty,rate,amount\n1.1,Pipe,m,10,10,100\n,Sub-total,,,,100\n1.2,Valve,nr,1,50,50\n,المجموع الكلي,,,,50\n")
    check("Arabic grand total must equal ALL lines (50 != 150 is an ERROR)", len(arith(f)) == 1 and "grand total" in arith(f)[0]["detail"], f)
    r, f = boq("item_id,description,unit,qty,rate,amount\n2.1,Duct,m2,10,100,1000\n2.2,Total station survey,ls,,,500\n,Grand Total,,,,1500\n")
    check("item 'Total station survey' with an ID is a line item, not a subtotal",
          not arith(f) and any(x["check"] == "Total-like description on an item" and x["item_id"] == "2.2" for x in f), f)
    r, f = boq("item_id,description,unit,qty,amount\nA-1,Pipe,m,3,30\n,Subtotal,,,40\n")
    check("plain subtotal mismatch still flagged", len(arith(f)) == 1, f)

    # 2. Row-level mapping rejection
    open(p("s.dxf"), "w").write(dxf_text(line("P-CW", 0, 0, 10, 0) + line("P-HW", 0, 0, 4, 0)))
    open(p("m.csv"), "w").write("layer,item_id,measure,unit,confidence,measurement_semantics\n"
                                "P-CW,PIP-1,length,m,high,\nP-HW,PIP-2,length,m2,high,\nP-HW,PIP-3,length,m,certain,\n")
    r = run("dxf_takeoff.py", "takeoff", p("s.dxf"), p("m.csv"), "-o", p("t.csv"))
    rows = {x["item_id"]: x for x in read_csv(p("t.csv"))} if os.path.exists(p("t.csv")) else {}
    check("invalid rows exit 2 with their messages", r.returncode == 2 and "incompatible with measure" in r.stderr
          and "confidence must be low, medium, or high" in r.stderr, r.stderr)
    check("valid row is still measured and written", rows.get("PIP-1", {}).get("qty") == "10.0", rows)
    check("invalid rows are written as rejected with no quantity",
          all(rows.get(k, {}).get("qty") == "" and rows[k]["status"].startswith("Rejected") for k in ("PIP-2", "PIP-3")), rows)

    # 3. Reconcile: multi-layer items
    open(p("b.csv"), "w").write("item_id,description,unit,qty\nPIP-1,Pipe DN25,m,30\n")
    def rec(rows_text):
        open(p("tk.csv"), "w").write("item_id,layer,unit,qty,status,evidence\n" + rows_text)
        run("reconcile.py", p("b.csv"), p("tk.csv"), "-o", p("rc.csv"))
        return read_csv(p("rc.csv"))[0]
    row = rec("PIP-1,P-GF,m,10,Measured,gf\nPIP-1,P-1F,lm,12,Measured,1f\nPIP-1,P-2F,m,8,Measured,2f\n")
    check("three floor layers are summed (10+12+8 = 30) and matched", row["status"] == "Matched - tolerance screen"
          and float(row["drawing_qty"]) == 30 and "sum of 3 takeoff rows" in row["action"], row)
    row = rec("PIP-1,P-GF,m,10,Measured,a\nPIP-1,P-GF,m,20,Measured,b\n")
    check("same layer twice is not summed", row["status"] == "Multiple takeoff rows" and "double count" in row["action"], row)
    row = rec("PIP-1,P-GF,m,10,Measured,a\nPIP-1,P-1F,m2,20,Measured,b\n")
    check("different units are not summed", row["status"] == "Multiple takeoff rows", row)
    row = rec("PIP-1,P-GF,m,10,Measured,a\nPIP-1,P-1F,m,20,Unverified mapping — review,b\n")
    check("a not-accepted row blocks the sum", row["status"] == "Multiple takeoff rows" and "Unverified" in row["action"], row)

    # 3b. duct_area: a closed outline's perimeter is not a centerline length
    import duct_area
    rect = pairs((0, "LWPOLYLINE"), (8, "D-800x500"), (90, 4), (70, 1), (10, 0), (20, 0), (10, 100), (20, 0), (10, 100), (20, 2.6), (10, 0), (20, 2.6))
    open(p("o.dxf"), "w").write(dxf_text(rect))
    open(p("dm.csv"), "w").write("layer,item_id,measure,unit,measurement_semantics\nD-800x500,DCT-1,area,m2,developed_surface_area_calculated\n")
    row = duct_area.calculate(p("o.dxf"), p("dm.csv"))[0]
    check("closed 100 x 2.6 m outline is not read as a 205.2 m centerline", row["qty"] == "" and "closed outlines only" in row["status"], row)
    open(p("o2.dxf"), "w").write(dxf_text(rect + line("D-800x500", 0, 50, 10, 50)))
    row = duct_area.calculate(p("o2.dxf"), p("dm.csv"))[0]
    check("centerline beside an outline: only the centerline counts, row is Partial", abs(float(row["qty"]) - 26) < 1e-9
          and row["status"].startswith("Partial") and "closed polyline outline" in row["evidence"], row)

    # 4. Workbook blocker separators
    import build_workbook
    src = open(os.path.join(SCRIPTS, "build_workbook.py"), encoding="utf-8").read()
    blockers = [ln.split('blockers.append("', 1)[1].split('")', 1)[0] for ln in src.splitlines() if 'blockers.append("' in ln]
    check("no blocker message contains the ';' list separator", blockers and not any(";" in b for b in blockers), blockers)

    # 5. Drawing reader coverage
    try:
        import ezdxf
    except ImportError:
        ezdxf = None
    if ezdxf:
        import drawing_reader
        doc = ezdxf.new(); doc.header["$INSUNITS"] = 6; ms = doc.modelspace()
        ms.add_line((0, 0), (10, 0), dxfattribs={"layer": "P"})
        for _ in range(9): ms.add_text("note", dxfattribs={"layer": "T"})
        ms.add_circle((0, 0), 1, dxfattribs={"layer": "FCU"})
        doc.saveas(p("r.dxf"))
        rep = drawing_reader.read_dxf(__import__("pathlib").Path(p("r.dxf")))
        cov = rep["coverage"]
        check("annotation counted separately, not as extracted", cov["annotation"] == 9 and cov["extracted"] == 2, cov)
        check("extraction ratio is over measurable entities", cov["extraction_ratio"] == 1.0, cov)
        circ = [i for i in rep["items"] if i["entity_type"] == "CIRCLE"][0]
        check("CIRCLE is a count with radius, no length (consistent with dxf_takeoff)",
              circ.get("count") == 1 and "length_m" not in circ and circ["radius_drawing_units"] == 1.0, circ)
        check("clean drawing can reach 'complete'; limitations still listed", rep["status"] == "complete" and rep["limitations"], rep["status"])
        blk = doc.blocks.new("FCU_SYM"); blk.add_circle((0, 0), 1); ms.add_blockref("FCU_SYM", (5, 5)); doc.saveas(p("r2.dxf"))
        rep = drawing_reader.read_dxf(__import__("pathlib").Path(p("r2.dxf")))
        check("INSERT present -> warning and partial", rep["status"] == "partial" and any("INSERT" in w for w in rep["warnings"]), rep["warnings"])
    else:
        print("SKIP drawing_reader checks (ezdxf not installed)")

print(f"RESULT: {len(passed)}/{len(passed)} second-round review checks passed")
