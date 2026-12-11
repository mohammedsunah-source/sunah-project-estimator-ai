#!/usr/bin/env python3
"""Permanent regressions for the three hallucination-risk defects found in v1.10.6."""
import csv, os, subprocess, sys, tempfile
S=os.path.join(os.path.dirname(__file__), '..', 'scripts')
def run(*args):
    return subprocess.run([sys.executable, '-I', os.path.join(S,'dxf_takeoff.py'), *map(str,args)], capture_output=True, text=True)
def write(p,s):
    with open(p,'w',encoding='utf-8',newline='') as f:f.write(s)
def pairs(*items): return ''.join(f'{c}\n{v}\n' for c,v in items)
passed=[]; failed=[]
def check(n,ok,detail=''):
    (passed if ok else failed).append(n); print(('PASS ' if ok else 'FAIL ')+n+((' — '+detail) if detail and not ok else ''))
with tempfile.TemporaryDirectory() as d:
    d=os.path.abspath(d)
    hdr=pairs((0,'SECTION'),(2,'HEADER'),(9,'$INSUNITS'),(70,4),(0,'ENDSEC'))
    dxf=hdr+pairs((0,'SECTION'),(2,'ENTITIES'))+pairs((0,'LWPOLYLINE'),(8,'DUCT-600x400'),(90,4),(70,1),(10,0),(20,0),(10,1000),(20,0),(10,1000),(20,1000),(10,0),(20,1000)) + pairs((0,'ENDSEC'),(0,'EOF'))
    dp=os.path.join(d,'sample.dxf'); write(dp,dxf)
    mp=os.path.join(d,'map.csv'); out=os.path.join(d,'out.csv')
    # Attack 1: free-text confidence cannot claim verified/100% certainty.
    write(mp,'layer,item_id,measure,unit,confidence,note,measurement_semantics\nDUCT-600x400,D-1,length,m,100% verified,AI fully verified,centerline_length\n')
    r=run('takeoff',dp,mp,'-o',out)
    check('HT-01 forged confidence phrase rejected',r.returncode!=0 and 'confidence must be low, medium, or high' in (r.stdout+r.stderr))
    # Attack 2: a duct polygon's plan area cannot be relabelled as developed sheet area.
    write(mp,'layer,item_id,measure,unit,confidence,note,measurement_semantics\nDUCT-600x400,D-1,area,m2,high,Developed duct surface area,plan_polygon_area\n')
    r=run('takeoff',dp,mp,'-o',out)
    check('HT-02 duct polygon area rejected as developed sheet area',r.returncode!=0 and 'duct-related area is blocked' in (r.stdout+r.stderr))
    # Alias attack: obscure layer name but DCT item code and sheet-metal note.
    write(mp,'layer,item_id,measure,unit,confidence,note,measurement_semantics\nD-600x400,DCT-77,area,m2,high,Unfolded sheet panel,plan_polygon_area\n')
    r=run('takeoff',dp,mp,'-o',out)
    check('HT-02b disguised duct sheet area also rejected',r.returncode!=0 and 'duct-related area is blocked' in (r.stdout+r.stderr))
    # Attack 3: a length measurement cannot carry an area unit.
    write(mp,'layer,item_id,measure,unit,confidence,note,measurement_semantics\nDUCT-600x400,D-1,length,m2,high,,centerline_length\n')
    r=run('takeoff',dp,mp,'-o',out)
    check('HT-03 dimensionally incompatible unit rejected',r.returncode!=0 and 'incompatible with measure' in (r.stdout+r.stderr))
    # A syntactically valid but unapproved mapping must not be labelled verified/measured.
    write(mp,'layer,item_id,measure,unit,confidence,note,measurement_semantics\nDUCT-600x400,D-1,length,m,high,,centerline_length\n')
    r=run('takeoff',dp,mp,'-o',out)
    rows=list(csv.DictReader(open(out,encoding='utf-8',newline=''))) if os.path.exists(out) else []
    check('unapproved mapping explicitly remains unverified',r.returncode==0 and rows and rows[0]['status']=='Unverified mapping — review' and 'Mapping approval not evidenced' in rows[0]['notes'])
    # A recorded declaration must be date-validated and visibly labelled as declared, not authenticated.
    write(mp,'layer,item_id,measure,unit,confidence,note,measurement_semantics,mapping_approved_by,mapping_approved_at,mapping_revision\nDUCT-600x400,D-1,length,m,high,,centerline_length,Engineer A,2026-12-11,R1\n')
    r=run('takeoff',dp,mp,'-o',out)
    rows=list(csv.DictReader(open(out,encoding='utf-8',newline=''))) if os.path.exists(out) else []
    check('mapping approval declaration is explicit and not called verified',r.returncode==0 and rows and 'approval declared' in rows[0]['status'] and 'verified' not in rows[0]['status'].lower())
print(f'\n{len(passed)} passed; {len(failed)} failed')
if failed: sys.exit(1)
