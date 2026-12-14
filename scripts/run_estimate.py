#!/usr/bin/env python3
"""Run the SUNAH estimator steps in one command and write an auditable run summary.

Each step is the existing script, run unchanged as a separate process; a step runs only
when its inputs are given. Nothing is guessed to fill a missing input: a step without its
inputs is reported as skipped.

  BOQ screening      --boq (CSV or .xlsx; --sheet)                -> 01_boq_findings.csv
  drawing inventory  --dxf (DXF or IFC)                           -> 02_drawing_inventory.json
  layer takeoff      --dxf --mapping                              -> 03_takeoff.csv
  duct area          --dxf --duct-mapping [--fittings]            -> 04_duct_area.csv
  duct sheet mass    + --material-specs --smacna-lookup           -> 05_duct_mass.csv
  reconciliation     --boq + 03_takeoff.csv                       -> 06_reconciliation.csv
  comparison         --quotations [--suppliers]                   -> 07_commercial_comparison.xlsx

An .xlsx BOQ is first written as 00_boq_from_excel.csv (stored cell values) so every later
step reads the same table. Outputs: run_summary.md and run_manifest.json (input SHA-256,
commands, exit codes, messages, status counts).

Exit code: 0 when every step that ran returned 0; 2 when a step reported rejected inputs or
failed (later independent steps still run); 1 for unusable arguments.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import read_table  # noqa: E402

DRAWING_EXT = {".dxf", ".ifc"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def status_counts(path):
    """Rows per status family (text before the first ' — ' / ';') of an output CSV."""
    if not path.endswith(".csv") or not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        key = next((k for k in ("status", "severity") if k in (rd.fieldnames or [])), None)
        if not key:
            return {}
        c = Counter()
        for r in rd:
            s = (r.get(key) or "").lstrip("'").strip()
            c[s.split(" — ")[0].split(";")[0].strip() or "(blank)"] += 1
        return dict(sorted(c.items()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="output folder (must be empty or new)")
    ap.add_argument("--boq", help="client BOQ, CSV or .xlsx")
    ap.add_argument("--sheet", help="worksheet name for an .xlsx BOQ (default: first sheet)")
    ap.add_argument("--dxf", help="drawing: DXF (or IFC for the inventory only). PDF drawings are not accepted")
    ap.add_argument("--mapping", help="layer mapping CSV for dxf_takeoff.py")
    ap.add_argument("--risers", help="approved vertical-run schedule for the layer takeoff (dxf_takeoff.py --risers)")
    ap.add_argument("--duct-mapping", help="duct mapping CSV for duct_area.py")
    ap.add_argument("--fittings", help="approved duct fittings table")
    ap.add_argument("--material-specs", help="approved duct material specifications (duct_mass.py)")
    ap.add_argument("--smacna-lookup", help="approved SMACNA gauge lookup transcribed from the project edition")
    ap.add_argument("--quotations", help="supplier quotation lines CSV or .xlsx")
    ap.add_argument("--suppliers", help="supplier register CSV")
    ap.add_argument("--units-per-m", type=float, help="drawing units per metre when $INSUNITS is missing (engineer-confirmed)")
    ap.add_argument("--encoding", help="DXF text encoding confirmed by the engineer (dxf_takeoff.py)")
    ap.add_argument("--tolerance", type=float, help="reconciliation screening tolerance in %% (reconcile.py default 5)")
    ap.add_argument("--overwrite", action="store_true", help="allow writing into a non-empty output folder")
    a = ap.parse_args(argv)

    problems = []
    inputs = {k: getattr(a, k) for k in ("boq", "dxf", "mapping", "risers", "duct_mapping", "fittings", "material_specs",
                                         "smacna_lookup", "quotations", "suppliers") if getattr(a, k)}
    for name, path in inputs.items():
        if not os.path.isfile(path):
            problems.append(f"--{name.replace('_', '-')}: file not found: {path}")
    if a.dxf:
        ext = os.path.splitext(a.dxf)[1].lower()
        if ext == ".pdf":
            problems.append("--dxf: PDF is not an accepted drawing input; supply DXF (or IFC) exported from the CAD/BIM model")
        elif ext not in DRAWING_EXT:
            problems.append(f"--dxf: unsupported drawing extension '{ext}' (accepted: .dxf, .ifc; convert DWG/RVT/DGN first)")
    if (a.mapping or a.duct_mapping) and not a.dxf:
        problems.append("--mapping/--duct-mapping need --dxf")
    if (a.material_specs or a.smacna_lookup) and not (a.material_specs and a.smacna_lookup and a.duct_mapping):
        problems.append("duct mass needs --duct-mapping, --material-specs and --smacna-lookup together")
    if a.risers and not a.mapping:
        problems.append("--risers needs --dxf and --mapping")
    if a.fittings and not a.duct_mapping:
        problems.append("--fittings needs --duct-mapping")
    if a.suppliers and not a.quotations:
        problems.append("--suppliers needs --quotations")
    if not inputs:
        problems.append("no inputs given")
    if os.path.isdir(a.out) and os.listdir(a.out) and not a.overwrite:
        problems.append(f"output folder {a.out} is not empty (use a new folder, or --overwrite)")
    if problems:
        for p in problems:
            print("ERROR:", p, file=sys.stderr)
        return 1
    os.makedirs(a.out, exist_ok=True)
    out = lambda name: os.path.join(a.out, name)

    steps, notes = [], []

    def run(name, script, args, output):
        cmd = [sys.executable, os.path.join(HERE, script)] + args
        proc = subprocess.run(cmd, capture_output=True, text=True)
        rec = {"step": name, "command": [os.path.relpath(c) if os.path.exists(c) else c for c in cmd[1:]],
               "exit_code": proc.returncode, "output": output if os.path.exists(output) else None,
               "messages": (proc.stderr.strip() + ("\n" + proc.stdout.strip() if proc.stdout.strip() else "")).strip()[-4000:],
               "status_counts": status_counts(output)}
        steps.append(rec)
        print(f"[{'ok' if proc.returncode == 0 else 'exit ' + str(proc.returncode)}] {name}", file=sys.stderr)
        return proc.returncode == 0 or os.path.exists(output)

    def skip(name, why):
        steps.append({"step": name, "skipped": why})

    boq = a.boq
    if boq and os.path.splitext(boq)[1].lower() in (".xlsx", ".xlsm"):
        try:
            heads, rows, xnotes = read_table(boq, a.sheet)
        except ValueError as e:
            print(f"ERROR: --boq: {e}", file=sys.stderr)
            return 1
        boq = out("00_boq_from_excel.csv")
        with open(boq, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=heads, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        notes += [f"BOQ Excel: {n}" for n in xnotes]
        notes.append(f"BOQ Excel converted to {os.path.basename(boq)} ({len(rows)} rows); later steps read this CSV")

    if boq:
        run("BOQ screening", "boq_validate.py", [boq, "-o", out("01_boq_findings.csv")], out("01_boq_findings.csv"))
    else:
        skip("BOQ screening", "no --boq")

    if a.dxf:
        ok = run("Drawing inventory", "drawing_reader.py", [a.dxf, "--output", out("02_drawing_inventory.json")], out("02_drawing_inventory.json"))
        if not ok and a.dxf.lower().endswith(".dxf"):
            # ezdxf is strict about DXF structure (e.g. missing subclass markers from non-AutoCAD
            # exporters); the takeoff's own parser is not. Use it for the layer inventory instead.
            args = ["inspect", a.dxf] + (["--encoding", a.encoding] if a.encoding else [])
            proc = subprocess.run([sys.executable, os.path.join(HERE, "dxf_takeoff.py")] + args, capture_output=True, text=True)
            with open(out("02_drawing_inspect.txt"), "w", encoding="utf-8") as fh:
                fh.write(proc.stdout)
            steps.append({"step": "Layer inventory (fallback reader)", "command": ["dxf_takeoff.py"] + args,
                          "exit_code": proc.returncode, "output": out("02_drawing_inspect.txt"),
                          "messages": proc.stderr.strip()[-4000:], "status_counts": {}})
            notes.append("ezdxf could not read the DXF (see Drawing inventory messages); the layer inventory comes from "
                         "dxf_takeoff.py's parser instead. Ask for a clean re-export if entity counts matter")
    else:
        skip("Drawing inventory", "no --dxf")

    takeoff = None
    if a.dxf and a.mapping:
        args = ["takeoff", a.dxf, a.mapping, "-o", out("03_takeoff.csv")]
        if a.units_per_m: args += ["--units-per-m", str(a.units_per_m)]
        if a.encoding: args += ["--encoding", a.encoding]
        if a.risers: args += ["--risers", a.risers]
        if run("Layer takeoff", "dxf_takeoff.py", args, out("03_takeoff.csv")):
            takeoff = out("03_takeoff.csv")
    else:
        skip("Layer takeoff", "needs --dxf and --mapping")

    duct = None
    if a.dxf and a.duct_mapping:
        args = [a.dxf, a.duct_mapping, "-o", out("04_duct_area.csv")]
        if a.units_per_m: args += ["--units-per-m", str(a.units_per_m)]
        if a.fittings: args += ["--fittings", a.fittings]
        if run("Duct developed area", "duct_area.py", args, out("04_duct_area.csv")):
            duct = out("04_duct_area.csv")
    else:
        skip("Duct developed area", "needs --dxf and --duct-mapping")

    if duct and a.material_specs and a.smacna_lookup:
        run("Duct sheet mass", "duct_mass.py", [duct, a.material_specs, a.smacna_lookup, "-o", out("05_duct_mass.csv")], out("05_duct_mass.csv"))
    else:
        skip("Duct sheet mass", "needs duct area plus approved --material-specs and --smacna-lookup")

    rec = None
    if boq and takeoff:
        args = [boq, takeoff, "-o", out("06_reconciliation.csv")]
        if a.tolerance is not None: args += ["--tolerance", str(a.tolerance)]
        if run("Drawing-to-BOQ reconciliation", "reconcile.py", args, out("06_reconciliation.csv")):
            rec = out("06_reconciliation.csv")
        if duct:
            notes.append("Duct area rows (04) are per size/fitting (ITEM@800x500, ITEM@FIT:...) and are not merged into the "
                         "reconciliation; compare them with the BOQ duct items by review")
    else:
        skip("Drawing-to-BOQ reconciliation", "needs --boq and a layer takeoff")

    if a.quotations:
        args = [a.quotations, "-o", out("07_commercial_comparison.xlsx")]
        if a.suppliers: args += ["--suppliers", a.suppliers]
        if boq: args += ["--boq", boq]
        if rec: args += ["--reconciliation", rec]
        run("Commercial comparison workbook", "build_workbook.py", args, out("07_commercial_comparison.xlsx"))
    else:
        skip("Commercial comparison workbook", "no --quotations")

    ran = [s for s in steps if "exit_code" in s]
    worst = 0 if all(s["exit_code"] == 0 for s in ran) else 2
    manifest = {"tool": "SUNAH Project Estimator AI run_estimate.py",
                "run_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "inputs": {k: {"path": v, "sha256": sha256(v)} for k, v in inputs.items()},
                "notes": notes, "steps": steps, "exit_code": worst}
    with open(out("run_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)

    md = ["# Estimator run summary", "",
          "> Screening and estimating aid. Every quantity, rate and ranking below needs engineer review before "
          "pricing, award or submission. Rows marked Hold, Pending, Partial, Rejected, Unmeasured or UNSIZED are not quantities.",
          "", f"Run at {manifest['run_at']} — overall exit code {worst}.", "", "## Inputs", "",
          "| input | file | SHA-256 (first 16) |", "|---|---|---|"]
    md += [f"| {k} | `{v['path']}` | `{v['sha256'][:16]}` |" for k, v in manifest["inputs"].items()]
    md += ["", "## Steps", "", "| step | result | output | statuses |", "|---|---|---|---|"]
    for s in steps:
        if "skipped" in s:
            md.append(f"| {s['step']} | skipped: {s['skipped']} | | |")
            continue
        counts = ", ".join(f"{k}: {v}" for k, v in s["status_counts"].items())
        res = "ok" if s["exit_code"] == 0 else f"exit {s['exit_code']} — see messages"
        md.append(f"| {s['step']} | {res} | {os.path.basename(s['output']) if s['output'] else 'not written'} | {counts} |")
    if notes:
        md += ["", "## Notes", ""] + [f"- {n}" for n in notes]
    md += ["", "## Messages from each step", ""]
    for s in ran:
        if s["messages"]:
            md += [f"### {s['step']}", "", "```", s["messages"], "```", ""]
    with open(out("run_summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    print(f"Summary: {out('run_summary.md')} (exit {worst})", file=sys.stderr)
    return worst


if __name__ == "__main__":
    raise SystemExit(main())
