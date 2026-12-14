#!/usr/bin/env python3
"""Adversarial tests for developed duct surface area calculation."""
import csv, os, sys, tempfile, math
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,"scripts"))
import duct_area

passed=[]
def check(name, cond):
    print(("PASS " if cond else "FAIL ")+name)
    if not cond: raise AssertionError(name)
    passed.append(name)

def pairs(*items): return "".join(f"{c}\n{v}\n" for c,v in items)
def fixture(path, units=4, entities=""):
    with open(path,"w") as f:
        f.write(pairs((0,"SECTION"),(2,"HEADER"),(9,"$INSUNITS"),(70,units),(0,"ENDSEC"),(0,"SECTION"),(2,"ENTITIES"))+entities+pairs((0,"ENDSEC"),(0,"EOF")))
def line(layer,x1,y1,x2,y2):
    return pairs((0,"LINE"),(8,layer),(10,x1),(20,y1),(30,0),(11,x2),(21,y2),(31,0))
def mapping(path, layer="D-800x500", **extra):
    fields={"layer":layer,"item_id":"DCT-1","measure":"area","unit":"m2","measurement_semantics":"developed_surface_area_calculated","note":"duct"}
    fields.update(extra)
    with open(path,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(fields)); w.writeheader(); w.writerow(fields)

with tempfile.TemporaryDirectory() as d:
    dx=os.path.join(d,"a.dxf"); mp=os.path.join(d,"m.csv")
    # 10 m straight centreline at 800x500 mm.
    fixture(dx,4,line("D-800x500",0,0,10000,0)); mapping(mp)
    r=duct_area.calculate(dx,mp)[0]
    check("800x500 × 10 m = 26 m²",abs(float(r["qty"])-26)<1e-9)
    check("centerline length and perimeter exposed",r["centerline_length_m"]==10 and r["perimeter_m"]==2.6)
    # Polyline multi-segment and reversed duplicate are deduplicated.
    pl=pairs((0,"LWPOLYLINE"),(8,"D-600x400"),(90,3),(70,0),(10,0),(20,0),(10,3000),(20,0),(10,3000),(20,4000))
    fixture(dx,4,pl); mapping(mp,"D-600x400")
    r=duct_area.calculate(dx,mp)[0]
    check("polyline multi-segment centerline length",abs(float(r["centerline_length_m"])-7)<1e-9 and abs(float(r["qty"])-14)<1e-9)
    fixture(dx,4,line("D-600x400",0,0,3000,0)+line("D-600x400",3000,0,0,0)); mapping(mp,"D-600x400")
    r=duct_area.calculate(dx,mp)[0]
    check("reversed duplicate LINE is counted once",abs(float(r["centerline_length_m"])-3)<1e-9)
    # Circular duct perimeter.
    fixture(dx,4,line("D-500",0,0,10000,0)); mapping(mp,"D-500")
    r=duct_area.calculate(dx,mp)[0]
    check("round duct πDL",abs(float(r["qty"])-math.pi*0.5*10)<1e-6)
    # Missing size, unknown units and invalid semantics are hard failures / unmeasured.
    fixture(dx,4,line("D-UNKNOWN",0,0,1000,0)); mapping(mp,"D-UNKNOWN")
    r=duct_area.calculate(dx,mp)[0]
    check("missing duct tag never produces a quantity",r["qty"]=="" and r["status"].startswith("Unmeasured"))
    fixture(dx,0,line("D-800x500",0,0,10000,0)); mapping(mp)
    try: duct_area.calculate(dx,mp); unknown=False
    except ValueError: unknown=True
    check("unknown $INSUNITS rejected",unknown)
    # INSERT blocks are never silently included in straight duct area.
    fixture(dx,4,line("D-800x500",0,0,10000,0)+pairs((0,"INSERT"),(8,"D-800x500"),(2,"ELBOW_90"),(10,5000),(20,0)))
    mapping(mp); r=duct_area.calculate(dx,mp)[0]
    check("fitting INSERT excluded and disclosed",abs(float(r["qty"])-26)<1e-9 and "INSERT fitting/block" in r["evidence"])
    # A fitting-only layer cannot become a false zero-area duct quantity.
    fixture(dx,4,pairs((0,"INSERT"),(8,"D-800x500"),(2,"ELBOW_90"),(10,0),(20,0))); mapping(mp)
    r=duct_area.calculate(dx,mp)[0]
    check("fitting-only layer remains unmeasured, not zero",r["qty"]=="" and r["status"].startswith("Unmeasured"))
    # Size may be explicitly provided in mapping, not geometrically guessed.
    fixture(dx,4,line("DUCT-MAIN",0,0,10000,0)); mapping(mp,"DUCT-MAIN",width_mm="800",height_mm="500")
    r=duct_area.calculate(dx,mp)[0]
    check("explicit mapping dimensions accepted",abs(float(r["qty"])-26)<1e-9)
    # 120-floor tower stress: 1,200 runs across ten explicit duct sizes.
    entities=[]
    sizes=[(500+i*50,300+i*20) for i in range(10)]
    for floor in range(120):
        for idx,(w,h) in enumerate(sizes):
            x=floor*20000; y=idx*2000
            entities.append(line(f"D-{w}x{h}",x,y,x+10000,y))
    fixture(dx,4,"".join(entities))
    with open(mp,"w",newline="") as f:
        fields=["layer","item_id","measure","unit","measurement_semantics","note"]
        wri=csv.DictWriter(f,fieldnames=fields); wri.writeheader()
        for idx,(w,h) in enumerate(sizes):
            wri.writerow({"layer":f"D-{w}x{h}","item_id":f"TOWER-{idx+1}","measure":"area","unit":"m2","measurement_semantics":"developed_surface_area_calculated","note":"tower riser"})
    tower=duct_area.calculate(dx,mp)
    check("120-floor / 1,200-run stress: ten sizes calculated",len(tower)==10 and all(abs(float(x["centerline_length_m"])-1200)<1e-9 for x in tower))
    check("120-floor stress: total developed area independently sums",abs(sum(float(x["qty"]) for x in tower)-sum(2*(w+h)/1000*1200 for w,h in sizes))<1e-4)
check("formula injection in duct-area CSV neutralized", duct_area.safe_csv_value("  =1+1").startswith("'  ="))
check("ordinary CSV text is preserved", duct_area.safe_csv_value("Duct item") == "Duct item")
check("numeric CSV values are preserved", duct_area.safe_csv_value(26.5) == 26.5)
print(f"RESULT: {len(passed)}/{len(passed)} duct-area adversarial checks passed")
