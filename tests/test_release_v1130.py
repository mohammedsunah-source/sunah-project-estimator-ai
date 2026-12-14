#!/usr/bin/env python3
"""Tests for v1.13.0, from defects found by running the tool on public MEP files:
label system tags, double-line screening that a wrong label cannot hide, symbol linework,
vertical-run schedules for plan takeoffs, and geometry-verified IFC property-set lengths."""
import csv, json, math, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
import duct_area  # noqa: E402

passed = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f" :: {detail}"))
    if not cond: raise AssertionError(name)
    passed.append(name)

def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True)

def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as fh: fh.write(text)

import ezdxf
HEAD = "layer,item_id,measure,unit,measurement_semantics,size_source,label_layer,label_max_distance_mm,label_system\n"

with tempfile.TemporaryDirectory() as d:
    p = lambda n: os.path.join(d, n)
    rows_of = lambda dxf, m: {r["item_id"]: r for r in duct_area.calculate(p(dxf), p(m))}

    # ---------- 1. system tags ----------
    ls = duct_area.label_system
    check("system tags read from labels", ls("400x400 SA") == "SA" and ls("500x300 RA") == "RA" and ls("Supply air 300x200") == "SA"
          and ls("400x400 SARISER") == "SA" and ls("EA/RA") == "MIXED")
    check("words that merely start with a tag are not tags", ls("SAND") is None and ls("FAN COIL 300x200") is None and ls("EASTERN") is None)

    # Supply and return mains side by side (centerlines 2 m apart), each label 300 mm off its own main.
    # Without label_system the tool cannot know which system the mapped layer carries.
    doc = ezdxf.new("R2013"); doc.header["$INSUNITS"] = 4; ms = doc.modelspace()
    ms.add_line((0, 0), (10000, 0), dxfattribs={"layer": "SUP"})
    ms.add_line((0, 2000), (10000, 2000), dxfattribs={"layer": "RET"})
    ms.add_text("400x400 SA", dxfattribs={"layer": "TXT", "insert": (3000, 300)})
    ms.add_text("500x300 RA", dxfattribs={"layer": "TXT", "insert": (7000, 1700)})
    doc.saveas(p("sys.dxf"))
    write(p("nosys.csv"), HEAD + "SUP,SA-1,area,m2,developed_surface_area_calculated,text_labels,TXT,700,\n")
    r = rows_of("sys.dxf", "nosys.csv")
    check("without label_system, labels of two systems hold the row (no number)",
          all(v["qty"] == "" for v in r.values()) and any("several air systems" in v["status"] for v in r.values()), r)
    write(p("withsys.csv"), HEAD + "SUP,SA-1,area,m2,developed_surface_area_calculated,text_labels,TXT,700,SA\n"
                                   "RET,RA-1,area,m2,developed_surface_area_calculated,text_labels,TXT,700,RA\n")
    r = rows_of("sys.dxf", "withsys.csv")
    check("label_system=SA sizes the supply main from the SA label only: 10 m × 1.6 = 16 m²", abs(float(r["SA-1@400x400"]["qty"]) - 16) < 1e-9, r.keys())
    check("label_system=RA sizes the return main from the RA label only: 10 m × 1.6 = 16 m²", abs(float(r["RA-1@500x300"]["qty"]) - 16) < 1e-9)
    check("ignored labels of the other system are counted in the evidence", "1 label(s) of another system ignored" in r["SA-1@400x400"]["evidence"])
    write(p("badsys.csv"), HEAD + "SUP,SA-1,area,m2,developed_surface_area_calculated,text_labels,TXT,700,XX\n")
    r = duct_area.calculate(p("sys.dxf"), p("badsys.csv"))[0]
    check("unknown label_system is rejected", r["status"].startswith("Rejected") and r["qty"] == "")

    # ---------- 2. double-line drawing with a wrong label ----------
    # Supply main drawn by its edges 400 mm apart; the label between them says 500x300 (wrong);
    # a 400x400 label exists elsewhere on the drawing. Before v1.13 this was "Calculated" at
    # double the length.
    doc = ezdxf.new("R2013"); doc.header["$INSUNITS"] = 4; ms = doc.modelspace()
    ms.add_line((0, 0), (10000, 0), dxfattribs={"layer": "SUP"})
    ms.add_line((0, 400), (10000, 400), dxfattribs={"layer": "SUP"})
    ms.add_text("500x300", dxfattribs={"layer": "TXT", "insert": (5000, 200)})
    ms.add_text("400x400", dxfattribs={"layer": "TXT", "insert": (50000, 50000)})
    doc.saveas(p("dl.dxf"))
    write(p("dl.csv"), HEAD + "SUP,SA-1,area,m2,developed_surface_area_calculated,text_labels,TXT,600,\n")
    r = rows_of("dl.dxf", "dl.csv")["SA-1@500x300"]
    check("edges at a spacing equal to another size on the drawing are held, not calculated",
          r["qty"] == "" and r["status"].startswith("Hold — possible double-line") and "duct dimension written on the drawing (300, 400, 500 mm)" in r["evidence"], r)
    # Edges 250 mm apart, label 500x300, no 250 label anywhere: closer than the smaller dimension.
    doc = ezdxf.new("R2013"); doc.header["$INSUNITS"] = 4; ms = doc.modelspace()
    ms.add_line((0, 0), (10000, 0), dxfattribs={"layer": "SUP"}); ms.add_line((0, 250), (10000, 250), dxfattribs={"layer": "SUP"})
    ms.add_text("500x300", dxfattribs={"layer": "TXT", "insert": (5000, 125)})
    doc.saveas(p("close.dxf"))
    r = rows_of("close.dxf", "dl.csv")["SA-1@500x300"]
    check("parallel lines closer than the labelled duct allows are held", r["qty"] == "" and "cannot run that close" in r["evidence"], r)
    # Two genuine parallel ducts 2 m apart with their own labels: not held.
    doc = ezdxf.new("R2013"); doc.header["$INSUNITS"] = 4; ms = doc.modelspace()
    ms.add_line((0, 0), (10000, 0), dxfattribs={"layer": "SUP"}); ms.add_line((0, 2000), (10000, 2000), dxfattribs={"layer": "SUP"})
    ms.add_text("500x300", dxfattribs={"layer": "TXT", "insert": (5000, 150)}); ms.add_text("500x300", dxfattribs={"layer": "TXT", "insert": (5000, 2150)})
    doc.saveas(p("two.dxf"))
    r = rows_of("two.dxf", "dl.csv")["SA-1@500x300"]
    check("two separate parallel ducts 2 m apart are still calculated: 20 m × 1.6 = 32 m²",
          r["qty"] != "" and abs(float(r["qty"]) - 32) < 1e-9 and r["status"].startswith("Calculated"), r)
    write(p("dlc.csv"), HEAD.strip() + ",duct_representation\nSUP,SA-1,area,m2,developed_surface_area_calculated,text_labels,TXT,600,,centerline\n")
    r = rows_of("dl.dxf", "dlc.csv")["SA-1@500x300"]
    check("engineer's centerline declaration still overrides the double-line hold (disclosed)", r["qty"] != "")

    # ---------- 3. symbol linework and closed outlines ----------
    doc = ezdxf.new("R2013"); doc.header["$INSUNITS"] = 4; ms = doc.modelspace()
    ms.add_line((0, 0), (10000, 0), dxfattribs={"layer": "D-800x500"})
    ms.add_lwpolyline([(4700, -300), (5300, -300), (5300, 300), (4700, 300)], close=True, dxfattribs={"layer": "D-800x500"})
    ms.add_line((4700, -300), (5300, 300), dxfattribs={"layer": "D-800x500"}); ms.add_line((5300, -300), (4700, 300), dxfattribs={"layer": "D-800x500"})
    doc.saveas(p("diff.dxf"))
    write(p("tag.csv"), "layer,item_id,measure,unit,measurement_semantics\nD-800x500,DCT-1,area,m2,developed_surface_area_calculated\n")
    r = duct_area.calculate(p("diff.dxf"), p("tag.csv"))[0]
    check("diffuser cross lines are not counted as duct: length stays 10 m", abs(float(r["centerline_length_m"]) - 10) < 1e-9, r)
    check("symbol linework and the closed outline are disclosed; row is Partial",
          "2 line(s) lying inside closed outlines excluded" in r["evidence"] and r["status"].startswith("Partial"), r["evidence"])
    doc = ezdxf.new("R2013"); doc.header["$INSUNITS"] = 4; ms = doc.modelspace()
    ms.add_line((0, 0), (10000, 0), dxfattribs={"layer": "SUP"})
    ms.add_lwpolyline([(4700, -300), (5300, -300), (5300, 300), (4700, 300)], close=True, dxfattribs={"layer": "SUP"})
    ms.add_line((4700, -300), (5300, 300), dxfattribs={"layer": "SUP"}); ms.add_line((5300, -300), (4700, 300), dxfattribs={"layer": "SUP"})
    ms.add_text("800x500", dxfattribs={"layer": "TXT", "insert": (2000, 200)})
    doc.saveas(p("difflab.dxf"))
    r = rows_of("difflab.dxf", "dl.csv")
    s = r["SA-1@800x500"]
    check("label mode: symbol lines excluded, closed outline disclosed, row Partial",
          abs(float(s["centerline_length_m"]) - 10) < 1e-9 and s["status"].startswith("Partial")
          and "closed outline(s) on the duct layer excluded" in s["evidence"] and "symbol linework" in s["evidence"], s)

    # ---------- 4. vertical runs ----------
    doc = ezdxf.new("R2013"); doc.header["$INSUNITS"] = 4; ms = doc.modelspace()
    ms.add_line((0, 0), (20000, 0), dxfattribs={"layer": "P-DN25"})
    doc.saveas(p("plan.dxf"))
    write(p("map.csv"), "layer,item_id,measure,unit,measurement_semantics,confidence,mapping_approved_by,mapping_approved_at,mapping_revision\n"
                        "P-DN25,P-1,length,m,centerline_length,high,QA,2026-12-14,A\nP-DN32,P-2,length,m,centerline_length,high,QA,2026-12-14,A\n")
    write(p("boq.csv"), "item_id,description,unit,qty\nP-1,Pipe DN25,m,26\nP-2,Pipe DN32 riser,m,9\n")
    r = run("dxf_takeoff.py", "takeoff", p("plan.dxf"), p("map.csv"), "-o", p("t0.csv"))
    t0 = {x["item_id"]: x for x in csv.DictReader(open(p("t0.csv"), encoding="utf-8"))}
    check("plan length rows say vertical runs are not included", "vertical risers" in t0["P-1"]["notes"], t0["P-1"]["notes"])
    run("reconcile.py", p("boq.csv"), p("t0.csv"), "-o", p("r0.csv"))
    r0 = {x["item_id"]: x for x in csv.DictReader(open(p("r0.csv"), encoding="utf-8"))}
    check("plan shortfall explained as missing vertical runs", "vertical runs are not included" in r0["P-1"]["action"], r0["P-1"])
    check("vertical-only item: 'Mapped layer not in drawing' with guidance, not 'invalid quantity'",
          r0["P-2"]["status"] == "Mapped layer not in drawing" and "--risers" in r0["P-2"]["action"], r0["P-2"])
    write(p("ris.csv"), "item_id,length_m,source,approval_status,approved_by,approved_at\n"
                        "P-1,6,Riser diagram M-501,approved,QA,2026-12-14\nP-2,9,Riser diagram M-501,approved,QA,2026-12-14\n")
    r = run("dxf_takeoff.py", "takeoff", p("plan.dxf"), p("map.csv"), "-o", p("t1.csv"), "--risers", p("ris.csv"))
    check("approved vertical-run rows accepted", r.returncode == 0, r.stderr)
    run("reconcile.py", p("boq.csv"), p("t1.csv"), "-o", p("r1.csv"))
    r1 = {x["item_id"]: x for x in csv.DictReader(open(p("r1.csv"), encoding="utf-8"))}
    check("plan 20 m + approved vertical 6 m = 26 m matches the BOQ", r1["P-1"]["status"].startswith("Matched") and float(r1["P-1"]["drawing_qty"]) == 26, r1["P-1"])
    check("vertical-only item reconciles from the schedule alone", r1["P-2"]["status"].startswith("Matched")
          and "vertical-run schedule only" in r1["P-2"]["action"], r1["P-2"])
    write(p("ris2.csv"), "item_id,length_m,source,approval_status,approved_by,approved_at\nP-1,6,sketch,pending,,\n")
    run("dxf_takeoff.py", "takeoff", p("plan.dxf"), p("map.csv"), "-o", p("t2.csv"), "--risers", p("ris2.csv"))
    run("reconcile.py", p("boq.csv"), p("t2.csv"), "-o", p("r2.csv"))
    r2 = {x["item_id"]: x for x in csv.DictReader(open(p("r2.csv"), encoding="utf-8"))}
    check("unapproved vertical-run row is not summed", r2["P-1"]["status"] == "Multiple takeoff rows" and "Unverified" in r2["P-1"]["action"], r2["P-1"])
    write(p("ris3.csv"), "item_id,length_m,source,approval_status,approved_by,approved_at\nP-9,6,x,approved,QA,2026-12-14\nP-1,-2,x,approved,QA,2026-12-14\n")
    r = run("dxf_takeoff.py", "takeoff", p("plan.dxf"), p("map.csv"), "-o", p("t3.csv"), "--risers", p("ris3.csv"))
    t3 = [x for x in csv.DictReader(open(p("t3.csv"), encoding="utf-8")) if x["layer"].startswith("vertical-run")]
    check("unmapped item and negative length rejected row by row, exit code 2",
          r.returncode == 2 and len(t3) == 2 and all(x["status"].startswith("Rejected") for x in t3), (r.returncode, t3))
    r = run("run_estimate.py", "--out", p("pipe"), "--boq", p("boq.csv"), "--dxf", p("plan.dxf"), "--mapping", p("map.csv"), "--risers", p("ris.csv"))
    man = json.load(open(os.path.join(p("pipe"), "run_manifest.json"), encoding="utf-8"))
    check("run_estimate passes --risers and records its hash", "risers" in man["inputs"] and r.returncode == 0, r.stderr)

    # ---------- 5. IFC property-set length verified against geometry ----------
    import ifcopenshell, ifcopenshell.api as api, numpy as np
    f = ifcopenshell.file(schema="IFC4")
    api.run("root.create_entity", f, ifc_class="IfcProject", name="T")
    api.run("unit.assign_unit", f)                      # millimetre project
    ctx = api.run("context.add_context", f, context_type="Model")
    body = api.run("context.add_context", f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=ctx)
    def seg(name, length_m, pset_len):
        s = api.run("root.create_entity", f, ifc_class="IfcPipeSegment", name=name)
        api.run("geometry.edit_object_placement", f, product=s, matrix=np.eye(4))
        rep = api.run("geometry.add_profile_representation", f, context=body, profile=f.createIfcCircleProfileDef("AREA", None, None, 50.0), depth=length_m)
        api.run("geometry.assign_representation", f, product=s, representation=rep)
        ps = api.run("pset.add_pset", f, product=s, name="PSet_Revit_Dimensions")
        api.run("pset.edit_pset", f, pset=ps, properties={"Length": pset_len, "Size": "100 mmø", "Diameter": 0.328})
    seg("ok", 3.0, 3000.0)          # 3000 mm in a mm project = the 3 m body
    seg("wrong", 3.0, 9842.5)       # value in another unit
    f.write(p("t.ifc"))
    r = run("drawing_reader.py", p("t.ifc"), "--output", p("t.json"))
    items = {i["name"]: i for i in json.load(open(p("t.json")))["items"]}
    ok = items["ok"]
    check("property-set length accepted after matching geometry (3 m)",
          ok["measurement_status"] == "pset_length_geometry_verified_review_required" and abs(ok["quantities"][0]["value"] - 3.0) < 1e-9, ok)
    check("property-set length that disagrees with geometry is rejected", items["wrong"]["measurement_status"] == "pset_length_rejected_geometry_mismatch")
    check("diameter property is not read as a number; size kept as text",
          not any(q["quantity_name"] == "Diameter" for q in ok["quantities"]) and ok["size_text"] == "100 mmø")

print(f"RESULT: {len(passed)}/{len(passed)} v1.13.0 checks passed")
