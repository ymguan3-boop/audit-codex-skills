import tempfile
import unittest
from pathlib import Path
from report_checks import amount, check, manifest

class ReportChecksTest(unittest.TestCase):
    def test_unit_and_blank(self):
        self.assertEqual(amount("1,234.5", "千元"), 1234500)
        self.assertIsNone(amount("", "元"))
        self.assertEqual(amount("0", "元"), 0)
    def test_fraction_invalid(self):
        with self.assertRaises(ValueError):
            amount("0.1", "元")
    def test_rate_and_sum(self):
        x = check("千元", "10", "20", "20", "16", "25")
        self.assertEqual(x["available_ntd"], 30000)
        self.assertEqual(x["execution_rate_percent"], "80.00")
        self.assertFalse(x["under_80_percent"])
    def test_zero_allocation_and_unknown(self):
        x = check("元", None, "100", "0", "0")
        self.assertIsNone(x["available_ntd"])
        self.assertIsNone(x["execution_rate_percent"])
    def test_over_100_and_validation(self):
        x = check("元", "0", "200", "100", "120", "90")
        self.assertEqual(x["execution_rate_percent"], "120.00")
        self.assertTrue(x["allocation_exceeds_arranged"])
    def test_manifest_incremental_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "z.pdf").write_bytes(b"synthetic")
            first = manifest(p)[0]
            (p / "a.pdf").write_bytes(b"new")
            self.assertEqual(first, next(x for x in manifest(p) if x["relative_path"] == "z.pdf"))
            (p / "OCR-temporary").mkdir()
            (p / "OCR-temporary" / "page.png").write_bytes(b"derived")
            self.assertEqual(len(manifest(p)), 2)
if __name__ == "__main__":
    unittest.main()
