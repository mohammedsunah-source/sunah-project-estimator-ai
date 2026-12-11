#!/usr/bin/env python3
"""Robustness test: DXF laid out like a real AutoCAD export (handles, subclass markers,
TABLES/BLOCKS sections, INSERT+ATTRIB+SEQEND, 3D coordinates, LWPOLYLINE extras).
Fictional geometry; hand-computed expectations. Run: python3 -I tests/test_autocad_style.py"""
import os, subprocess, sys, tempfile, json
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "dxf_takeoff.py")
def P(*a): return "".join(f"{c:>3}\n{v}\n" for c, v in a)
h = 100
def H():
    global h; h += 1; return format(h, "X")
d = P((0,"SECTION"),(2,"HEADER"),(9,"$ACADVER"),(1,"AC1027"),(9,"$INSUNITS"),(70,4),(9,"$EXTMIN"),(10,0.0),(20,0.0),(30,0.0),(0,"ENDSEC"))
d += P((0,"SECTION"),(2,"TABLES"),(0,"TABLE"),(2,"LAYER"),(5,H()),(100,"AcDbSymbolTable"),(70,2),
       (0,"LAYER"),(5,H()),(100,"AcDbSymbolTableRecord"),(100,"AcDbLayerTableRecord"),(2,"M-PIPE"),(70,0),(62,5),(6,"Continuous"),(0,"ENDTAB"),(0,"ENDSEC"))
# BLOCKS section: geometry here must NOT be counted (only referenced via INSERT)
d += P((0,"SECTION"),(2,"BLOCKS"),(0,"BLOCK"),(5,H()),(8,"0"),(2,"FCU"),(70,0),(10,0),(20,0),(30,0),
       (0,"LINE"),(5,H()),(8,"M-PIPE"),(10,0),(20,0),(30,0),(11,99999),(21,0),(31,0),(0,"ENDBLK"),(5,H()),(8,"0"),(0,"ENDSEC"))
d += P((0,"SECTION"),(2,"ENTITIES"))
# 3D line with elevation: 5 m horizontal (z differs by 0 here)
d += P((0,"LINE"),(5,H()),(330,"1F"),(100,"AcDbEntity"),(8,"M-PIPE"),(100,"AcDbLine"),(10,0.0),(20,0.0),(30,2800.0),(11,5000.0),(21,0.0),(31,2800.0))
# LWPOLYLINE with elevation/width/extrusion extras: 2 m + 1 m = 3 m
d += P((0,"LWPOLYLINE"),(5,H()),(100,"AcDbEntity"),(8,"M-PIPE"),(100,"AcDbPolyline"),(90,3),(70,0),(43,0.0),(38,2800.0),
       (10,0.0),(20,1000.0),(10,2000.0),(20,1000.0),(10,2000.0),(20,2000.0),(210,0.0),(220,0.0),(230,1.0))
# INSERT with two ATTRIBs and SEQEND (tag data must not be reported as unsupported noise)
for k in range(2):
    d += P((0,"INSERT"),(5,H()),(8,"M-EQUIP"),(100,"AcDbBlockReference"),(66,1),(2,"FCU"),(10,1000.0*k),(20,500.0),(30,0.0))
    d += P((0,"ATTRIB"),(5,H()),(8,"M-EQUIP"),(10,0.0),(20,0.0),(40,2.5),(1,f"FCU-{k+1}"),(2,"TAG"))
    d += P((0,"ATTRIB"),(5,H()),(8,"M-EQUIP"),(10,0.0),(20,0.0),(40,2.5),(1,"2.5kW"),(2,"KW"))
    d += P((0,"SEQEND"),(5,H()),(8,"M-EQUIP"))
d += P((0,"TEXT"),(5,H()),(8,"M-TEXT"),(10,0),(20,0),(40,2.5),(1,"NOTE"))
d += P((0,"ENDSEC"),(0,"EOF"))
with tempfile.TemporaryDirectory() as t:
    f = os.path.join(t, "ac.dxf"); open(f, "w").write(d)
    m = os.path.join(t, "m.csv"); open(m, "w").write("layer,item_id,measure,unit,confidence,note\nM-PIPE,P-1,length,m,High,\nM-EQUIP,E-1,count,nr,High,\n")
    r = subprocess.run([sys.executable, "-I", S, "inspect", f, "--json"], capture_output=True, text=True)
    if r.returncode: print(r.stderr); sys.exit(1)
    j = json.loads(r.stdout)
    r2 = subprocess.run([sys.executable, "-I", S, "takeoff", f, m, "-o", os.path.join(t, "o.csv")], capture_output=True, text=True)
    import csv; rows = {x["item_id"]: x for x in csv.DictReader(open(os.path.join(t, "o.csv")))}
    fails = []
    def chk(n, c, x=""):
        print(("PASS " if c else "FAIL ") + n + ("" if c else f" [{x}]")); (not c) and fails.append(n)
    chk("BLOCKS-section geometry ignored (pipe = 8 m, not 107.999)", rows["P-1"]["qty"] == "8.0", rows["P-1"]["qty"])
    chk("INSERT count = 2", rows["E-1"]["qty"] == "2.0", rows["E-1"]["qty"])
    chk("ATTRIB/SEQEND not reported as unsupported", not any("ATTRIB" in k for k in j["unsupported_entities"]), j["unsupported_entities"])
    chk("TEXT layer ignored unless mapped", "M-TEXT" not in open(os.path.join(t, "o.csv")).read())
    chk("equipment row not marked partial", rows["E-1"]["status"].startswith("Unverified mapping"), rows["E-1"]["status"])
    print("ALL PASSED" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
