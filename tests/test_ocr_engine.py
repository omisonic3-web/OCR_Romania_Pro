import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from ocr_engine import OCRJob


class OCRJobTests(unittest.TestCase):
    def make_job(self, root, engine="rapidocr"):
        source = Path(root) / "sample.pdf"
        source.touch()
        output = Path(root) / "out"
        job = OCRJob(source, output, dpi=300, profile="fast", engine=engine)
        job.lang = "ro" if engine == "rapidocr" else "ron"
        job.pages.mkdir(parents=True, exist_ok=True)
        return job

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
