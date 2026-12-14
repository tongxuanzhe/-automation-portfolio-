import csv
import json
import tempfile
import unittest
from pathlib import Path
from inquiry import batch, extract, spreadsheet_cell

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class InquiryTests(unittest.TestCase):
    def test_fullwidth_japanese(self):
        r = extract((EXAMPLES / "01-complete.eml").read_bytes())
        self.assertEqual((r["quantity"], r["status"]), ("120", "draft_ready"))

    def test_missing_fields(self):
        r = extract((EXAMPLES / "02-missing.eml").read_bytes())
        self.assertEqual(r["missing"], ["quantity", "due"])

    def test_conflict_not_guessed(self):
        r = extract((EXAMPLES / "03-conflict.eml").read_bytes())
        self.assertEqual(r["quantity"], "")
        self.assertEqual(r["status"], "review")

    def test_html_is_not_interpreted(self):
        r = extract(b"Content-Type: text/html\nFrom: x@example.test\n\n<p>hello</p>")
        self.assertEqual(r["missing"], ["product", "quantity", "due"])

    def test_formula_escaped(self):
        for value in ["=1+1", " +1", "@SUM(1)", "\tfoo"]:
            self.assertTrue(spreadsheet_cell(value).startswith("'"))
        self.assertEqual(spreadsheet_cell("120"), "120")

    def test_batch_dedup_and_draft(self):
        with tempfile.TemporaryDirectory() as p:
            root = Path(p)
            for name in ("a.eml", "b.eml"):
                (root / name).write_bytes((EXAMPLES / "02-missing.eml").read_bytes())
            rows = batch(root, root / "output")
            self.assertEqual(len(rows), 1)
            out = root / "output"
            payload = json.loads((out / rows[0]["draft"]).read_text(encoding="utf-8"))
            self.assertFalse(payload["sent"])
            self.assertTrue(payload["review_required"])
            self.assertIn("数量・ご希望の納期", payload["body"])
            with (out / "inquiries.csv").open(encoding="utf-8-sig") as f:
                self.assertEqual(list(csv.DictReader(f))[0]["status"], "review")


if __name__ == "__main__":
    unittest.main()
