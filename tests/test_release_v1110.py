#!/usr/bin/env python3
"""Tests for v1.11.0 features: duct size from drawing text labels, fitting rows with an
approved area table, and the preliminary (not-for-award) commercial comparison flag."""
import csv, math, os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
import duct_area, duct_mass  # noqa: E402

passed = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f" :: {detail}"))
    if not cond: raise AssertionError(name)
    passed.append(name)

try:
    import ezdxf
except ImportError:
    print("SKIP v1.11.0 drawing checks: ezdxf not installed"); ezdxf = None

def write(path, text):
    with open(path, "w", encoding="utf-8") as fh: fh.write(text)

MAP_HEAD = "layer,item_id,measure,unit,measurement_semantics,size_source,label_layer,label_max_distance_mm\n"

with tempfile.TemporaryDirectory() as d:
    p = lambda n: os.path.join(d, n)
    if ezdxf:
        doc = ezdxf.new("R2013"); doc.header["$INSUNITS"] = 4; ms = doc.modelspace()
        ms.add_lwpolyline([(0, 0), (10000, 0), (10000, 6000)], dxfattribs={"layer": "M-DUCT-SUP"})   # 16 m
        ms.add_line((12000, 0), (20000, 0), dxfattribs={"layer": "M-DUCT-SUP"})                     # 8 m
        ms.add_line((30000, 0), (34000, 0), dxfattribs={"layer": "M-DUCT-SUP"})                     # 4 m, no label
        ms.add_line((40000, 0), (45000, 0), dxfattribs={"layer": "M-DUCT-SUP"})                     # 5 m, two sizes nearby
        ms.add_text("800x500", dxfattribs={"layer": "M-DUCT-TXT", "insert": (5000, 300)})
        ms.add_mtext(r"{\fArial|b0;%%c400}", dxfattribs={"layer": "M-DUCT-TXT", "insert": (15000, 250)})
        ms.add_text("600x400", dxfattribs={"layer": "M-DUCT-TXT", "insert": (42000, 200)})
        ms.add_text("500x300", dxfattribs={"layer": "M-DUCT-TXT", "insert": (43000, -200)})
        ms.add_text("1000x600", dxfattribs={"layer": "M-DUCT-TXT", "insert": (90000, 90000)})          # orphan
        ms.add_text("GENERAL NOTE 2024", dxfattribs={"layer": "M-DUCT-TXT", "insert": (5000, 100)})    # not a size
        blk = doc.blocks.new("ELBOW_90"); blk.add_line((0, 0), (1, 1))
        for x in (10000, 20000): ms.add_blockref("ELBOW_90", (x, 0), dxfattribs={"layer": "M-DUCT-SUP"})
        doc.saveas(p("lbl.dxf"))
        write(p("m.csv"), MAP_HEAD + "M-DUCT-SUP,DCT-1,area,m2,developed_surface_area_calculated,text_labels,M-DUCT-TXT,500\n")
        rows = {r["item_id"]: r for r in duct_area.calculate(p("lbl.dxf"), p("m.csv"))}
        check("label 800x500 sizes the 16 m polyline: 16 × 2.6 = 41.6 m²", abs(float(rows["DCT-1@800x500"]["qty"]) - 41.6) < 1e-9, rows.keys())
        check("MTEXT with formatting and %%c400 sizes the 8 m branch as Ø400", abs(float(rows["DCT-1@Ø400"]["qty"]) - math.pi * 0.4 * 8) < 1e-6)
        check("label-sized rows carry text-label status", rows["DCT-1@800x500"]["status"].startswith("Calculated from text label"))
        uns = rows["DCT-1@UNSIZED"]
        check("unlabelled (4 m) and ambiguous (5 m) centerlines reported unsized, no quantity",
              uns["qty"] == "" and abs(float(uns["centerline_length_m"]) - 9) < 1e-9 and "different sizes" in uns["evidence"], uns)
        check("orphan size label disclosed", "not within range of any centerline" in rows["DCT-1@800x500"]["evidence"])
        check("text that is not a duct size is ignored", not any("2024" in k for k in rows))
        fit = rows["DCT-1@FIT:ELBOW_90"]
        check("fittings reported as their own row with count, pending without a table",
              fit["fitting_count"] == 2 and fit["qty"] == "" and fit["status"].startswith("Pending"), fit)

        write(p("m2.csv"), MAP_HEAD + "M-DUCT-SUP,DCT-1,area,m2,developed_surface_area_calculated,text_labels,M-DUCT-TXT,\n")
        r = duct_area.calculate(p("lbl.dxf"), p("m2.csv"))[0]
        check("text_labels without label_max_distance_mm is rejected, not defaulted", r["status"].startswith("Rejected") and r["qty"] == "", r)

        write(p("f.csv"), "block_name,size,area_m2_each,source,approval_status\nELBOW_90,*,1.25,Project fitting schedule rev A,approved\n")
        fit = {r["item_id"]: r for r in duct_area.calculate(p("lbl.dxf"), p("m.csv"), fittings_path=p("f.csv"))}["DCT-1@FIT:ELBOW_90"]
        check("approved fitting table: 2 × 1.25 = 2.5 m²", fit["qty"] == 2.5 and fit["status"].startswith("Calculated from approved fitting table"), fit)
        write(p("f2.csv"), "block_name,size,area_m2_each,source,approval_status\nELBOW_90,*,1.25,draft,pending\n")
        fit = {r["item_id"]: r for r in duct_area.calculate(p("lbl.dxf"), p("m.csv"), fittings_path=p("f2.csv"))}["DCT-1@FIT:ELBOW_90"]
        check("unapproved fitting row gives no quantity", fit["qty"] == "" and "not approved" in fit["status"], fit)

        # Tag-sized layer: size-specific fitting row wins over the * row.
        doc2 = ezdxf.new("R2013"); doc2.header["$INSUNITS"] = 4; m2 = doc2.modelspace()
        m2.add_line((0, 0), (10000, 0), dxfattribs={"layer": "D-800x500"})
        b2 = doc2.blocks.new("TEE"); b2.add_line((0, 0), (1, 1)); m2.add_blockref("TEE", (5000, 0), dxfattribs={"layer": "D-800x500"})
        doc2.saveas(p("tag.dxf"))
        write(p("mt.csv"), "layer,item_id,measure,unit,measurement_semantics\nD-800x500,DCT-9,area,m2,developed_surface_area_calculated\n")
        write(p("f3.csv"), "block_name,size,area_m2_each,source,approval_status\nTEE,*,9,generic,approved\nTEE,800x500,3.1,schedule rev B,approved\n")
        out = {r["item_id"]: r for r in duct_area.calculate(p("tag.dxf"), p("mt.csv"), fittings_path=p("f3.csv"))}
        check("size-specific fitting area (3.1) preferred over generic (*)", out["DCT-9@FIT:TEE"]["qty"] == 3.1, out["DCT-9@FIT:TEE"])
        check("straight duct unchanged by fitting rows (10 m × 2.6 = 26 m²)", abs(float(out["DCT-9"]["qty"]) - 26) < 1e-9)
        write(p("f4.csv"), "block_name,size,area_m2_each,source,approval_status\nTEE,800x500,3.1,a,approved\nTEE,800x500,3.3,b,approved\n")
        out = {r["item_id"]: r for r in duct_area.calculate(p("tag.dxf"), p("mt.csv"), fittings_path=p("f4.csv"))}
        check("ambiguous fitting rows give no quantity", out["DCT-9@FIT:TEE"]["qty"] == "" and "ambiguous" in out["DCT-9@FIT:TEE"]["status"])
        write(p("f5.csv"), "block_name,size,area_m2_each,source,approval_status\nTEE,800x500,-1,a,approved\n")
        try: duct_area.calculate(p("tag.dxf"), p("mt.csv"), fittings_path=p("f5.csv")); bad = False
        except ValueError: bad = True
        check("negative fitting area rejected", bad)

        # Text-label rows flow into the evidence-gated mass stage.
        rows = duct_area.calculate(p("lbl.dxf"), p("m.csv"))
        with open(p("area.csv"), "w", newline="", encoding="utf-8") as fh:
            cols = sorted({k for r in rows for k in r})
            w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(rows)
        write(p("spec.csv"), "item_id,standard,edition,material,material_grade,pressure_class_pa,construction_type,density_kg_m3,density_source,project_spec_ref,approval_status\n"
              "DCT-1@800x500,SMACNA HVAC DCS,TEST-ED,galvanized steel,G90,500,TDC,7850,test fixture,TEST-SPEC,approved\n")
        write(p("tab.csv"), "standard,edition,material,material_grade,pressure_class_pa,shape,construction_type,min_dimension_mm,max_dimension_mm,gauge,thickness_mm,reinforcement_type,reinforcement_spacing_mm,source_table,source_page,approval_status\n"
              "SMACNA HVAC DCS,TEST-ED,galvanized steel,G90,500,rectangular,TDC,751,1000,TEST,0.8,,,TEST TABLE,0,approved\n")
        mass = {r["item_id"]: r for r in duct_mass.calculate(p("area.csv"), p("spec.csv"), p("tab.csv"))}
        check("text-label row reaches mass stage: 41.6 × 0.0008 × 7850 = 261.248 kg",
              abs(float(mass["DCT-1@800x500"]["net_sheet_mass_kg"]) - 261.248) < 1e-3, mass["DCT-1@800x500"])
        check("unsized and fitting rows stay pending in the mass stage",
              mass["DCT-1@UNSIZED"]["net_sheet_mass_kg"] == "" and mass["DCT-1@FIT:ELBOW_90"]["net_sheet_mass_kg"] == "")

    # Preliminary commercial comparison.
    fields = "supplier,boq_ref,description,manufacturer_model,compliance,unit,qty,unit_rate,currency,tax_pct,freight,lead_time,validity,source,verification".split(",")
    lines = [["A", "P1", "pipe", "x", "Comply", "m", "100", "10", "SAR", "15", "50", "2w", "30d", "q1", "Pending"],
             ["B", "P1", "pipe", "y", "Comply", "m", "100", "9", "SAR", "15", "200", "2w", "30d", "q2", "Pending"],
             ["C", "P1", "pipe", "z", "Deviation", "m", "100", "5", "SAR", "15", "0", "2w", "30d", "q3", "Pending"],
             ["D", "P1", "pipe", "w", "Comply", "m", "100", "1", "SAR", "", "0", "2w", "30d", "q4", "Pending"]]
    with open(p("q.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(fields); w.writerows(lines)
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "build_workbook.py"), p("q.csv"), "-o", p("wb.xlsx")], capture_output=True, text=True)
    check("workbook builds", r.returncode == 0, r.stderr)
    import openpyxl
    ql = openpyxl.load_workbook(p("wb.xlsx"))["Quotation Lines"]
    hdr = [c.value for c in ql[1]]
    pe = {row[0]: row[hdr.index("preliminary_eligibility")] for row in ql.iter_rows(min_row=2, values_only=True)}
    check("preliminary gate: compliant priced offers pass; deviation and missing tax held",
          pe == {"A": "PRELIMINARY", "B": "PRELIMINARY", "C": "HOLD", "D": "HOLD"}, pe)
    check("existing columns keep their letters (estimated_delivered_cost still AL)", hdr[37] == "estimated_delivered_cost", hdr[36:40])
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "xlsx", "--outdir", p("rc"), p("wb.xlsx")], capture_output=True, timeout=180)
        cc = list(openpyxl.load_workbook(p("rc/wb.xlsx"), data_only=True)["Commercial Comparison"].iter_rows(min_row=2, values_only=True))
        flags = {row[1]: (row[8], row[10], row[11]) for row in cc if row and row[1]}
        check("preliminary LOWEST goes to A (1000 + 150 + 50 = 1200 < 1235), labelled not for award",
              flags["A"][1] == 1200 and "not for award" in (flags["A"][2] or "") and not flags["B"][2], flags)
        check("strict LOWEST flag is unchanged (no offer passes the evidence gates)", not any(v[0] for v in flags.values()), flags)
    else:
        print("SKIP LibreOffice recalculation of preliminary flag (soffice not installed)")

    # Packaging
    req = open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8").read()
    check("requirements.txt lists the runtime dependencies", all(k in req for k in ("openpyxl", "ezdxf", "ifcopenshell")), req)

print(f"RESULT: {len(passed)}/{len(passed)} v1.11.0 feature checks passed")
