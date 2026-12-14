#!/usr/bin/env python3
"""Hostile and hallucination-resistance tests for duct thickness/mass selection."""
import csv, json, os, sys, tempfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,"scripts"))
import duct_weight

passed=[]; failed=[]
def check(name, condition):
    (passed if condition else failed).append(name)
    print(("PASS " if condition else "FAIL ")+name)
def base_row():
    return {"item_id":"D-1","layer":"D-800x500","qty":"26","centerline_length_m":"10","perimeter_m":"2.6","duct_shape":"rect","max_dimension_mm":"800","pressure_class":"2 in wg","material":"galvanized_steel","material_grade":"G90","status":"Calculated from tag — engineer review required","basis":"centerline_length × perimeter"}
def valid_schedule():
    return {"standard":{"title":"SMACNA HVAC Duct Construction Standards — Metal and Flexible","edition":"Project-adopted edition, checked against licensed copy","source_document":"Engineer-controlled licensed standard copy","source_page":"Verified page 1","verified_by":"QA engineer declaration","verified_on":"2026-12-14"},
      "rules":[{"shape":"rect","pressure_class":"2 in wg","material":"galvanized_steel","material_grade":"G90","max_dimension_min_mm":0.1,"max_dimension_max_mm":1000,"thickness_mm":0.8,"density_kg_m3":7850,"table_ref":"Engineer-verified table reference"}]}
def fixture(d, rows=None, schedule=None):
    if rows is None: rows=[base_row()]
    area=os.path.join(d,"area.csv"); spec=os.path.join(d,"schedule.json"); out=os.path.join(d,"out.csv")
    with open(area,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(spec,"w",encoding="utf-8") as f: json.dump(valid_schedule() if schedule is None else schedule,f)
    return area,spec,out
with tempfile.TemporaryDirectory() as d:
    a,s,o=fixture(d)
    rows=duct_weight.run(a,s,o)
    check("26 m2 × 0.8 mm × 7850 = 163.28 kg",abs(float(rows[0]["sheet_mass_kg"])-163.28)<1e-8)
    check("thickness and source traceability emitted",rows[0]["thickness_mm"]==0.8 and rows[0]["table_ref"] and rows[0]["source_document"])
    for field in ("pressure_class","material","material_grade","max_dimension_mm"):
        row=base_row(); row[field]=""
        aa,ss,oo=fixture(d,[row])
        z=duct_weight.run(aa,ss,oo)[0]
        check("missing "+field+" fails closed",z["sheet_mass_kg"]=="" and z["status"].startswith("HOLD"))
    mutations=[
      (lambda x:x["standard"].update(title="SMACNA",edition="TBD"),"generic edition rejected"),
      (lambda x:x["standard"].update(title="Generic duct standard"),"non-SMACNA standard rejected"),
      (lambda x:x["standard"].update(verified_on="2026-99-99"),"impossible verification date rejected"),
      (lambda x:x["standard"].update(source_page=""),"missing source page rejected"),
      (lambda x:x["rules"][0].update(table_ref=""),"missing table reference rejected"),
      (lambda x:x["rules"][0].update(thickness_mm=0),"zero thickness rejected"),
      (lambda x:x["rules"][0].update(thickness_mm=100),"absurd thickness rejected"),
      (lambda x:x["rules"][0].update(density_kg_m3=float("nan")),"NaN density rejected"),
      (lambda x:x["rules"][0].update(max_dimension_max_mm=0),"reversed range rejected")]
    for mutate,label in mutations:
        bad=valid_schedule(); mutate(bad); aa,ss,oo=fixture(d,schedule=bad)
        try: duct_weight.load_schedule(ss); ok=False
        except ValueError: ok=True
        check(label,ok)
    bad=valid_schedule(); bad["rules"].append(dict(bad["rules"][0],max_dimension_min_mm=500,max_dimension_max_mm=1200))
    aa,ss,oo=fixture(d,schedule=bad)
    try: duct_weight.load_schedule(ss); overlap=False
    except ValueError: overlap=True
    check("overlapping ranges rejected as ambiguous",overlap)
    for field,value,label in [
        ("pressure_class","10 in wg","wrong pressure class HOLD"),
        ("material","aluminium","wrong material HOLD"),
        ("material_grade","304","wrong material grade HOLD"),
        ("duct_shape","round","wrong shape HOLD"),
        ("max_dimension_mm","1000","upper boundary does not extrapolate")]:
        row=base_row(); row[field]=value; aa,ss,oo=fixture(d,[row])
        z=duct_weight.run(aa,ss,oo)[0]
        check(label,z["sheet_mass_kg"]=="" and z["status"].startswith("HOLD"))
    for mutate,label in [
        (lambda r:r.update(qty="999"),"area mismatch detected"),
        (lambda r:r.update(qty="NaN"),"NaN area rejected"),
        (lambda r:r.update(centerline_length_m="Infinity"),"infinite length rejected"),
        (lambda r:r.update(perimeter_m="-2"),"negative perimeter rejected"),
        (lambda r:r.update(status="Partial — unsupported ARC"),"partial geometry mass blocked"),
        (lambda r:r.update(status="Unmeasured — no size"),"unmeasured geometry mass blocked")]:
        row=base_row(); mutate(row); aa,ss,oo=fixture(d,[row])
        z=duct_weight.run(aa,ss,oo)[0]
        check(label,z["sheet_mass_kg"]=="")
    round_row={"item_id":"R-1","layer":"D-500","qty":str(3.141592653589793*0.5*10),"centerline_length_m":"10","perimeter_m":str(3.141592653589793*0.5),"duct_shape":"round","max_dimension_mm":"500","pressure_class":"2 in wg","material":"galvanized_steel","material_grade":"G90","status":"Calculated from tag — engineer review required","basis":"centerline_length × perimeter"}
    round_rule={"shape":"round","pressure_class":"2 in wg","material":"galvanized_steel","material_grade":"G90","max_dimension_min_mm":0.1,"max_dimension_max_mm":1000,"thickness_mm":0.8,"density_kg_m3":7850,"table_ref":"Round duct verified reference"}
    sch=valid_schedule(); sch["rules"]=[round_rule]
    aa,ss,oo=fixture(d,[round_row],sch); z=duct_weight.run(aa,ss,oo)[0]
    check("round duct mass independently calculated",abs(float(z["sheet_mass_kg"])-float(round_row["qty"])*0.0008*7850)<1e-6)
    row=dict(round_row,item_id='=HYPERLINK("https://evil.example","x")')
    aa,ss,oo=fixture(d,[row],sch); duct_weight.run(aa,ss,oo)
    exported=list(csv.DictReader(open(oo,encoding="utf-8")))[0]
    check("CSV formula injection neutralized",exported["item_id"].startswith("'="))
    print(f"\n{len(passed)} passed; {len(failed)} failed")
    if failed: sys.exit(1)
