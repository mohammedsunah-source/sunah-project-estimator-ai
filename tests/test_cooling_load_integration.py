#!/usr/bin/env python3
"""Integration tests for engine execution and project isolation."""
import tempfile, unittest
from pathlib import Path
from scripts.cooling_load_adapter import IntegrationError, run_study, ENGINE_ROOT


class CoolingLoadIntegrationTests(unittest.TestCase):
    def test_two_projects_get_isolated_run_directories(self):
        fixture = ENGINE_ROOT / "examples" / "test_fixture" / "input_rts.json"
        with tempfile.TemporaryDirectory() as td:
            a = run_study(fixture, "PROJECT-A", "Villa A", Path(td))
            b = run_study(fixture, "PROJECT-B", "Office B", Path(td))
            self.assertEqual(a["status"], "calculated", a.get("failure_reason"))
            self.assertEqual(b["status"], "calculated", b.get("failure_reason"))
            self.assertNotEqual(a["run_directory"], b["run_directory"])
            self.assertEqual(a["input_sha256"], b["input_sha256"])
            self.assertTrue(Path(a["outputs"]["result_json"]).is_file())
            self.assertTrue(Path(b["outputs"]["audit_json"]).is_file())
            self.assertIn(a["calculation_status"], {"preliminary", "weather_based", "final"})

    def test_path_traversal_is_rejected(self):
        fixture = ENGINE_ROOT / "examples" / "test_fixture" / "input_rts.json"
        with self.assertRaises(IntegrationError):
            run_study(fixture, "../OTHER", "Invalid", tempfile.gettempdir())

    def test_malformed_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.json"
            bad.write_text("{broken", encoding="utf-8")
            with self.assertRaises(IntegrationError):
                run_study(bad, "PROJECT-C", "Broken", Path(td))


if __name__ == "__main__":
    unittest.main(verbosity=2)
