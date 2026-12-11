#!/usr/bin/env python3
"""Regression tests for freight provenance, shared units and evidence audit trail."""
import csv, os, subprocess, sys, tempfile
from openpyxl import load_workbook
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S=os.path.join(ROOT,'scripts')
HEADER='supplier,boq_ref,description,manufacturer_model,compliance,unit,qty,unit_rate,currency,tax_pct,freight,lead_time,validity,source,verification,tax_basis,tax_source,tax_date,tax_jurisdiction,tax_effective_date,tax_publisher,tax_applicability,tax_confidence,freight_basis,freight_source,freight_date,freight_scope,freight_publisher,freight_inclusions,freight_exclusions,freight_confidence\n'
def row(supplier='A', unit='nr', freight_basis='Supplier quoted', freight='100', tax_meta=True, freight_meta=True):
    fields=[supplier,'V-1','Valve','Model-A','Comply',unit,'10','100','SAR','15',freight,'4w','30d',supplier+'.pdf','verified']
    fields += ['Official rate','https://tax.example/rate','2026-12-11','SA','2026-04-01','Tax Authority','Applicable to project supply','High'] if tax_meta else ['']*8
    fields += [freight_basis,supplier+'.pdf' if freight_meta else '', '2026-12-11' if freight_meta else '', 'Route A to site' if freight_meta else '', 'Carrier' if freight_meta else '', 'Delivery to site' if freight_meta else '', 'Offloading excluded' if freight_meta else '', 'High' if freight_meta else '']
    return ','.join(fields)+'\n'
checks=[]
def check(n,ok):
    checks.append((n,bool(ok))); print(('PASS ' if ok else 'FAIL ')+n)
with tempfile.TemporaryDirectory() as d:
    q=os.path.join(d,'q.csv'); out=os.path.join(d,'o.xlsx')
    # Supplier-quoted freight can qualify if every evidence field is present.
    open(q,'w').write(HEADER+row('A')+row('B'))
    r=subprocess.run([sys.executable,'-I',os.path.join(S,'build_workbook.py'),q,'-o',out],capture_output=True,text=True)
    wb=load_workbook(out) if r.returncode==0 else None
    check('two evidenced supplier-quoted offers qualify', wb is not None and all(x[19]=='ELIGIBLE' for x in wb['Quotation Lines'].iter_rows(min_row=2,values_only=True)))
    # Public freight is an estimate, never a supplier quote ranking input.
    open(q,'w').write(HEADER+row('A','nr','Web benchmark — estimated')+row('B','nr','Supplier quoted'))
    r=subprocess.run([sys.executable,'-I',os.path.join(S,'build_workbook.py'),q,'-o',out],capture_output=True,text=True)
    wb=load_workbook(out) if r.returncode==0 else None
    if wb:
        a=list(wb['Quotation Lines'].iter_rows(min_row=2,values_only=True))[0]
        check('web freight benchmark is HOLD for supplier ranking', a[19]=='HOLD' and 'not supplier-quoted' in a[20])
        check('estimated delivered cost kept in separate formula', isinstance(a[37],str) and 'Web benchmark estimate' in a[37])
    else: check('web freight benchmark workbook builds',False)
    # Missing evidence cannot pass merely because the numeric values are present.
    open(q,'w').write(HEADER+row('A','nr','Supplier quoted','100',False,True))
    r=subprocess.run([sys.executable,'-I',os.path.join(S,'build_workbook.py'),q,'-o',out],capture_output=True,text=True)
    wb=load_workbook(out) if r.returncode==0 else None
    check('tax evidence omissions hold the offer', wb is not None and list(wb['Quotation Lines'].iter_rows(min_row=2,values_only=True))[0][19]=='HOLD')
    # Evidence register is first-class, not a generic note.
    open(q,'w').write(HEADER+row('A')+row('B'))
    r=subprocess.run([sys.executable,'-I',os.path.join(S,'build_workbook.py'),q,'-o',out],capture_output=True,text=True)
    wb=load_workbook(out) if r.returncode==0 else None
    check('Assumptions & Evidence sheet contains tax and freight rows', wb is not None and 'Assumptions & Evidence' in wb.sheetnames and wb['Assumptions & Evidence'].max_row==4)
    # A cheapest web benchmark must never beat two actual supplier quotes.
    open(q,'w').write(HEADER+row('A','nr','Supplier quoted','100')+row('B','nr','Supplier quoted','110')+row('C','nr','Web benchmark — estimated','1'))
    r=subprocess.run([sys.executable,'-I',os.path.join(S,'build_workbook.py'),q,'-o',out],capture_output=True,text=True)
    wb=load_workbook(out) if r.returncode==0 else None
    if wb:
        statuses=[x[19] for x in wb['Quotation Lines'].iter_rows(min_row=2,values_only=True)]
        check('cheapest web benchmark cannot enter LOWEST supplier ranking', statuses==['ELIGIBLE','ELIGIBLE','HOLD'] and 'ELIGIBLE' in str(wb['Commercial Comparison']['H4'].value))
    else: check('cheapest web benchmark cannot enter LOWEST supplier ranking',False)
    # Shared unit registry is identical in both scripts; commercial units are accepted but not dimensionally converted.
    boq=os.path.join(d,'u.csv'); issues=os.path.join(d,'issues.csv')
    open(boq,'w').write('item_id,description,unit,qty\nA,Package,Lot,1\nB,Valve,Unit,2\nC,Steel,Tonne,1\nD,Plate,mm,500\nE,Area,sq m,10\n')
    r=subprocess.run([sys.executable,'-I',os.path.join(S,'boq_validate.py'),boq,'-o',issues],capture_output=True,text=True)
    findings=list(csv.DictReader(open(issues))) if os.path.exists(issues) else []
    check('Lot, Unit, Tonne, mm and sq m share one accepted registry', r.returncode==0 and not any(x['check']=='Unrecognised unit' for x in findings))
    open(q,'w').write(HEADER+row('A','mm')+row('B','m'))
    r=subprocess.run([sys.executable,'-I',os.path.join(S,'build_workbook.py'),q,'-o',out],capture_output=True,text=True)
    wb=load_workbook(out) if r.returncode==0 else None
    check('mm and m remain distinct and block cross-unit ranking', wb is not None and all(x[19]=='HOLD' for x in wb['Quotation Lines'].iter_rows(min_row=2,values_only=True)))
failed=[n for n,ok in checks if not ok]
print(f'RESULT: {len(checks)-len(failed)}/{len(checks)} PASS; {len(failed)} FAIL')
sys.exit(1 if failed else 0)
