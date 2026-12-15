import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from ocr_engine import OCRJob, rapidocr_model_files


class OCRJobTests(unittest.TestCase):
    def make_job(self, root, engine="rapidocr"):
        source = Path(root) / "sample.pdf"
        source.touch()
        output = Path(root) / "out"
        job = OCRJob(source, output, dpi=300, profile="fast", engine=engine)
        job.lang = "ro" if engine == "rapidocr" else "ron"
        job.pages.mkdir(parents=True, exist_ok=True)
        return job

    def test_rapidocr_model_set_is_found_locally(self):
        with tempfile.TemporaryDirectory() as root:
            model_dir = Path(root) / "rapidocr_models"
            model_dir.mkdir()
            names = (
                "PP-OCRv6_det_tiny.onnx",
                "PP-OCRv6_rec_tiny.onnx",
                "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
            )
            for name in names:
                (model_dir / name).write_bytes(b"onnx")
            found_root, paths = rapidocr_model_files("fast", roots=[model_dir])
            self.assertEqual(found_root, model_dir)
            self.assertEqual(tuple(path.name for path in paths), names)

    def test_rapidocr_missing_models_fail_closed_for_offline_mode(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(RuntimeError, "evita descărcarea"):
                rapidocr_model_files("best", roots=[Path(root)])

    def test_valid_checkpoint_is_reused(self):
        with tempfile.TemporaryDirectory() as root:
            job = self.make_job(root)
            job.save_page(1, "Școală în România", [
                {"text": "Școală", "x": 10, "y": 10, "w": 80, "h": 20}
            ], (1200, 1600))
            saved = job.read_page(1)
            self.assertIsNotNone(saved)
            self.assertEqual(saved["text"], "Școală în România")
            self.assertEqual(saved["engine"], "rapidocr")

    def test_failed_checkpoint_is_removed_and_retried(self):
        with tempfile.TemporaryDirectory() as root:
            job = self.make_job(root)
            job.save_page(2, "", [], (0, 0))
            self.assertIsNone(job.read_page(2))
            self.assertFalse(job.page_json(2).exists())

    def test_checkpoint_from_different_engine_is_invalidated(self):
        with tempfile.TemporaryDirectory() as root:
            job = self.make_job(root, engine="tesseract")
            job.save_page(1, "Test", [], (100, 100))
            job.engine = "rapidocr"
            job.lang = "ro"
            self.assertIsNone(job.read_page(1))
            self.assertFalse(job.page_json(1).exists())

    def test_checkpoint_is_invalidated_when_source_file_changes(self):
        with tempfile.TemporaryDirectory() as root:
            job = self.make_job(root)
            job.save_page(1, "Text vechi", [], (100, 100))
            source = job.source
            source.write_bytes(b"PDF modificat cu alta dimensiune")
            changed_job = OCRJob(
                source, job.output_dir, dpi=300, profile="fast", engine="rapidocr"
            )
            changed_job.lang = "ro"
            self.assertIsNone(changed_job.read_page(1))

    def test_txt_export_writes_real_newlines(self):
        with tempfile.TemporaryDirectory() as root:
            job = self.make_job(root)
            job.save_page(1, "Prima pagină", [], (100, 100))
            job.save_page(2, "A doua pagină", [], (100, 100))
            txt_path, docx_path = job.export_text(2, write_txt=True, write_docx=False)
            content = txt_path.read_text(encoding="utf-8")
            self.assertIn("\n===== PAGINA 1 =====\n", content)
            self.assertIn("\n===== PAGINA 2 =====\n", content)
            self.assertNotIn(r"\n===== PAGINA", content)
            self.assertIsNone(docx_path)

    def test_native_pdf_text_is_extracted_without_ocr(self):
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "native.pdf"
            pdf = __import__("fitz").open()
            page = pdf.new_page()
            page.insert_text((72, 72), "Școală în România — document selectabil", fontname="F0", fontfile="C:/Windows/Fonts/arial.ttf")
            pdf.save(source)
            pdf.close()
            job = OCRJob(source, Path(root) / "out", dpi=150, engine="rapidocr", source_mode="auto")
            doc = __import__("fitz").open(source)
            try:
                text, words, size = job.extract_native_text(doc[0])
            finally:
                doc.close()
            self.assertIn("Școală", text)
            self.assertIn("România", text)
            self.assertGreater(len(words), 3)
            self.assertGreater(size[0], 0)

    def test_native_pdf_does_not_initialize_ocr_engine(self):
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "native.pdf"
            pdf = __import__("fitz").open()
            page = pdf.new_page()
            page.insert_text((72, 72), "Text selectabil din document PDF")
            pdf.save(source)
            pdf.close()
            job = OCRJob(
                source, Path(root) / "out", engine="rapidocr", source_mode="auto",
                exports={"pdf": False, "docx": False, "txt": False, "report": False},
            )
            def unexpected_setup():
                raise AssertionError("OCR engine should not start for native text")
            job.setup = unexpected_setup
            job.run()
            saved = job.read_page(1)
            self.assertEqual(saved["origin"], "native")
            self.assertIn("selectabil", saved["text"])

    def test_extract_only_mode_is_part_of_checkpoint_identity(self):
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "sample.pdf"
            source.touch()
            job = OCRJob(source, Path(root) / "out", engine="rapidocr", source_mode="auto")
            job.pages.mkdir(parents=True, exist_ok=True)
            job.save_page(1, "Text selectabil", [], (100, 100), origin="native")
            extract_job = OCRJob(source, Path(root) / "out", engine="rapidocr", source_mode="extract")
            self.assertIsNone(extract_job.read_page(1))

    def test_rapidocr_result_is_converted_to_searchable_regions(self):
        with tempfile.TemporaryDirectory() as root:
            job = self.make_job(root)
            job.rapid_engine = lambda image: SimpleNamespace(
                boxes=[[[10, 10], [110, 10], [110, 40], [10, 40]]],
                txts=["Bună ziua!"],
                scores=[0.98],
            )
            text, regions, size = job.ocr(Image.new("RGB", (200, 100), "white"))
            self.assertEqual(text, "Bună ziua!")
            self.assertEqual(size, (200, 100))
            self.assertEqual(len(regions), 1)
            self.assertEqual(regions[0]["text"], "Bună ziua!")
            self.assertEqual(regions[0]["confidence"], 0.98)


if __name__ == "__main__":
    unittest.main()
