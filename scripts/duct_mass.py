#!/usr/bin/env python3
"""Evidence-gated theoretical duct sheet mass from developed area and SMACNA lookup.

This tool deliberately contains no embedded SMACNA gauge tables. Populate the
lookup CSV from the project's licensed/approved standard and record exact
edition/table/page provenance. Reinforcement, flanges, ties, accessories,
insulation and wastage are excluded from net sheet mass.
"""
import argparse
import csv
import math
import sys

SPEC_FIELDS = {"item_id","standard","edition","material","pressure_class_pa","construction_type",
               "density_kg_m3","density_source","project_spec_ref","approval_status"}
TABLE_FIELDS = {"standard","edition","material","pressure_class_pa","shape","construction_type",
                "min_dimension_mm","max_dimension_mm","gauge","thickness_mm","reinforcement_type",
                "reinforcement_spacing_mm","source_table","source_page","approval_status"}

def number(value, field):
    try:
        n=float(value)
    except (TypeError,ValueError):
        raise ValueError(f"{field} must be numeric.")
    if not math.isfinite(n):
        raise ValueError(f"{field} must be finite.")
    return n

def read_csv(path, required):
    with open(path,encoding="utf-8-sig",newline="") as fh:
        r=csv.DictReader(fh)
        if not r.fieldnames or not required.issubset(set(r.fieldnames)):
            raise ValueError(f"{path}: missing columns: {', '.join(sorted(required-set(r.fieldnames or [])))}")
        return list(r)

def load_specs(path):
    rows=read_csv(path,SPEC_FIELDS)
    result={}
    for i,r in enumerate(rows,2):
        key=(r.get("item_id") or "").strip()
        if not key or key in result:
            raise ValueError(f"{path}:{i}: item_id is blank or duplicated.")
        pressure=number(r["pressure_class_pa"],"pressure_class_pa")
        density=number(r["density_kg_m3"],"density_kg_m3")
        if pressure == 0 or density <= 0:
            raise ValueError(f"{path}:{i}: pressure class must be non-zero and density positive.")
        for f in ("standard","edition","material","construction_type","density_source","project_spec_ref","approval_status"):
            if not (r.get(f) or "").strip():
                raise ValueError(f"{path}:{i}: {f} is required.")
        result[key]={**r,"pressure_class_pa_num":pressure,"density_kg_m3_num":density}
    return result

def load_table(path):
    rows=read_csv(path,TABLE_FIELDS)
    for i,r in enumerate(rows,2):
        for f in ("standard","edition","material","shape","construction_type","gauge","source_table","source_page","approval_status"):
            if not (r.get(f) or "").strip():
                raise ValueError(f"{path}:{i}: {f} is required.")
        lo=number(r["min_dimension_mm"],"min_dimension_mm")
        hi=number(r["max_dimension_mm"],"max_dimension_mm")
        thick=number(r["thickness_mm"],"thickness_mm")
        pressure=number(r["pressure_class_pa"],"pressure_class_pa")
        if lo < 0 or hi < lo or thick <= 0 or pressure == 0:
            raise ValueError(f"{path}:{i}: invalid dimension range, thickness or pressure class.")
        if (r.get("reinforcement_spacing_mm") or "").strip():
            if number(r["reinforcement_spacing_mm"],"reinforcement_spacing_mm") <= 0:
                raise ValueError(f"{path}:{i}: reinforcement spacing must be positive.")
    return rows

def duct_shape_and_dimension(row):
    status=(row.get("status") or "").strip()
    if not status.startswith("Calculated from tag"):
        return None,None
    if (row.get("qty") or "").strip()=="":
        return None,None
    area=number(row["qty"],"developed area")
    if area <= 0:
        return None,None
    dia=(row.get("diameter_mm") or "").strip()
    if dia:
        return "round",number(dia,"diameter_mm")
    w=(row.get("width_mm") or "").strip()
    h=(row.get("height_mm") or "").strip()
    if w and h:
        return "rectangular",max(number(w,"width_mm"),number(h,"height_mm"))
    return None,None

def lookup(spec, shape, dimension, table):
    matches=[]
    for r in table:
        if (r["standard"].strip(),r["edition"].strip(),r["material"].strip(),
            number(r["pressure_class_pa"],"pressure_class_pa"),r["shape"].strip().lower(),
            r["construction_type"].strip()) != (
            spec["standard"].strip(),spec["edition"].strip(),spec["material"].strip(),
            spec["pressure_class_pa_num"],shape,spec["construction_type"].strip()):
            continue
        if number(r["min_dimension_mm"],"min_dimension_mm") <= dimension <= number(r["max_dimension_mm"],"max_dimension_mm"):
            matches.append(r)
    if len(matches)==0:
        return None,"Pending — no matching approved gauge/thickness row in supplied SMACNA lookup"
    if len(matches)>1:
        return None,"Pending — ambiguous overlapping gauge lookup rows"
    row=matches[0]
    if row["approval_status"].strip().lower()!="approved":
        return None,"Pending — matching gauge lookup row is not approved"
    return row,""

def calculate(area_csv,spec_csv,table_csv):
    areas=read_csv(area_csv,{"item_id","qty","status","width_mm","height_mm","diameter_mm","unit"})
    specs=load_specs(spec_csv)
    table=load_table(table_csv)
    output=[]
    for i,a in enumerate(areas,2):
        item=(a.get("item_id") or "").strip()
        common={"gauge":"","thickness_mm":"","density_kg_m3":"","net_sheet_mass_kg":"",
                "reinforcement_type":"","reinforcement_spacing_mm":"","mass_basis":"",
                "mass_status":"","mass_evidence":""}
        if (a.get("unit") or "").strip().lower() not in {"m2","sqm","sq m","square metre","square meter"}:
            output.append({**a,**common,"mass_status":"Pending — developed area unit is not m²"})
            continue
        shape,dim=duct_shape_and_dimension(a)
        if not shape:
            output.append({**a,**common,"mass_status":"Pending — area is partial, unmeasured or duct dimensions are missing"})
            continue
        spec=specs.get(item)
        if not spec:
            output.append({**a,**common,"mass_status":"Pending — approved material/pressure specification missing"})
            continue
        if spec["approval_status"].strip().lower()!="approved":
            output.append({**a,**common,"mass_status":"Pending — material/pressure specification is not approved"})
            continue
        gauge,reason=lookup(spec,shape,dim,table)
        if not gauge:
            output.append({**a,**common,"mass_status":reason})
            continue
        area=number(a["qty"],"developed area")
        thickness=number(gauge["thickness_mm"],"thickness_mm")
        density=spec["density_kg_m3_num"]
        mass=area*(thickness/1000.0)*density
        evidence=(f'{spec["standard"]} {spec["edition"]}; pressure={spec["pressure_class_pa"]} Pa; '
                  f'material={spec["material"]}; construction={spec["construction_type"]}; '
                  f'lookup={gauge["source_table"]}, page={gauge["source_page"]}; '
                  f'project spec={spec["project_spec_ref"]}; density source={spec["density_source"]}')
        output.append({**a,**common,"gauge":gauge["gauge"],"thickness_mm":thickness,
                       "density_kg_m3":density,"net_sheet_mass_kg":round(mass,3),
                       "reinforcement_type":gauge["reinforcement_type"],
                       "reinforcement_spacing_mm":gauge["reinforcement_spacing_mm"],
                       "mass_basis":"developed_area_m2 × thickness_mm/1000 × density_kg_m3",
                       "mass_status":"Calculated theoretical net sheet mass — engineer review required",
                       "mass_evidence":evidence+"; excludes reinforcement, flanges, ties, accessories, insulation and wastage"})
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("duct_area_csv");p.add_argument("material_specs_csv");p.add_argument("smacna_lookup_csv")
    p.add_argument("-o",required=True)
    a=p.parse_args()
    try: rows=calculate(a.duct_area_csv,a.material_specs_csv,a.smacna_lookup_csv)
    except (ValueError,OSError) as e:
        print(str(e),file=sys.stderr);return 2
    base=["item_id","layer","qty","unit","width_mm","height_mm","diameter_mm","status",
          "gauge","thickness_mm","density_kg_m3","net_sheet_mass_kg","reinforcement_type",
          "reinforcement_spacing_mm","mass_basis","mass_status","mass_evidence"]
    extra=[]
    for r in rows:
        for k in r:
            if k not in base and k not in extra: extra.append(k)
    with open(a.o,"w",encoding="utf-8",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=base+extra,extrasaction="ignore");w.writeheader();w.writerows(rows)
    print(f"Wrote {len(rows)} duct mass rows to {a.o}")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
