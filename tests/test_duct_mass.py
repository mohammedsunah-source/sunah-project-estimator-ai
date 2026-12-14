#!/usr/bin/env python3
"""Adversarial tests for evidence-gated SMACNA gauge/thickness and duct mass."""
import csv, os, sys, tempfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,"scripts"))
import duct_mass

def check(name,condition):
    print(("PASS " if condition else "FAIL ")+name)
    if not condition: raise AssertionError(name)

def write(path,fields,rows):
    with open(path,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

with tempfile.TemporaryDirectory() as d:
    area=os.path.join(d,"area.csv");spec=os.path.join(d,"spec.csv");table=os.path.join(d,"table.csv")
    af=["item_id","layer","qty","unit","width_mm","height_mm","diameter_mm","status"]
    sf=sorted(duct_mass.SPEC_FIELDS)
    tf=sorted(duct_mass.TABLE_FIELDS)
    write(area,af,[{"item_id":"D-01","layer":"D-800x500","qty":"26","unit":"m2","width_mm":"800","height_mm":"500","diameter_mm":"","status":"Calculated from tag — engineer review required"}])
    base_spec={"item_id":"D-01","standard":"SMACNA HVAC Duct Construction Standards - Metal & Flexible","edition":"4th Edition (2020)","material":"Galvanized steel","pressure_class_pa":"500","construction_type":"TDF","density_kg_m3":"7850","density_source":"TEST ONLY: approved material specification","project_spec_ref":"TEST-DS-01","approval_status":"Approved"}
    base_table={"standard":base_spec["standard"],"edition":base_spec["edition"],"material":"Galvanized steel","pressure_class_pa":"500","shape":"rectangular","construction_type":"TDF","min_dimension_mm":"0","max_dimension_mm":"1000","gauge":"TEST-20","thickness_mm":"0.8","reinforcement_type":"TEST bar","reinforcement_spacing_mm":"1200","source_table":"TEST ONLY — not a SMACNA table transcription","source_page":"TEST-PAGE","approval_status":"Approved"}
    write(spec,sf,[base_spec]);write(table,tf,[base_table])
    r=duct_mass.calculate(area,spec,table)[0]
    check("theoretical sheet mass = 26 × 0.0008 × 7850 = 163.28 kg",abs(float(r["net_sheet_mass_kg"])-163.28)<1e-9)
    check("gauge, thickness, reinforcement and evidence traceable",r["gauge"]=="TEST-20" and r["thickness_mm"]==0.8 and r["reinforcement_spacing_mm"]=="1200" and "TEST-PAGE" in r["mass_evidence"])
    check("reinforcement mass explicitly excluded", "excludes reinforcement" in r["mass_evidence"])
    # Missing lookup must not invent a gauge or weight.
    write(table,tf,[])
    r=duct_mass.calculate(area,spec,table)[0]
    check("missing SMACNA lookup produces pending and blank mass",r["net_sheet_mass_kg"]=="" and r["mass_status"].startswith("Pending"))
    # Unapproved table row is not used.
    bad={**base_table,"approval_status":"Draft"};write(table,tf,[bad])
    r=duct_mass.calculate(area,spec,table)[0]
    check("unapproved gauge row is blocked",r["net_sheet_mass_kg"]=="" and "not approved" in r["mass_status"])
    # Overlapping approved rows are ambiguous.
    second={**base_table,"gauge":"TEST-22","thickness_mm":"0.7","source_page":"TEST-PAGE-2"}
    write(table,tf,[base_table,second]);r=duct_mass.calculate(area,spec,table)[0]
    check("overlapping lookup rows are rejected as ambiguous",r["net_sheet_mass_kg"]=="" and "ambiguous" in r["mass_status"])
    # Partial area is never converted into a complete mass.
    write(table,tf,[base_table]);write(area,af,[{"item_id":"D-01","layer":"D-800x500","qty":"26","unit":"m2","width_mm":"800","height_mm":"500","diameter_mm":"","status":"Partial — review"}])
    r=duct_mass.calculate(area,spec,table)[0]
    check("partial developed area cannot produce mass",r["net_sheet_mass_kg"]=="" and r["mass_status"].startswith("Pending"))
    # Unapproved material spec is blocked.
    write(area,af,[{"item_id":"D-01","layer":"D-800x500","qty":"26","unit":"m2","width_mm":"800","height_mm":"500","diameter_mm":"","status":"Calculated from tag — engineer review required"}])
    write(spec,sf,[{**base_spec,"approval_status":"Draft"}]);r=duct_mass.calculate(area,spec,table)[0]
    check("unapproved material/pressure specification is blocked",r["net_sheet_mass_kg"]=="" and "not approved" in r["mass_status"])
    # Round duct needs a matching round lookup; rectangular row cannot be reused.
    write(spec,sf,[base_spec]);write(area,af,[{"item_id":"D-01","layer":"D-500","qty":"15.708","unit":"m2","width_mm":"","height_mm":"","diameter_mm":"500","status":"Calculated from tag — engineer review required"}])
    r=duct_mass.calculate(area,spec,table)[0]
    check("rectangular lookup cannot be applied to round duct",r["net_sheet_mass_kg"]=="" and r["mass_status"].startswith("Pending"))
    # Negative and non-finite values are rejected.
    try:
        write(table,tf,[{**base_table,"thickness_mm":"-0.8"}]);duct_mass.calculate(area,spec,table);invalid=False
    except ValueError: invalid=True
    check("negative sheet thickness is rejected",invalid)
    # 120-floor tower: ten duct sizes, each represents 120 straight 10 m runs.
    sizes=[(500+i*50,300+i*20) for i in range(10)]
    area_rows=[];spec_rows=[];table_rows=[];expected=0.0
    for i,(w,h) in enumerate(sizes):
        item=f"TOWER-{i+1}";dim=max(w,h);a=2*(w+h)/1000*1200;th=0.6+i*0.05
        area_rows.append({"item_id":item,"layer":f"D-{w}x{h}","qty":str(a),"unit":"m2","width_mm":str(w),"height_mm":str(h),"diameter_mm":"","status":"Calculated from tag — engineer review required"})
        spec_rows.append({**base_spec,"item_id":item})
        table_rows.append({**base_table,"min_dimension_mm":str(dim),"max_dimension_mm":str(dim),"gauge":f"TEST-{i+1}","thickness_mm":str(th),"source_page":f"TEST-PAGE-{i+1}"})
        expected+=a*(th/1000)*7850
    write(area,af,area_rows);write(spec,sf,spec_rows);write(table,tf,table_rows)
    tower=duct_mass.calculate(area,spec,table)
    check("120-floor / 1,200-run mass stress: all ten size classes calculated",len(tower)==10 and all(x["net_sheet_mass_kg"]!="" for x in tower))
    check("120-floor mass stress: aggregate net sheet mass matches independent sum",abs(sum(float(x["net_sheet_mass_kg"]) for x in tower)-expected)<0.01)
print("RESULT: 12/12 duct mass adversarial checks passed")
