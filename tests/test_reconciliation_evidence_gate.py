#!/usr/bin/env python3
"""Evidence-gate integration tests for DXF takeoff and BOQ reconciliation."""
import csv
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
FIXTURE = ROOT / "examples" / "villa-300m-pipes-1120m2-ducts" / "inputs"


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class VillaEvidenceGateTests(unittest.TestCase):
    def test_real_dxf_pipeline_accepts_pipe_lengths_but_rejects_duct_polygon_as_developed_area(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            mapping_rows = [row for row in read_csv(FIXTURE / "mapping.csv") if row["measure"] == "length"]
            mapping_path = tmp / "mapping.csv"
            fields = list(mapping_rows[0]) + ["mapping_approved_by", "mapping_approved_at", "mapping_revision"]
            with mapping_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                for row in mapping_rows:
                    row.update(mapping_approved_by="Synthetic test fixture only",
                               mapping_approved_at="2026-12-14", mapping_revision="TEST-ONLY")
                    writer.writerow(row)

            takeoff_path = tmp / "takeoff.csv"
            run = subprocess.run(
                [sys.executable, "-I", str(SCRIPTS / "dxf_takeoff.py"), "takeoff",
                 str(FIXTURE / "villa_complete_mep.dxf"), str(mapping_path), "-o", str(takeoff_path)],
                capture_output=True, text=True,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            takeoff = read_csv(takeoff_path)
            pipes = [row for row in takeoff if row["item_id"].startswith("PIP-")]
            self.assertEqual(len(pipes), 9)
            self.assertAlmostEqual(sum(float(row["qty"]) for row in pipes), 300.0, places=3)
            self.assertTrue(all(row["status"].startswith("Measured") for row in pipes))

            # Inject the old, misleading numeric duct values into a temporary
            # takeoff to prove reconciliation refuses the semantic mismatch.
            boq_rows = read_csv(FIXTURE / "boq.csv")
            ducts = [row for row in boq_rows if row["item_id"].startswith("DCT-")]
            combined_path = tmp / "combined_takeoff.csv"
            fields = ["item_id", "unit", "qty", "status", "evidence", "measure", "measurement_semantics"]
            with combined_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                for row in pipes:
                    writer.writerow({key: row.get(key, "") for key in fields})
                for row in ducts:
                    writer.writerow({
                        "item_id": row["item_id"], "unit": row["unit"], "qty": row["qty"],
                        "status": "Measured (synthetic adversarial stale row)",
                        "evidence": "synthetic-stale-takeoff.dxf:" + row["item_id"],
                        "measure": "area", "measurement_semantics": "developed_surface_area",
                    })

            reconciliation_path = tmp / "reconciliation.csv"
            run = subprocess.run(
                [sys.executable, "-I", str(SCRIPTS / "reconcile.py"),
                 str(FIXTURE / "boq.csv"), str(combined_path), "-o", str(reconciliation_path)],
                capture_output=True, text=True,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            reconciliation = {row["item_id"]: row for row in read_csv(reconciliation_path)}
            for row in pipes:
                result = reconciliation[row["item_id"]]
                self.assertEqual(result["status"], "Matched - tolerance screen")
                self.assertEqual(result["variance_pct"], "+0.00")
            for row in ducts:
                result = reconciliation[row["item_id"]]
                self.assertEqual(result["status"], "Measurement semantics mismatch")
                self.assertEqual(result["drawing_qty"], "")
                self.assertEqual(result["variance_pct"], "")

    def test_rejected_numeric_takeoff_is_not_reconciled(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            boq = tmp / "boq.csv"
            takeoff = tmp / "takeoff.csv"
            output = tmp / "reconciliation.csv"
            boq.write_text("item_id,description,unit,qty\nDCT-001,Duct,m2,260\n", encoding="utf-8")
            takeoff.write_text(
                "item_id,unit,qty,status,evidence\n"
                "DCT-001,m2,260,Rejected — polygon area is not developed area,fixture.dxf:D1\n",
                encoding="utf-8",
            )
            run = subprocess.run(
                [sys.executable, "-I", str(SCRIPTS / "reconcile.py"), str(boq), str(takeoff), "-o", str(output)],
                capture_output=True, text=True,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            result = read_csv(output)[0]
            self.assertEqual(result["status"], "Drawing measurement not accepted")
            self.assertEqual(result["drawing_qty"], "")
            self.assertEqual(result["variance_pct"], "")


if __name__ == "__main__":
    unittest.main()
