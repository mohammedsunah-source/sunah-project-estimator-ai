"""Every bundled script must start under `python3 -I` (isolated mode), as SKILL.md instructs.

Isolated mode removes the script's own folder from sys.path, so each script must add it
itself before importing sibling modules (common.py, unit_registry.py, dxf_takeoff.py).
"""
import pathlib
import subprocess
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"
NAMES = ["boq_validate.py", "build_workbook.py", "drawing_reader.py", "duct_area.py",
         "duct_mass.py", "dxf_takeoff.py", "reconcile.py", "run_estimate.py"]

failed = []
for name in NAMES:
    proc = subprocess.run([sys.executable, "-I", str(SCRIPTS / name), "--help"],
                          capture_output=True, text=True, timeout=120)
    ok = proc.returncode == 0 and "usage" in proc.stdout.lower()
    print(("PASS" if ok else "FAIL"), name, "" if ok else proc.stderr.strip().splitlines()[-1:])
    if not ok:
        failed.append(name)
print(f"RESULT: {len(NAMES) - len(failed)}/{len(NAMES)} scripts start in isolated mode")
sys.exit(1 if failed else 0)
