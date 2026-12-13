#!/usr/bin/env python3
"""Project-isolated adapter for the SUNAH Cooling Load RTS engine submodule.

Accepts a complete, reviewed RTS input JSON. It intentionally does not infer
thermal constructions, occupancy, glazing, weather or schedules from BOQ/DXF.
"""
from __future__ import annotations
import argparse, hashlib, json, math, re, shutil, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ENGINE_ROOT = ROOT / "vendor" / "sunah-cooling-load-skill"
ENGINE_SCRIPTS = ENGINE_ROOT / "scripts"
PROJECT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
ENGINE_COMMIT = "676d3676743145a71f66fb8c242464996348197b"


class IntegrationError(RuntimeError):
    pass


def _read_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise IntegrationError(f"Cannot read valid JSON input: {exc}") from exc


def _run(command: list[str], cwd: Path, timeout: int = 300) -> dict[str, Any]:
    try:
        proc = subprocess.run(command, cwd=str(cwd), capture_output=True,
                              text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        return {"returncode": 124, "stdout": exc.stdout or "",
                "stderr": f"Timed out after {timeout} seconds"}
    return {"returncode": proc.returncode, "stdout": proc.stdout[-12000:],
            "stderr": proc.stderr[-12000:]}


def run_study(input_json: str | Path, project_id: str, project_name: str,
              output_root: str | Path | None = None) -> dict[str, Any]:
    if not PROJECT_ID_RE.fullmatch(project_id):
        raise IntegrationError("project_id must be 1-80 safe characters; path separators are forbidden.")
    if not isinstance(project_name, str) or not project_name.strip():
        raise IntegrationError("project_name is required.")
    source = Path(input_json).expanduser().resolve()
    inp = _read_json(source)
    if not isinstance(inp, dict):
        raise IntegrationError("Cooling-load input must be a JSON object.")
    if not (ENGINE_SCRIPTS / "rts_engine.py").is_file():
        raise IntegrationError(
            "Cooling-load submodule is missing. Run: git submodule update --init --recursive"
        )

    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    out_root = Path(output_root).expanduser().resolve() if output_root else ROOT / "outputs" / "cooling_load"
    project_root = out_root / project_id
    project_root.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix=digest[:10] + "-", dir=str(project_root)))
    input_copy = run_dir / "input.json"
    shutil.copyfile(source, input_copy)

    manifest: dict[str, Any] = {
        "schema_version": "1.0", "project_id": project_id,
        "project_name": project_name.strip(), "input_sha256": digest,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "engine_source": "https://github.com/mohammedsunah-source/sunah-cooling-load-skill",
        "engine_source_commit": ENGINE_COMMIT, "run_directory": str(run_dir),
        "engineering_review_required": True, "status": "blocked",
        "steps": {}, "outputs": {}
    }
    selftest = _run([sys.executable, str(ENGINE_SCRIPTS / "selftest.py")], ENGINE_ROOT)
    manifest["steps"]["engine_selftest"] = selftest
    if selftest["returncode"] != 0:
        manifest["failure_reason"] = "Cooling-load engine selftest failed; calculation was not run."
        (run_dir / "integration.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    result_path = run_dir / "result.json"
    calc = _run([sys.executable, str(ENGINE_SCRIPTS / "rts_engine.py"),
                 str(input_copy), "-o", str(result_path), "--sensitivity"], ENGINE_ROOT)
    manifest["steps"]["rts_calculation"] = calc
    if calc["returncode"] != 0 or not result_path.is_file():
        manifest["failure_reason"] = "RTS calculation failed; no estimate values were released."
        (run_dir / "integration.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    audit_path = run_dir / "audit.json"
    audit = _run([sys.executable, str(ENGINE_SCRIPTS / "audit.py"),
                  str(input_copy), str(result_path), "-o", str(audit_path)], ENGINE_ROOT)
    manifest["steps"]["engineering_input_audit"] = audit
    result = _read_json(result_path)
    findings = _read_json(audit_path) if audit_path.is_file() else [
        {"severity": "ERROR", "code": "AUDIT-MISSING", "message": "Audit output was not created."}
    ]
    errors = [x for x in findings if isinstance(x, dict) and x.get("severity") == "ERROR"]
    warnings = [x for x in findings if isinstance(x, dict) and x.get("severity") == "WARN"]
    building = result.get("building", {})
    required = ("sensible_kw", "latent_kw", "total_kw", "total_tr", "total_btuh")
    numeric_ok = all(isinstance(building.get(k), (int, float))
                     and not isinstance(building.get(k), bool)
                     and math.isfinite(building[k]) for k in required)
    if not numeric_ok:
        errors.append({"severity": "ERROR", "code": "ADAPTER-RESULT",
                       "message": "Required building result fields are missing or non-finite."})

    manifest.update({
        "status": "blocked" if errors or audit["returncode"] != 0 else "calculated",
        "calculation_status": result.get("status", "unknown"),
        "method": result.get("method"),
        "building": {k: building.get(k) for k in required + ("peak_hour", "area_m2")},
        "room_count": len(result.get("rooms", [])),
        "room_results": result.get("rooms", []),
        "audit": {"status": "FAIL" if errors or audit["returncode"] != 0 else "PASS",
                  "error_count": len(errors), "warning_count": len(warnings),
                  "findings": findings},
        "outputs": {"input_snapshot": str(input_copy), "result_json": str(result_path),
                    "audit_json": str(audit_path)}
    })
    if errors or audit["returncode"] != 0:
        manifest["failure_reason"] = "Audit found blocking errors or did not complete successfully."
    manifest["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    integration_path = run_dir / "integration.json"
    manifest["outputs"]["integration_json"] = str(integration_path)
    integration_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Run an isolated SUNAH cooling-load study.")
    parser.add_argument("input_json")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--output-root")
    args = parser.parse_args()
    try:
        result = run_study(args.input_json, args.project_id, args.project_name, args.output_root)
    except IntegrationError as exc:
        print(json.dumps({"status": "blocked", "error": str(exc)}, indent=2))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("status") == "calculated" else 1


if __name__ == "__main__":
    raise SystemExit(main())
