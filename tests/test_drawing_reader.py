#!/usr/bin/env python3
"""Focused tests for the multi-format drawing intake; optional adapters fail closed."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "drawing_reader.py"
spec = importlib.util.spec_from_file_location("drawing_reader", SCRIPT)
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


class FormatDetectionTests(unittest.TestCase):
    def test_extension_detection(self):
        for suffix, expected in [(".dxf","dxf"),(".pdf","pdf"),(".ifc","ifc"),
                                 (".dwg","dwg"),(".rvt","rvt"),(".dgn","dgn")]:
            self.assertEqual(reader.detect_format(Path("drawing" + suffix)), expected)

    def test_binary_dxf_magic(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unknown.bin"
            path.write_bytes(b"AutoCAD Binary DXF" + b" " * 20)
            self.assertEqual(reader.detect_format(path), "dxf")

    def test_pdf_magic(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unknown.bin"
            path.write_bytes(b"%PDF-1.7\n")
            self.assertEqual(reader.detect_format(path), "pdf")

    def test_unknown_format_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "drawing.xyz"
            path.write_bytes(b"not a drawing")
            with self.assertRaises(ValueError):
                reader.detect_format(path)

    def test_pdf_scale_must_be_positive(self):
        with self.assertRaises(ValueError):
            reader.read_pdf(Path("not-opened.pdf"), 0)

    def test_proprietary_formats_require_conversion(self):
        for fmt in ("dwg", "rvt", "dgn"):
            report = reader.inspect(Path("model." + fmt))
            self.assertEqual(report["status"], "conversion_required")
            self.assertEqual(report["coverage"]["inspected"], 0)


if __name__ == "__main__":
    unittest.main()
