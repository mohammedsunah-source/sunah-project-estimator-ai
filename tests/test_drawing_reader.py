#!/usr/bin/env python3
"""Focused unit and adapter integration tests for SUNAH drawing_reader."""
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


class AdapterIntegrationTests(unittest.TestCase):
    def test_dxf_line_uses_declared_units(self):
        try:
            import ezdxf
        except ImportError:
            self.skipTest("ezdxf not installed")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "one_metre.dxf"
            doc = ezdxf.new()
            doc.header["$INSUNITS"] = 4  # millimetres
            doc.modelspace().add_line((0, 0), (1000, 0), dxfattribs={"layer": "CHW"})
            doc.saveas(path)
            report = reader.read_dxf(path)
            self.assertEqual(report["coverage"]["extracted"], 1)
            self.assertAlmostEqual(report["items"][0]["length_m"], 1.0, places=6)
            self.assertEqual(report["items"][0]["layer"], "CHW")

    def test_pdf_vector_requires_explicit_calibration(self):
        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF not installed")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "vector.pdf"
            pdf = fitz.open()
            page = pdf.new_page(width=200, height=100)
            page.draw_line(fitz.Point(10, 10), fitz.Point(82, 10))
            pdf.save(path)
            pdf.close()
            uncalibrated = reader.read_pdf(path)
            self.assertIsNone(uncalibrated["units"]["points_per_metre"])
            self.assertNotIn("length_m", uncalibrated["items"][0])
            calibrated = reader.read_pdf(path, 72.0)
            self.assertAlmostEqual(calibrated["items"][0]["length_m"], 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
