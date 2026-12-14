#!/usr/bin/env python3
"""Hostile, adversarial and hallucination-resistance tests for duct mass."""
import csv, json, os, sys, tempfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,"scripts"))
import duct_mass, duct_area

passed=[]
def check(name, condition):
    print(("PASS " if condition else "FAIL ")+name)
    if not condition: raise AssertionError(name)
    passed.append(name)
def write(path, fields, rows):
    with open(path,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def base_area(**updates):
    row={"item_id":"D-01","layer":"D-800x500","qty":"26","unit":"m2","width_mm":"800","height_mm":"500",
         "diameter_mm":"","centerline_length_m":"10","perimeter_m":"2.6",
         "status":"Calculated from tag — engineer review required"}
    row.update(updates); return row
def base_spec(**updates):
    row={"item_id":"D-01","standard":"SMACNA HVAC Duct Construction Standards - Metal & Flexible",
         "edition":"4th Edition (2020)","material":"Galvanized steel","material_grade":"G90",
         "pressure_class_pa":"500","construction_type":"TDF","density_kg_m3":"7850",
         "density_source":"TEST ONLY: project material specification","project_spec_ref":"TEST-DS-01",
         "approval_status":"Approved"}
    row.update(updates); return row
def base_table(**updates):
    row={"standard":"SMACNA HVAC Duct Construction Standards - Metal & Flexible","edition":"4th Edition (2020)",
         "material":"Galvanized steel","material_grade":"G90","pressure_class_pa":"500","shape":"rectangular",
         "construction_type":"TDF","min_dimension_mm":"0","max_dimension_mm":"1000","gauge":"TEST-20",
         "thickness_mm":"0.8","reinforcement_type":"TEST bar","reinforcement_spacing_mm":"1200",
         "source_table":"TEST ONLY — not a SMACNA table transcription","source_page":"TEST-PAGE",
         "approval_status":"Approved"}
    row.update(updates); return row

with tempfile.TemporaryDirectory() as d:
    area=os.path.join(d,"area.csv");spec=os.path.join(d,"spec.csv");table=os.path.join(d,"table.csv")
    af=list(base_area().keys()); sf=sorted(duct_mass.SPEC_FIELDS); tf=sorted(duct_mass.TABLE_FIELDS)
    def run(ar=None, sp=None, tb=None):
        write(area,af,[base_area()] if ar is None else ar)
        write(spec,sf,[base_spec()] if sp is None else sp)
        write(table,tf,[base_table()] if tb is None else tb)
        return duct_mass.calculate(area,spec,table)
    r=run()[0]
    check("rectangular base mass 26 × 0.0008 × 7850 = 163.28 kg",abs(float(r["net_sheet_mass_kg"])-163.28)<1e-9)
    check("gauge, thickness, reinforcement and table/page provenance exposed",r["gauge"]=="TEST-20" and r["thickness_mm"]==0.8 and r["reinforcement_spacing_mm"]=="1200" and "TEST-PAGE" in r["mass_evidence"])
    check("reinforcement mass is explicitly excluded", "excludes reinforcement mass" in r["mass_evidence"])
    check("unverified schedule declaration is never represented as authenticated", "not independently authenticated" in r["mass_evidence"] and "verified" not in r["mass_status"].lower())
    # Missing / unapproved inputs must fail closed.
    check("missing SMACNA lookup leaves mass blank",run(tb=[])[0]["net_sheet_mass_kg"]=="")
    check("unapproved gauge row is blocked",run(tb=[base_table(approval_status="Draft")])[0]["net_sheet_mass_kg"]=="")
    check("unapproved material/pressure specification is blocked",run(sp=[base_spec(approval_status="Draft")])[0]["net_sheet_mass_kg"]=="")
    check("missing item specification is HOLD",run(sp=[])[0]["mass_status"].startswith("Pending"))
    # Exact-match selector attacks.
    for label, sp, tb in [
        ("wrong pressure class",base_spec(pressure_class_pa="750"),base_table()),
        ("wrong material",base_spec(material="Aluminium"),base_table()),
        ("wrong material grade",base_spec(material_grade="304"),base_table()),
        ("wrong construction type",base_spec(construction_type="Slip & Drive"),base_table()),
        ("wrong SMACNA edition",base_spec(edition="Different edition"),base_table()),
        ("wrong duct shape",base_spec(),base_table(shape="round")),
        ("out-of-range dimension does not extrapolate",base_spec(),base_table(max_dimension_mm="700"))]:
        result=run(sp=[sp],tb=[tb])[0]
        check(label+" is HOLD with no mass",result["net_sheet_mass_kg"]=="" and result["mass_status"].startswith("Pending"))
    # Ambiguity must not be resolved by picking a convenient row.
    check("overlapping lookup rows are rejected",run(tb=[base_table(),base_table(gauge="TEST-22",thickness_mm="0.7",source_page="TEST-PAGE-2")])[0]["net_sheet_mass_kg"]=="")
    # Geometry and numerical attacks.
    for label, overrides in [
        ("NaN area rejected",{"qty":"NaN"}),
        ("infinite area rejected",{"qty":"Infinity"}),
        ("negative area rejected",{"qty":"-26"}),
        ("zero area rejected",{"qty":"0"}),
        ("negative width rejected",{"width_mm":"-800"}),
        ("zero height rejected",{"height_mm":"0"}),
        ("infinite width rejected",{"width_mm":"Infinity"}),
        ("partial DXF geometry rejected",{"status":"Partial — unsupported ARC"}),
        ("unmeasured geometry rejected",{"status":"Unmeasured — no size"}),
        ("untrusted status rejected",{"status":"Verified by AI"}),
        ("area/length/perimeter mismatch rejected",{"qty":"25"})]:
        result=run(ar=[base_area(**overrides)])[0]
        check(label,result["net_sheet_mass_kg"]=="")
    # A valid row with non-reconciling or absent source basis is not accepted when geometry fields exist.
    result=run(ar=[base_area(centerline_length_m="0")])[0]
    check("zero centerline length rejected",result["net_sheet_mass_kg"]=="")
    # Invalid lookup data must stop the schedule rather than silently normalize it.
    for label, row in [
        ("negative thickness rejected",base_table(thickness_mm="-0.8")),
        ("zero thickness rejected",base_table(thickness_mm="0")),
        ("unbounded thickness rejected",base_table(thickness_mm="100")),
        ("NaN thickness rejected",base_table(thickness_mm="NaN")),
        ("zero pressure class rejected",base_table(pressure_class_pa="0")),
        ("zero-width dimension interval rejected",base_table(min_dimension_mm="1000",max_dimension_mm="1000")),
        ("missing source page rejected",base_table(source_page="")),
        ("non-SMACNA table identity rejected",base_table(standard="Generic HVAC Standard"))]:
        # Validate through the same CSV loader used in production.
        write(table,tf,[row])
        try: duct_mass.load_table(table); ok=False
        except ValueError: ok=True
        check(label,ok)
    # Density and material spec validation.
    for label, row in [
        ("unrealistic density rejected",base_spec(density_kg_m3="1000000")),
        ("NaN density rejected",base_spec(density_kg_m3="NaN")),
        ("zero density rejected",base_spec(density_kg_m3="0")),
        ("zero pressure in material spec rejected",base_spec(pressure_class_pa="0")),
        ("non-SMACNA spec identity rejected",base_spec(standard="Generic standard"))]:
        write(spec,sf,[row])
        try: duct_mass.load_specs(spec); ok=False
        except ValueError: ok=True
        check(label,ok)
    # A duplicate specification key or duplicate area item ID is never silently selected.
    write(spec,sf,[base_spec(),base_spec()])
    try: duct_mass.load_specs(spec); duplicate_spec=False
    except ValueError: duplicate_spec=True
    check("duplicate material spec IDs rejected",duplicate_spec)
    result=run(ar=[base_area(),base_area(layer="D-600x400")])[0]
    check("duplicate area item IDs blocked",result["net_sheet_mass_kg"]=="" and "duplicate" in result["mass_status"].lower())
    # Round duct requires its own approved round rule.
    round_area=base_area(item_id="R-01",layer="D-500",qty="15.707963",width_mm="",height_mm="",diameter_mm="500",
                         centerline_length_m="10",perimeter_m="1.5707963")
    round_spec=base_spec(item_id="R-01")
    round_table=base_table(shape="round")
    write(area,af,[round_area]);write(spec,sf,[round_spec]);write(table,tf,[round_table])
    result=duct_mass.calculate(area,spec,table)[0]
    check("round duct selects round lookup and calculates mass",result["net_sheet_mass_kg"]!="" and abs(float(result["net_sheet_mass_kg"])-98.645)<0.02)
    # Negative pressure classes can be valid design cases; they must match exactly, not be discarded.
    neg_spec=base_spec(pressure_class_pa="-250")
    neg_table=base_table(pressure_class_pa="-250")
    result=run(sp=[neg_spec],tb=[neg_table])[0]
    check("negative pressure class exact match supported",result["net_sheet_mass_kg"]!="")
    # Output text must be safe for spreadsheet consumers.
    check("CSV formula payload is neutralized",duct_mass.safe_csv_value("=HYPERLINK(1,2)").startswith("'="))
    check("whitespace-prefixed CSV formula payload is neutralized",duct_mass.safe_csv_value("  =1+1").startswith("'  ="))
    check("ordinary CSV text is preserved",duct_mass.safe_csv_value("SMACNA duct") == "SMACNA duct")
    check("numeric CSV values are preserved",duct_mass.safe_csv_value(163.28) == 163.28)
    # 120-floor tower stress: ten duct size classes, 1,200 straight runs each.
    sizes=[(500+i*50,300+i*20) for i in range(10)]
    area_rows=[];spec_rows=[];table_rows=[];expected=0.0
    for i,(w,h) in enumerate(sizes):
        item=f"TOWER-{i+1}";a=2*(w+h)/1000*1200;th=0.6+i*0.05
        area_rows.append(base_area(item_id=item,layer=f"D-{w}x{h}",qty=str(a),width_mm=str(w),height_mm=str(h),
                                   centerline_length_m="1200",perimeter_m=str(2*(w+h)/1000)))
        spec_rows.append(base_spec(item_id=item))
        table_rows.append(base_table(min_dimension_mm=str(max(w,h)-1),max_dimension_mm=str(max(w,h)+1),
                                     gauge=f"TEST-{i+1}",thickness_mm=str(th),source_page=f"TEST-PAGE-{i+1}"))
        expected+=a*(th/1000)*7850
    write(area,af,area_rows);write(spec,sf,spec_rows);write(table,tf,table_rows)
    tower=duct_mass.calculate(area,spec,table)
    check("120-floor / 1,200-run stress calculates all ten size classes",len(tower)==10 and all(x["net_sheet_mass_kg"]!="" for x in tower))
    check("120-floor aggregate mass matches independent hand sum",abs(sum(float(x["net_sheet_mass_kg"]) for x in tower)-expected)<0.02)
    # End-to-end: real synthetic DXF centerline -> developed area -> approved SMACNA mass.
    def pairs(*items):
        return "".join(f"{code}\n{value}\n" for code,value in items)
    dx=os.path.join(d,"integration.dxf")
    entities=pairs((0,"LINE"),(8,"D-800x500"),(10,0),(20,0),(30,0),(11,10000),(21,0),(31,0))
    with open(dx,"w",encoding="utf-8") as f:
        f.write(pairs((0,"SECTION"),(2,"HEADER"),(9,"$INSUNITS"),(70,4),(0,"ENDSEC"),
                      (0,"SECTION"),(2,"ENTITIES"))+entities+pairs((0,"ENDSEC"),(0,"EOF")))
    mapping=os.path.join(d,"duct-map.csv")
    write(mapping,["layer","item_id","measure","unit","measurement_semantics"],
          [{"layer":"D-800x500","item_id":"E2E-01","measure":"area","unit":"m2",
            "measurement_semantics":"developed_surface_area_calculated"}])
    measured=duct_area.calculate(dx,mapping)[0]
    area_fields=list(measured.keys())
    write(area,area_fields,[{**measured,"item_id":"E2E-01"}])
    write(spec,sf,[base_spec(item_id="E2E-01")])
    write(table,tf,[base_table()])
    integrated=duct_mass.calculate(area,spec,table)[0]
    check("end-to-end DXF 10 m × 800x500 -> 26 m² -> 163.28 kg",
          abs(float(integrated["net_sheet_mass_kg"])-163.28)<1e-9)
    check("end-to-end preserves length/perimeter and shape provenance",
          measured["centerline_length_m"]==10.0 and measured["perimeter_m"]==2.6 and measured["duct_shape"]=="rectangular")
print(f"RESULT: {len(passed)}/{len(passed)} duct-mass adversarial checks passed")
