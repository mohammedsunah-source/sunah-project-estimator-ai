#!/usr/bin/env python3
"""Self-contained regression tests: python3 -I tests/run_tests.py
Builds synthetic fixtures (all fictional), runs the scripts, and asserts results
against values computed by hand. Exit code 1 on any failure."""
import csv, os, subprocess, sys, tempfile
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, "..", "scripts")
fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))
    if not cond: fails.append(name)
def run(*args):
    return subprocess.run([sys.executable, "-I", *args], capture_output=True, text=True)
def rd(p): return list(csv.DictReader(open(p, encoding="utf-8")))
def w(p, text): open(p, "w", encoding="utf-8").write(text)

def dxf(units=4, extra=""):
    def pairs(*a): return "".join(f"{c}\n{v}\n" for c, v in a)
    e = ""
    e += pairs((0,"LINE"),(8,"CHW-PIPE"),(10,0),(20,0),(30,0),(11,100000),(21,0),(31,0))      # 100 m
    e += pairs((0,"LINE"),(8,"CHW-PIPE"),(10,100000),(20,0),(30,0),(11,0),(21,0),(31,0))      # duplicate (reversed)
    e += pairs((0,"LWPOLYLINE"),(8,"CHW-PIPE"),(90,3),(70,0),(10,0),(20,5000),(10,2000),(20,5000),(10,2000),(20,6500))  # 3.5 m
    e += pairs((0,"ARC"),(8,"CHW-PIPE"),(10,0),(20,0),(40,500),(50,0),(51,90))                # unsupported
    e += pairs((0,"LWPOLYLINE"),(8,"PLAN-AREA"),(90,4),(70,1),(10,0),(20,0),(10,5000),(20,0),(10,5000),(20,3000),(10,0),(20,3000))  # 15 m2, 16 m
    for k in range(3): e += pairs((0,"INSERT"),(8,"EQUIP"),(2,"AHU"),(10,1000*k),(20,9000))
    e += pairs((0,"POLYLINE"),(8,"PLB"),(70,0))
    for x, y in [(0,0),(0,4000),(3000,4000)]: e += pairs((0,"VERTEX"),(8,"PLB"),(10,x),(20,y))
    e += pairs((0,"SEQEND"),(8,"PLB"))
    e += pairs((0,"LINE"),(8,"UNMAPPED"),(10,0),(20,0),(30,0),(11,999),(21,0),(31,0))
    hdr = pairs((0,"SECTION"),(2,"HEADER"),(9,"$INSUNITS"),(70,units),(0,"ENDSEC")) if units is not None else pairs((0,"SECTION"),(2,"HEADER"),(0,"ENDSEC"))
    return hdr + pairs((0,"SECTION"),(2,"ENTITIES")) + e + extra + pairs((0,"ENDSEC"),(0,"EOF"))

with tempfile.TemporaryDirectory() as d:
    p = lambda n: os.path.join(d, n)
    w(p("a.dxf"), dxf()); w(p("nounits.dxf"), dxf(units=None))
    w(p("map.csv"), "layer,item_id,measure,unit,confidence,note,measurement_semantics\nCHW-PIPE,CHW-001,length,m,High,,centerline_length\nPLAN-AREA,AREA-014,area,m2,Medium,,plan_polygon_area\nEQUIP,EQ-001,count,nr,High,,equipment_count\nPLB,PLB-022,length,m,High,,centerline_length\nNOPE,ZZ-9,length,m,Low,,centerline_length\n")

    r = run(os.path.join(S, "dxf_takeoff.py"), "inspect", p("a.dxf"), "--json"); check("inspect runs", r.returncode == 0, r.stderr)
    import json; j = json.loads(r.stdout)
    check("units detected mm", j["insunits"] == "mm" and j["metres_per_unit"] == 0.001)
    check("duplicate line skipped", j["duplicate_entities_skipped"].get("CHW-PIPE") == 1)
    check("unsupported ARC reported", "CHW-PIPE:ARC" in j["unsupported_entities"])
    r = run(os.path.join(S, "dxf_takeoff.py"), "takeoff", p("nounits.dxf"), p("map.csv"), "-o", p("x.csv"))
    check("unknown units refuse to measure", r.returncode != 0 and "units unknown" in (r.stdout + r.stderr).lower())
    r = run(os.path.join(S, "dxf_takeoff.py"), "takeoff", p("nounits.dxf"), p("map.csv"), "-o", p("x2.csv"), "--units-per-m", "1000")
    check("units override works", r.returncode == 0, r.stderr)

    r = run(os.path.join(S, "dxf_takeoff.py"), "takeoff", p("a.dxf"), p("map.csv"), "-o", p("tk.csv")); check("takeoff runs", r.returncode == 0, r.stderr)
    t = {x["item_id"]: x for x in rd(p("tk.csv"))}
    check("pipe length 103.5 m (dup skipped)", t["CHW-001"]["qty"] == "103.5", t["CHW-001"]["qty"])
    check("pipe flagged partial (arc not measured)", t["CHW-001"]["status"].startswith("Partial"))
    check("plan polygon area 15 m2", t["AREA-014"]["qty"] == "15.0", t["AREA-014"]["qty"])
    check("block count 3", t["EQ-001"]["qty"] == "3.0")
    check("legacy POLYLINE 7 m", t["PLB-022"]["qty"] == "7.0", t["PLB-022"]["qty"])
    check("missing layer reported", t["ZZ-9"]["status"] == "Layer not found in drawing")
    check("unmapped layer never quantified", "UNMAPPED" not in open(p("tk.csv")).read())

    w(p("boq.csv"), "item_id,description,unit,qty\nCHW-001,DN100 pipe,m,100\nDCT-014,Duct,m2,14\nEQ-001,AHU,nr,3\nPLB-022,DN50,m,7\nEQ-002,FCU,nr,10\nKG-1,Duct kg,kg,500\nDUP-1,a,m,1\nDUP-1,b,m,2\nBLK-1,blank qty,m,\n")
    with open(p("tk.csv"), "a", encoding="utf-8", newline="") as fh:
        fh.write("KG-1,,,,m2,300,,,\nNEW-001,,,,m,42,,,\n") if False else None
    rows = [x for x in rd(p("tk.csv")) if x["item_id"] != "ZZ-9"]
    # Synthetic DCT-014 reconciliation input is intentionally independent of DXF area mapping.
    rows += [{"item_id": "DCT-014", "unit": "m2", "qty": "15", "evidence": "synthetic reconciliation fixture"}]
    rows += [{"item_id": "KG-1", "unit": "m2", "qty": "86", "evidence": "t"}, {"item_id": "NEW-001", "unit": "m2", "qty": "42", "evidence": "t"},
             {"item_id": "BLK-1", "unit": "m", "qty": "10", "evidence": "t"}]
    with open(p("tk2.csv"), "w", encoding="utf-8", newline="") as fh:
        cw = csv.DictWriter(fh, fieldnames=["item_id", "unit", "qty", "evidence"], extrasaction="ignore"); cw.writeheader(); cw.writerows(rows)
    r = run(os.path.join(S, "reconcile.py"), p("boq.csv"), p("tk2.csv"), "-o", p("rec.csv"), "--tolerance", "5"); check("reconcile runs", r.returncode == 0, r.stderr)
    R = {}
    for x in rd(p("rec.csv")): R.setdefault(x["item_id"], x)
    check("+3.50% matched", R["CHW-001"]["variance_pct"] == "+3.50" and R["CHW-001"]["status"].startswith("Matched"), str(R["CHW-001"]))
    check("+7.14% review required", R["DCT-014"]["variance_pct"] == "+7.14" and R["DCT-014"]["status"] == "Review Required")
    check("0% matched", R["EQ-001"]["variance_pct"] == "+0.00")
    check("drawing omission", R["EQ-002"]["status"] == "Potential drawing omission")
    check("unit mismatch not compared", R["KG-1"]["status"] == "Unit mismatch" and R["KG-1"]["variance_pct"] == "")
    check("duplicate ID flagged", R["DUP-1"]["status"] == "Duplicate BOQ item ID")
    check("blank BOQ qty no percentage", R["BLK-1"]["status"] == "BOQ qty missing" and R["BLK-1"]["variance_pct"] == "")
    check("missing BOQ item flagged", R["NEW-001"]["status"] == "Potential missing BOQ item" and "not an approved variation" in R["NEW-001"]["action"])

    w(p("q.csv"), "supplier,boq_ref,description,manufacturer_model,compliance,unit,qty,unit_rate,currency,tax_pct,freight,lead_time,validity,source,verification,tax_basis,tax_source,tax_date,tax_jurisdiction,tax_effective_date,tax_publisher,tax_applicability,tax_confidence,freight_basis,freight_source,freight_date,freight_scope,freight_publisher,freight_inclusions,freight_exclusions,freight_confidence\n"
      "A,V-1,Valve,M1,Comply,nr,10,100,SAR,15,50,6w,30d,qa.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qa.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\nB,V-1,Valve,M2,Deviation,nr,10,80,SAR,15,0,4w,30d,qb.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qb.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\nC,V-1,Valve,M3,Comply,nr,10,20,EUR,15,0,4w,30d,qc.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qc.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\nD,V-2,Pump,M4,Comply,nr,2,not stated,SAR,15,0,8w,30d,qd.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qd.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\n")
    r = run(os.path.join(S, "build_workbook.py"), p("q.csv"), "-o", p("o.xlsx"), "--reconciliation", p("rec.csv")); check("workbook builds", r.returncode == 0, r.stderr)
    wb = load_workbook(p("o.xlsx"))
    check("5 required sheets", all(s in wb.sheetnames for s in ["Supplier Register", "RFQ Tracker", "Quotation Lines", "Commercial Comparison", "Exceptions & Clarifications"]))
    ql = wb["Quotation Lines"]; check("formula present (not hardcoded)", str(ql["J2"].value).startswith("=") and str(ql["N2"].value).startswith("="))
    # recalc with LibreOffice to verify formula results
    out = subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", os.path.join(d, "rc"), p("o.xlsx")], capture_output=True, text=True)
    if os.path.exists(os.path.join(d, "rc", "o.xlsx")):
        v = load_workbook(os.path.join(d, "rc", "o.xlsx"), data_only=True)["Quotation Lines"]
        check("A delivered total = 1000+150+50 = 1200", v["N2"].value == 1200, v["N2"].value)
        check("B delivered total = 800+120 = 920", v["N3"].value == 920, v["N3"].value)
        check("non-numeric rate leaves blank (not inferred)", v["N5"].value in (None, ""), v["N5"].value)
    else:
        print("SKIP formula recalculation (LibreOffice unavailable)")
    ex = [r[0].value + "|" + str(r[1].value) for r in wb["Exceptions & Clarifications"].iter_rows(min_row=2)]
    check("mixed currency logged, no conversion", any("mixed currencies" in x for x in ex))
    check("non-compliant offer logged", any("Deviation" in x for x in ex))
    check("non-numeric rate logged", any("qty/unit_rate not numeric" in x for x in ex))
    cc = [[c.value for c in r] for r in wb["Commercial Comparison"].iter_rows(min_row=2)]
    check("deviation offer marked NOT ranked", any(r[1] == "B" and "HOLD" in str(r[5]) for r in cc))

    # ---- v1.10.0: boq_validate.py ----
    import hashlib
    w(p("vb.csv"), "item_id,description,unit,qty,rate,amount,system\n"
      "P-1,Pipe DN25,m,10,5,50,CW\nP-2,Pipe DN32,m,,5,,CW\nP-3,Pipe DN40,m,abc,5,,CW\nP-3,Pipe dup,m,2,5,10,CW\n"
      "P-4,Pipe DN50,lm,5,10,60,CW\nP-5,Pipe DN25,m2,3,1,3,CW\nP-6,Valve,xyz,1,,,CW\nP-7,Provisional sum for testing,ls,1,100,100,CW\n"
      ",Subtotal,,,,200,\nP-8,Pipe DN50,m,5,10,50,CW\nP-9,Neg,m,-2,1,-2,CW\nP-10,Zero,m,0,1,0,CW\n")
    h0 = hashlib.sha256(open(p("vb.csv"), "rb").read()).hexdigest()
    r = run(os.path.join(S, "boq_validate.py"), p("vb.csv"), "-o", p("vi.csv")); check("boq_validate runs", r.returncode == 0, r.stderr)
    V = [(x["item_id"], x["severity"], x["check"]) for x in rd(p("vi.csv"))]
    has = lambda iid, chk: any(a == iid and c == chk for a, _, c in V)
    check("BOQ: blank qty flagged", has("P-2", "Missing qty"))
    check("BOQ: non-numeric qty flagged", has("P-3", "Non-numeric qty"))
    check("BOQ: duplicate ID flagged", has("P-3", "Duplicate item ID"))
    check("BOQ: line arithmetic error (5 x 10 != 60)", has("P-4", "Line arithmetic"))
    check("BOQ: unit inconsistency for same description", any(c == "Unit inconsistency" for _, _, c in V))
    check("BOQ: unrecognised unit flagged", has("P-6", "Unrecognised unit"))
    check("BOQ: unrecognised unit is hard ERROR", any(a == "P-6" and sev == "ERROR" and c == "Unrecognised unit" for a, sev, c in V))
    check("BOQ: provisional item noted", has("P-7", "Provisional / allowance"))
    check("BOQ: subtotal mismatch flagged", any(c == "Total arithmetic" for _, _, c in V))
    check("BOQ: possible duplicate item flagged", any(c == "Possible duplicate item" for _, _, c in V))
    check("BOQ: negative qty flagged", has("P-9", "Negative qty"))
    check("BOQ: zero qty warned", has("P-10", "Zero qty"))
    check("BOQ: mixed unit spellings noted (m / lm)", any(c == "Mixed unit spellings" for _, _, c in V))
    check("BOQ file never modified", hashlib.sha256(open(p("vb.csv"), "rb").read()).hexdigest() == h0)
    w(p("vbad.csv"), "foo,bar\n1,2\n"); r = run(os.path.join(S, "boq_validate.py"), p("vbad.csv"), "-o", p("vx.csv"))
    check("BOQ: missing required columns refused", r.returncode == 2)

    # ---- v1.10.0: quantity cross-check + LOWEST flag ----
    w(p("qb.csv"), "item_id,description,unit,qty\nV-1,Valve,nr,10\nV-2,Pump,nr,2\n")
    w(p("q3.csv"), "supplier,boq_ref,description,manufacturer_model,compliance,unit,qty,unit_rate,currency,tax_pct,freight,lead_time,validity,source,verification,tax_basis,tax_source,tax_date,tax_jurisdiction,tax_effective_date,tax_publisher,tax_applicability,tax_confidence,freight_basis,freight_source,freight_date,freight_scope,freight_publisher,freight_inclusions,freight_exclusions,freight_confidence\n"
      "A,V-1,Valve,M1,Comply,nr,10,100,SAR,0,0,6w,30d,qa.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qa.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\nB,V-1,Valve,M2,Comply,nr,12,50,SAR,0,0,4w,30d,qb.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qb.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\nC,V-1,Valve,M3,Comply,No.,10,90,SAR,0,0,4w,30d,qc.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qc.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\nD,V-1,Valve,M4,Deviation,nr,10,10,SAR,0,0,4w,30d,qd.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qd.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\nE,V-2,Pump,M5,Comply,nr,2,500,SAR,0,0,8w,30d,qe.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qe.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\nF,V-9,Ghost,M6,Comply,nr,1,5,SAR,0,0,8w,30d,qf.pdf,verified,Official rate,https://tax.gov.example/rate,2026-12-11,South Africa,2026-04-01,National Revenue Service,Applicable to project supply,High,Supplier quoted,qf.pdf,2026-12-11,Delivered to project,Quote supplier,Delivery to site,Offloading excluded,High\n")
    r = run(os.path.join(S, "build_workbook.py"), p("q3.csv"), "-o", p("o3.xlsx"), "--boq", p("qb.csv")); check("workbook with --boq builds", r.returncode == 0, r.stderr)
    wb3 = load_workbook(p("o3.xlsx")); qc = {r_[1].value + "/" + r_[0].value: r_[18].value for r_ in wb3["Quotation Lines"].iter_rows(min_row=2)}
    check("qty 12 vs BOQ 10 flagged", qc["V-1/B"].startswith("Differs from BOQ"), qc["V-1/B"])
    check("unit 'No.' accepted as nr", qc["V-1/C"] == "OK vs BOQ", qc["V-1/C"])
    check("ref missing from BOQ flagged", qc["V-9/F"].startswith("Ref not found"), qc["V-9/F"])
    ex3 = [str(r_[0].value) for r_ in wb3["Exceptions & Clarifications"].iter_rows(min_row=2)]
    check("qty mismatch logged as exception", any(x.startswith("AUTO-QTY") for x in ex3))
    out = subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", os.path.join(d, "rc3"), p("o3.xlsx")], capture_output=True, text=True)
    if os.path.exists(os.path.join(d, "rc3", "o3.xlsx")):
        cc3 = {(r_[0].value, r_[1].value): r_[8].value for r_ in load_workbook(os.path.join(d, "rc3", "o3.xlsx"), data_only=True)["Commercial Comparison"].iter_rows(min_row=2) if r_[0].value}
        check("LOWEST goes to cheapest compliant qty-OK offer (C, 900)", str(cc3[("V-1", "C")]).startswith("LOWEST"), cc3)
        check("cheaper qty-mismatched offer B not flagged", not cc3[("V-1", "B")], cc3)
        check("cheaper deviation offer D not flagged", not cc3[("V-1", "D")], cc3)
        check("expensive compliant offer A not flagged", not cc3[("V-1", "A")], cc3)
        check("unmatched ref F never flagged LOWEST", not cc3[("V-9", "F")], cc3)
    else:
        print("SKIP LOWEST-flag recalculation (LibreOffice unavailable)")
print("\nALL PASSED" if not fails else f"\n{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
