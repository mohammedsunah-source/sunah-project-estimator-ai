#!/usr/bin/env python3
"""Repeatable 20k-row workbook build/load stress check; run from package root."""
import csv, os, subprocess, sys, tempfile, time
from openpyxl import load_workbook
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT=os.path.join(ROOT,'scripts','build_workbook.py')
N=int(sys.argv[1]) if len(sys.argv)>1 else 20000
HEADER=['supplier','boq_ref','description','manufacturer_model','compliance','unit','qty','unit_rate','currency','tax_pct','freight','lead_time','validity','source','verification']
with tempfile.TemporaryDirectory() as d:
    src=os.path.join(d,'offers.csv'); out=os.path.join(d,'offers.xlsx')
    with open(src,'w',encoding='utf-8',newline='') as f:
        w=csv.writer(f); w.writerow(HEADER)
        for i in range(N):
            w.writerow([f'S{i%5}',f'R-{i//5}','Test item','Model','Comply','nr',10,(i%7)+1,'SAR',15,0,'1w','30d','quote.pdf',''])
    t=time.perf_counter()
    r=subprocess.run([sys.executable,'-I',SCRIPT,src,'-o',out],capture_output=True,text=True)
    elapsed=time.perf_counter()-t
    if r.returncode:
        print(r.stdout); print(r.stderr,file=sys.stderr); sys.exit(r.returncode)
    wb=load_workbook(out,read_only=True,data_only=False)
    ql=wb['Quotation Lines']; cc=wb['Commercial Comparison']; ev=wb['Assumptions & Evidence']
    ok=ql.max_row==N+1 and cc.max_row>0 and ev.max_row<=4
    wb.close()
    print(f'PASS {N:,}-offer workbook build and read-only verification; {elapsed:.2f}s; {os.path.getsize(out):,} bytes; {r.stdout.strip()}')
    sys.exit(0 if ok and elapsed<60 else 1)
