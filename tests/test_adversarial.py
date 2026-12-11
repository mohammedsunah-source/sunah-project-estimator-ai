#!/usr/bin/env python3
"""Adversarial regression tests for v1.8.0; run with python -I."""
import csv, json, math, os, subprocess, sys, tempfile
from openpyxl import load_workbook
S=os.path.join(os.path.dirname(__file__),"..","scripts")
def run(script,*args):
    return subprocess.run([sys.executable,"-I",os.path.join(S,script),*map(str,args)],capture_output=True,text=True)
def write(path,text): open(path,"w",encoding="utf-8").write(text)
def read(path):
    with open(path,encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
passed=[]; failed=[]
def check(name,cond,detail=""):
    (passed if cond else failed).append(name)
    print(("PASS " if cond else "FAIL ")+name+(" — "+detail if detail and not cond else ""))
def pairs(*items): return "".join(f"{c}\n{v}\n" for c,v in items)
with tempfile.TemporaryDirectory() as d:
    d=os.path.abspath(d)
    def path(n): return os.path.join(d,n)
    hdr=pairs((0,"SECTION"),(2,"HEADER"),(9,"$INSUNITS"),(70,4),(0,"ENDSEC"))
    # Semicircle bulge: 1000 mm chord, bulge 1 => half-circle arc length pi*500 mm.
    arc=hdr+pairs((0,"SECTION"),(2,"ENTITIES"))+pairs(
        (0,"LWPOLYLINE"),(8,"ARCPIPE"),(90,2),(70,0),(10,0),(20,0),(42,1),(10,1000),(20,0)
    )+pairs((0,"ENDSEC"),(0,"EOF"))
    write(path("arc.dxf"),arc)
    write(path("map.csv"),"layer,item_id,measure,unit,confidence,note\nARCPIPE,A-1,length,m,high,\n")
    r=run("dxf_takeoff.py","takeoff",path("arc.dxf"),path("map.csv"),"-o",path("arc.csv"))
    q=float(read(path("arc.csv"))[0]["qty"]) if os.path.exists(path("arc.csv")) else -1
    check("bulge arc length is true arc, not chord",r.returncode==0 and abs(q-math.pi*.5)<.001,f"qty={q}")

    # INSERT transforms differ by Z; must not collapse as duplicates.
    ins=hdr+pairs((0,"SECTION"),(2,"ENTITIES"))
    for z in (0,5000):
        ins+=pairs((0,"INSERT"),(8,"EQ"),(2,"FCU"),(10,0),(20,0),(30,z))
    ins+=pairs((0,"ENDSEC"),(0,"EOF")); write(path("ins.dxf"),ins)
    write(path("map2.csv"),"layer,item_id,measure,unit,confidence,note\nEQ,FCU-1,count,nos,high,\n")
    r=run("dxf_takeoff.py","takeoff",path("ins.dxf"),path("map2.csv"),"-o",path("ins.csv"))
    check("INSERT instances at different Z counted separately",r.returncode==0 and read(path("ins.csv"))[0]["qty"]=="2.0")

    # Malformed odd group-code/value line count must fail closed.
    write(path("bad.dxf"),hdr+"0\nSECTION\n2\nENTITIES\n0\nLINE\n8\nA\n10\n0\n20\n")
    r=run("dxf_takeoff.py","inspect",path("bad.dxf"))
    check("malformed odd-line DXF rejected",r.returncode!=0 and "odd number" in (r.stdout+r.stderr).lower())

    # Invalid scale override must be rejected.
    r=run("dxf_takeoff.py","inspect",path("arc.dxf"),"--units-per-m","0")
    check("zero unit override rejected",r.returncode!=0)
    r=run("dxf_takeoff.py","inspect",path("arc.dxf"),"--units-per-m","nan")
    check("NaN unit override rejected",r.returncode!=0)

    # Reconcile finite/negative/zero semantics.
    write(path("boq.csv"),"item_id,description,unit,qty\nNAN,nan,m,NaN\nNEG,negative,m,-4\nZERO,zero,m,0\nOK,ok,m,10\n")
    write(path("tk.csv"),"item_id,unit,qty,evidence\nNAN,m,10,\nNEG,m,10,\nZERO,m,2,\nOK,m,Infinity,\n")
    r=run("reconcile.py",path("boq.csv"),path("tk.csv"),"-o",path("rec.csv"))
    rec={x["item_id"]:x for x in read(path("rec.csv"))}
    check("NaN BOQ quantity not compared",r.returncode==0 and rec["NAN"]["status"]=="BOQ qty missing")
    check("negative BOQ quantity rejected",rec["NEG"]["status"]=="Negative BOQ quantity")
    check("zero BOQ quantity has explicit status",rec["ZERO"]["status"]=="Zero BOQ quantity")
    check("infinite drawing quantity not compared",rec["OK"]["status"]=="Drawing qty invalid/missing")
    r=run("reconcile.py",path("boq.csv"),path("tk.csv"),"-o",path("rec2.csv"),"--tolerance","-1")
    check("negative tolerance rejected",r.returncode!=0)

    # Empty but correctly headed BOQ/takeoff files must produce a valid empty report.
    write(path("empty-boq.csv"),"item_id,description,unit,qty\\n")
    write(path("empty-tk.csv"),"item_id,unit,qty,evidence\\n")
    r=run("reconcile.py",path("empty-boq.csv"),path("empty-tk.csv"),"-o",path("empty-rec.csv"))
    check("empty BOQ and takeoff handled without crash",r.returncode==0 and os.path.exists(path("empty-rec.csv")))

    # Workbook must not turn supplier-controlled formula text into executable formulas.
    fields="supplier,boq_ref,description,manufacturer_model,compliance,unit,qty,unit_rate,currency,tax_pct,freight,lead_time,validity,source,verification\n"
    with open(path("quotes.csv"),"w",encoding="utf-8",newline="") as qf:
        cw=csv.writer(qf); cw.writerow(fields.strip().split(","))
        cw.writerow(['=HYPERLINK("https://bad","x")',"X-1",'+HYPERLINK("https://bad","x")',"model","Pending","nos",1,10,"SAR",15,0,"soon","30d","src","check"])
    r=run("build_workbook.py",path("quotes.csv"),"-o",path("safe.xlsx"))
    wb=load_workbook(path("safe.xlsx"),data_only=False)
    cell=wb["Quotation Lines"]["A2"].value
    desc=wb["Quotation Lines"]["C2"].value
    check("supplier text remains text",r.returncode==0 and cell.startswith("'"),str(cell))
    check("description formula payload stored as text",isinstance(desc,str) and desc.startswith("'+"),str(desc))


    # Formula payloads from optional supplier/reconciliation files remain inert text too.
    write(path("supplier-extra.csv"),"supplier,contact,website\nS1,=1+1,https://supplier.example\n")
    write(path("reconciliation-extra.csv"),"item_id,description,unit,qty\nR1,+1+1,m,1\n")
    r=run("build_workbook.py",path("quotes.csv"),"-o",path("safe-extra.xlsx"),
          "--suppliers",path("supplier-extra.csv"),"--reconciliation",path("reconciliation-extra.csv"))
    wb2=load_workbook(path("safe-extra.xlsx"),data_only=False)
    check("supplier-register formula payload neutralized",r.returncode==0 and str(wb2["Supplier Register"]["B2"].value).startswith("'="))
    check("reconciliation formula payload neutralized",r.returncode==0 and str(wb2["Reconciliation"]["B2"].value).startswith("'+"))

    # Real public-domain HVAC DXF excerpt: paper-space plotting geometry must not be measured.
    public_dxf=os.path.join(os.path.dirname(__file__),"public_open_office_hvac_cc0_subset.dxf")
    public_map=os.path.join(os.path.dirname(__file__),"public_open_office_hvac_cc0_subset.mapping.csv")
    r=run("dxf_takeoff.py","inspect",public_dxf,"--json")
    try: public_info=json.loads(r.stdout)
    except Exception: public_info={}
    check("public CC0 HVAC drawing paper-space entities detected",r.returncode==0 and sum(public_info.get("paper_space_entities_ignored",{}).values())==4)
    r=run("dxf_takeoff.py","takeoff",public_dxf,public_map,"-o",path("public-takeoff.csv"))
    public_rows=read(path("public-takeoff.csv")) if os.path.exists(path("public-takeoff.csv")) else []
    check("public CC0 HVAC paper-space geometry is not quantified",r.returncode==0 and len(public_rows)==3 and all(x["status"]=="Paper-space only — not measured" and x["qty"]=="" for x in public_rows))

    # Mixed model/paper entities on one layer: only model-space geometry contributes.
    mixed=hdr+pairs((0,"SECTION"),(2,"ENTITIES"))
    mixed+=pairs((0,"LINE"),(8,"PIPE"),(10,0),(20,0),(11,1000),(21,0))
    mixed+=pairs((0,"LINE"),(8,"PIPE"),(67,1),(10,0),(20,0),(11,900000),(21,0))
    mixed+=pairs((0,"ENDSEC"),(0,"EOF")); write(path("mixed-space.dxf"),mixed)
    write(path("mixed-map.csv"),"layer,item_id,measure,unit,confidence,note\nPIPE,P-1,length,m,high,\n")
    r=run("dxf_takeoff.py","takeoff",path("mixed-space.dxf"),path("mixed-map.csv"),"-o",path("mixed-space.csv"))
    mr=read(path("mixed-space.csv"))[0]
    check("paper-space entities excluded when model-space also exists",r.returncode==0 and mr["qty"]=="1.0" and "paper-space entities excluded" in mr["notes"])


    # MINSERT arrays count every repeated block instance, not just the parent INSERT.
    array=hdr+pairs((0,"SECTION"),(2,"ENTITIES"))+pairs(
        (0,"INSERT"),(8,"EQ"),(2,"DIFFUSER"),(10,0),(20,0),(70,3),(71,2),(44,1000),(45,500)
    )+pairs((0,"ENDSEC"),(0,"EOF"))
    write(path("array.dxf"),array)
    write(path("array-map.csv"),"layer,item_id,measure,unit,confidence,note\nEQ,DIFF-1,count,nos,high,\n")
    r=run("dxf_takeoff.py","takeoff",path("array.dxf"),path("array-map.csv"),"-o",path("array.csv"))
    check("MINSERT row/column array counts all instances",r.returncode==0 and read(path("array.csv"))[0]["qty"]=="6.0")


    # Tilted LWPOLYLINE coordinate systems are not flattened into XY quantities.
    tilted=hdr+pairs((0,"SECTION"),(2,"ENTITIES"))+pairs(
        (0,"LWPOLYLINE"),(8,"TILTED"),(90,2),(70,0),(10,0),(20,0),(10,1000),(20,0),(210,0),(220,1),(230,0)
    )+pairs((0,"ENDSEC"),(0,"EOF"))
    write(path("tilted.dxf"),tilted)
    write(path("tilted-map.csv"),"layer,item_id,measure,unit,confidence,note\nTILTED,T-1,length,m,high,\n")
    r=run("dxf_takeoff.py","takeoff",path("tilted.dxf"),path("tilted-map.csv"),"-o",path("tilted.csv"))
    tr=read(path("tilted.csv"))[0]
    check("tilted LWPOLYLINE flagged unsupported",r.returncode==0 and tr["status"]=="Partial — review" and "unsupported LWPOLYLINE" in tr["notes"])

    # Invalid MINSERT array dimensions fail closed.
    badarray=hdr+pairs((0,"SECTION"),(2,"ENTITIES"))+pairs(
        (0,"INSERT"),(8,"EQ"),(2,"DIFFUSER"),(10,0),(20,0),(70,0),(71,2)
    )+pairs((0,"ENDSEC"),(0,"EOF"))
    write(path("badarray.dxf"),badarray)
    r=run("dxf_takeoff.py","inspect",path("badarray.dxf"))
    check("zero MINSERT array dimension rejected",r.returncode!=0 and "must be positive" in (r.stdout+r.stderr).lower())

    # 3D legacy POLYLINE must be flagged, never flattened to a false 2D length.
    pl3d=hdr+pairs((0,"SECTION"),(2,"ENTITIES"))+pairs(
        (0,"POLYLINE"),(8,"PIPE3D"),(70,8),
        (0,"VERTEX"),(10,0),(20,0),(30,0),
        (0,"VERTEX"),(10,1000),(20,0),(30,1000),
        (0,"SEQEND")
    )+pairs((0,"ENDSEC"),(0,"EOF"))
    write(path("3d-polyline.dxf"),pl3d)
    write(path("3d-map.csv"),"layer,item_id,measure,unit,confidence,note\nPIPE3D,P3D,length,m,high,\n")
    r=run("dxf_takeoff.py","takeoff",path("3d-polyline.dxf"),path("3d-map.csv"),"-o",path("3d-polyline.csv"))
    pr=read(path("3d-polyline.csv"))[0]
    check("3D legacy POLYLINE is flagged unsupported",r.returncode==0 and pr["status"]=="Partial — review" and "unsupported POLYLINE" in pr["notes"])

    # Reconciliation hardening: strict decimal parsing, canonical unit aliases, CSV formula safety.
    write(path("strict-boq.csv"), 'item_id,description,unit,qty\\nDEC,Pipe,m,"1,5"\\nUS,Pipe,m,"1,234.5"\\nALIAS,Pipe,lm,10\\n')
    write(path("strict-tk.csv"), 'item_id,unit,qty,evidence\\nDEC,m,15,source\\nUS,m,1234.5,source\\nALIAS,m,10,"=HYPERLINK(https://evil.example,proof)"\\n')
    r=run("reconcile.py",path("strict-boq.csv"),path("strict-tk.csv"),"-o",path("strict-rec.csv"))
    strict={x["item_id"]:x for x in read(path("strict-rec.csv"))}
    check("reconcile rejects ambiguous decimal comma",r.returncode==0 and strict["DEC"]["status"]=="BOQ qty missing")
    check("reconcile accepts unambiguous thousands format",r.returncode==0 and strict["US"]["status"]=="Matched - tolerance screen")
    check("reconcile canonicalizes m/lm aliases",r.returncode==0 and strict["ALIAS"]["status"]=="Matched - tolerance screen")
    raw_rec=open(path("strict-rec.csv"),encoding="utf-8").read()
    check("reconciliation CSV formula payload neutralized", strict["ALIAS"]["evidence"].startswith("'=") and "'=HYPERLINK" in raw_rec)

print(f"SUMMARY {len(passed)} passed; {len(failed)} failed")
sys.exit(1 if failed else 0)
