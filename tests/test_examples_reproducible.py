#!/usr/bin/env python3
"""Re-run the bundled examples with the current scripts so they cannot silently go stale.

Checks only what the example data supports: measured quantities, rejection of polygon
area as duct developed area, developed duct area from size tags, and that the workbook
builds with the current sheet set. Example data is synthetic; nothing here is an approval.
"""
import csv, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
SIM = os.path.join(ROOT, "examples", "simulation-v1.7.2")
VILLA = os.path.join(ROOT, "examples", "villa-300m-pipes-1120m2-ducts", "inputs")

passed = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f" :: {detail}"))
    if not cond: raise AssertionError(name)
    passed.append(name)
def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True)
def read_csv(path):
    with open(path, encoding="utf-8") as fh: return list(csv.DictReader(fh))

SHEETS = ["Supplier Register", "RFQ Tracker", "Quotation Lines", "Commercial Comparison",
          "Exceptions & Clarifications", "Assumptions & Evidence"]

with tempfile.TemporaryDirectory() as d:
    p = lambda n: os.path.join(d, n)
    import openpyxl

    # Simulation v1.7.2
    r = run("dxf_takeoff.py", "takeoff", os.path.join(SIM, "sample.dxf"), os.path.join(SIM, "mapping.csv"), "-o", p("sim_tk.csv"))
    tk = {x["item_id"]: x for x in read_csv(p("sim_tk.csv"))}
    check("simulation takeoff runs; only DCT-014 rejected (exit 2)", r.returncode == 2 and tk["DCT-014"]["status"].startswith("Rejected"), r.stderr)
    stored = {x["item_id"]: x["qty"] for x in read_csv(os.path.join(SIM, "takeoff.csv"))}
    for item in ("CHW-001", "CHW-002", "FCU-01", "PLB-022"):
        check(f"simulation {item} quantity equals stored historical value ({stored[item]})", float(tk[item]["qty"]) == float(stored[item]), tk[item])
    r = run("reconcile.py", os.path.join(SIM, "boq.csv"), p("sim_tk.csv"), "-o", p("sim_rc.csv"))
    rc = {x["item_id"]: x for x in read_csv(p("sim_rc.csv"))}
    check("simulation reconciliation runs and does not accept unverified mapping rows",
          r.returncode == 0 and rc["CHW-001"]["status"] == "Drawing measurement not accepted", rc.get("CHW-001"))
    r = run("build_workbook.py", os.path.join(SIM, "quotation_lines.csv"), "-o", p("sim.xlsx"), "--reconciliation", p("sim_rc.csv"))
    check("simulation workbook builds with the current sheet set",
          r.returncode == 0 and all(s in openpyxl.load_workbook(p("sim.xlsx")).sheetnames for s in SHEETS + ["Reconciliation"]), r.stderr)

    # Villa benchmark
    r = run("dxf_takeoff.py", "takeoff", os.path.join(VILLA, "villa_complete_mep.dxf"), os.path.join(VILLA, "mapping.csv"), "-o", p("v_tk.csv"))
    rows = read_csv(p("v_tk.csv"))
    pipes = [x for x in rows if x["item_id"].startswith("PIP-")]
    ducts = [x for x in rows if x["item_id"].startswith("DCT-")]
    check("villa takeoff: 9 pipe items total 300 m", len(pipes) == 9 and abs(sum(float(x["qty"]) for x in pipes) - 300) < 1e-6, pipes)
    check("villa takeoff: duct polygon-area rows rejected individually, exit 2",
          r.returncode == 2 and ducts and all(x["status"].startswith("Rejected") and x["qty"] == "" for x in ducts))
    r = run("duct_area.py", os.path.join(VILLA, "villa_complete_mep.dxf"), os.path.join(VILLA, "mapping.csv"), "-o", p("v_da.csv"))
    da = read_csv(p("v_da.csv"))
    # The villa duct layers hold closed rectangles (flattened panel outlines), not centerlines.
    # Their perimeter must not be used as a run length (it previously gave ~2x the area).
    check("villa duct layers (closed outlines only) stay unmeasured, no area invented",
          r.returncode == 0 and len(da) == len(ducts) and all(x["qty"] == "" and "closed outlines only" in x["status"] for x in da), da)
    r = run("build_workbook.py", os.path.join(VILLA, "quotation_lines.csv"), "--boq", os.path.join(VILLA, "boq.csv"), "-o", p("v.xlsx"))
    check("villa workbook builds with the current sheet set",
          r.returncode == 0 and all(s in openpyxl.load_workbook(p("v.xlsx")).sheetnames for s in SHEETS), r.stderr)

print(f"RESULT: {len(passed)}/{len(passed)} example reproducibility checks passed")
