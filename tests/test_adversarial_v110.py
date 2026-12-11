#!/usr/bin/env python3
"""Adversarial tests for boq_validate.py and build_workbook.py (v1.10.x). Run: python3 -I tests/test_adversarial_v110.py
Every case below was a real failure (or a plausible one) found by hostile input; each asserts fail-safe behaviour."""
import csv, os, subprocess, sys, tempfile, time
from openpyxl import load_workbook

S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")
fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))
    if not cond: fails.append(name)
def run(script, *args):
    return subprocess.run([sys.executable, "-I", os.path.join(S, script), *args], capture_output=True, text=True)
def w(p, t, mode="w"): open(p, mode, **({} if "b" in mode else {"encoding": "utf-8"})).write(t)
def rd(p): return list(csv.DictReader(open(p, encoding="utf-8")))
H = "supplier,boq_ref,description,manufacturer_model,compliance,unit,qty,unit_rate,currency,tax_pct,freight,lead_time,validity,source,verification\n"

with tempfile.TemporaryDirectory() as d:
    p = lambda n: os.path.join(d, n)
    def val(text, name="b.csv"):
        w(p(name), text); r = run("boq_validate.py", p(name), "-o", p("o.csv"))
        return r, (rd(p("o.csv")) if os.path.exists(p("o.csv")) else [])
    def has(f, chk, iid=None): return any(x["check"] == chk and (iid is None or x["item_id"] == iid) for x in f)

    # ---------- boq_validate ----------
    r, f = val("item_id,description,unit,qty,amount\nA-1,Totalizer flow meter,nr,2,100\nA-2,Total station bracket,nr,1,50\nA-3,Pipe,m,3,30\n")
    check("real items starting with 'Total...' are NOT swallowed as subtotals", r.returncode == 0 and not has(f, "Total arithmetic"))
    r, f = val("item_id,description,unit,qty\nA-1,x,m,\"1,5\"\nA-2,y,m,\"1,234.5\"\nA-3,z,m,\"1.234,5\"\n")
    check("ambiguous decimal comma '1,5' is rejected, never read as 15", has(f, "Non-numeric qty", "A-1"))
    check("'1.234,5' rejected as ambiguous", has(f, "Non-numeric qty", "A-3"))
    check("'1,234.5' accepted as 1234.5", not has(f, "Non-numeric qty", "A-2"))
    r, f = val("item_id;description;unit;qty\nA-1;x;m;5\nA-1;y;m;5\n")
    check("semicolon-delimited CSV is detected", r.returncode == 0 and has(f, "Duplicate item ID"))
    r, f = val("item_id,description,unit,qty\nA-1,x,m,5\n a-1 ,y,m,5\nA\u20131,z,m,5\n")
    check("duplicate IDs caught after trim / case / en-dash normalisation", sum(1 for x in f if x["check"] == "Duplicate item ID") == 2)
    r, f = val("item_id,description,unit,qty\nA-1,x,m,5,extra,more\n")
    check("extra cells beyond header flagged (shifted columns)", has(f, "Extra cells"))
    r, f = val("item_id,unit,qty,qty\nA-1,m,5,6\n")
    check("duplicate column header flagged", has(f, "Duplicate column header"))
    r, f = val("item_id,description,unit,qty\n=cmd|calc,x,m,abc\n")
    check("CSV/formula injection neutralised in findings file", "'=cmd" in open(p("o.csv"), encoding="utf-8").read() and not open(p("o.csv"), encoding="utf-8").read().count(",=cmd"))
    r, f = val("item_id,description,unit,qty,rate,amount\nA-1,x,m,nan,1,1\nA-2,y,m,inf,1,1\nA-3,z,m,1e308,1e308,5\n")
    check("nan / inf / overflow handled without crash or giant output", r.returncode == 0 and has(f, "Non-numeric qty", "A-1") and has(f, "Line arithmetic", "A-3") and max(len(x["detail"]) for x in f) < 200)
    w(p("e.csv"), ""); r = run("boq_validate.py", p("e.csv"), "-o", p("o.csv")); check("empty file -> clean error, no traceback", r.returncode == 2 and "Traceback" not in r.stderr)
    r = run("boq_validate.py", p("missing.csv"), "-o", p("o.csv")); check("missing file -> clean error", r.returncode == 2 and "Traceback" not in r.stderr)
    w(p("x.xlsx"), b"PK\x03\x04" + b"0" * 40, "wb"); r = run("boq_validate.py", p("x.xlsx"), "-o", p("o.csv")); check(".xlsx passed as CSV -> clear message", r.returncode == 2 and "Excel" in r.stderr)
    w(p("bin.csv"), bytes(range(256)) * 4, "wb"); r = run("boq_validate.py", p("bin.csv"), "-o", p("o.csv")); check("binary garbage -> clean error", r.returncode == 2 and "Traceback" not in r.stderr and len(r.stderr) < 300)
    w(p("ar.csv"), "item_id,description,unit,qty\nA-1,\u0645\u0627\u0633\u0648\u0631,m,5\n".encode("cp1256"), "wb"); r = run("boq_validate.py", p("ar.csv"), "-o", p("o.csv")); check("Windows-1256 (Arabic Excel) CSV reads without crash", r.returncode == 0 and "Windows-1256" in r.stderr)
    w(p("u16.csv"), "item_id,description,unit,qty\nA-1,x,m,5\n".encode("utf-16"), "wb"); r = run("boq_validate.py", p("u16.csv"), "-o", p("o.csv")); check("UTF-16 CSV reads", r.returncode == 0 and "1 item lines" not in r.stdout and "item lines screened: 1" in r.stdout, r.stdout + r.stderr)
    big = "item_id,description,unit,qty,rate,amount\n" + "".join(f"B-{i},Pipe {i % 500},m,{i % 90 + 1},2,{(i % 90 + 1) * 2}\n" for i in range(50000))
    w(p("big.csv"), big); t = time.time(); r = run("boq_validate.py", p("big.csv"), "-o", p("o.csv")); check("50,000-row BOQ validates in < 20 s", r.returncode == 0 and time.time() - t < 20, round(time.time() - t, 1))

    # ---------- build_workbook ----------
    def wbk(text, *extra, name="q.csv"):
        w(p(name), text); r = run("build_workbook.py", p(name), "-o", p("o.xlsx"), *extra)
        return r, (load_workbook(p("o.xlsx")) if os.path.exists(p("o.xlsx")) and r.returncode == 0 else None)
    def exc(wb): return [str(r[1].value) for r in wb["Exceptions & Clarifications"].iter_rows(min_row=2)]
    os.path.exists(p("o.xlsx")) and os.remove(p("o.xlsx"))
    r, _ = wbk("supplier,boq_ref,qty\nA,V-1,5\n"); check("missing required columns -> clean error naming them", r.returncode != 0 and "unit_rate" in (r.stderr + r.stdout) and "Traceback" not in r.stderr)
    r, wb = wbk(H + 'A,V-1,x,m,Comply,nr,10,"1,5",SAR,15,0,1,1,s,\nB,V-1,x,m,Comply,nr,10,"1.234,50",SAR,15,0,1,1,s,\n')
    ql = wb["Quotation Lines"]; check("European decimal rates are NOT guessed (blank, logged)", ql["H2"].value is None and ql["H3"].value is None and any("ambiguous" in x for x in exc(wb)))
    r, wb = wbk(H.replace(",", ";").strip() + "\n" + "A;V-1;x;m;Comply;nr;10;5;SAR;15;0;1;1;s;\n"); check("semicolon-delimited quotation file works", r.returncode == 0 and wb["Quotation Lines"]["H2"].value == 5)
    r, wb = wbk(H + 'A,V-1,x,m,Comply,nr,10,5,SAR,0,0,1,1,s,\nB,V-1,x,m,Comply,nr,10,4,sar ,0,0,1,1,s,\nC,V-1,x,m,Comply,nr,10,3,,0,0,1,1,s,\n')
    check("'SAR' vs 'sar ' is one currency (no false mixed-currency)", not any("mixed currencies" in x for x in exc(wb)), str(exc(wb)))
    check("blank currency logged and line not ranked", any("currency missing" in x for x in exc(wb)))
    r, wb = wbk(H + 'A,V-1,x,m,Comply,nr,10,5,SAR,15,abc,1,1,s,\nB,V-1,x,m,Comply,nr,10,4,SAR,15,,1,1,s,\n')
    check("blank/invalid freight logged per supplier (not silently 0)", sum("freight" in x for x in exc(wb)) >= 4, str(exc(wb)))
    r, wb = wbk(H + 'A,V-1,x,m,Comply,nr,10,5,SAR,0,0,1,1,s,\nA,V-1,x,m,Comply,nr,10,4,SAR,0,0,1,1,s,\n')
    check("same supplier twice on one BOQ item flagged", any("alternates or duplicates" in x for x in exc(wb)))
    r, wb = wbk(H + 'A,V-1,x,m,Comply,nr,10,5,SAR,0,0,1,1,s,\nB,V-1,x,m,Comply,nr,-3,5,SAR,0,0,1,1,s,\nC,V-1,x,m,Comply,nr,10,5,SAR,150,0,1,1,s,\n')
    check("negative qty / tax>100 rejected and logged", any("negative" in x for x in exc(wb)) and any("tax_pct" in x for x in exc(wb)))
    r, wb = wbk(H + '=HYPERLINK("http://evil"),=1+1,@SUM(1),+x,Comply,nr,10,5,SAR,15,0,1,1,=cmd,-1\n')
    cells = [c.value for row in wb["Quotation Lines"].iter_rows(min_row=2, max_row=2) for c in row if c.column in (1, 2, 3, 4, 17, 18)]
    check("formula injection neutralised in text columns", all(not str(v).startswith(("=", "+", "-", "@")) for v in cells), str(cells))
    w(p("bq.csv"), "item_id,qty,unit\nV-1,10,nr\nV-1,10,nr\nV-2,,m\n")
    r, wb = wbk(H + "A,V-1,x,m,Comply,nr,10,5,SAR,0,0,1,1,s,\nA,V-2,x,m,Comply,m,10,5,SAR,0,0,1,1,s,\n", "--boq", p("bq.csv"))
    qc = [x[18].value for x in wb["Quotation Lines"].iter_rows(min_row=2)]
    check("duplicate / blank BOQ rows are 'not compared', never silently OK", qc[0].startswith("BOQ ID duplicated") and qc[1].startswith("BOQ qty missing"), str(qc))
    r = run("build_workbook.py", p("q.csv"), "-o", p("o2.xlsx"), "--boq", p("nope.csv")); check("--boq pointing to missing file -> clean error", r.returncode != 0 and "Traceback" not in r.stderr)
    w(p("x2.xlsx"), b"PK\x03\x04" + b"0" * 40, "wb"); r = run("build_workbook.py", p("x2.xlsx"), "-o", p("o3.xlsx")); check("quotation .xlsx passed as CSV -> clear message", r.returncode != 0 and "Excel" in (r.stderr + r.stdout))
    big = H + "".join(f"S{i % 5},R-{i // 5},d,m,Comply,nr,10,{i % 7 + 1},SAR,15,0,1,1,s,\n" for i in range(20000))
    w(p("bigq.csv"), big); t = time.time(); r = run("build_workbook.py", p("bigq.csv"), "-o", p("big.xlsx")); check("20,000 offer lines build in < 60 s (no quadratic blow-up)", r.returncode == 0 and time.time() - t < 60, round(time.time() - t, 1))

print(f"\nSUMMARY {sum(1 for _ in range(0))}" if False else ("\nALL PASSED" if not fails else f"\n{len(fails)} FAILED: {fails}"))
sys.exit(1 if fails else 0)
