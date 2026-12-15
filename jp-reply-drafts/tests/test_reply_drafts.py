import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from reply_drafts import main, make_draft, read_drafts

ROOT = Path(__file__).resolve().parents[1]
BASE = {"product": "AX-12", "quantity": "30", "due": "2027-01-20",
        "status": "draft_ready", "missing": ""}


class ReplyDraftTests(unittest.TestCase):
    def draft(self, **changes):
        return make_draft({**BASE, **changes}, 2)

    def test_buyer_terms_are_not_promises(self):
        draft = read_drafts(ROOT / "examples" / "fictional.csv")[0]
        self.assertEqual(draft["route"], "acknowledge")
        self.assertIn("価格・在庫・納期は確認のうえ", draft["body"])
        for fragment in ("1,800", "2027-01-20", "AX-12", "納品可能", "円で承り"):
            self.assertNotIn(fragment, draft["body"])

    def test_only_quantity_is_requested(self):
        draft = self.draft(quantity="", status="review", missing="quantity")
        self.assertEqual(draft["reason_codes"], ["needs_quantity"])
        self.assertIn("ご希望の数量をお知らせ", draft["body"])
        self.assertNotIn("納期", draft["body"])

    def test_conflicting_counts_are_never_chosen(self):
        draft = self.draft(quantity="30/50", status="review")
        self.assertEqual(draft["route"], "manual_review")
        self.assertIsNone(draft["body"])

    def test_explicit_unit_conflict_is_review_only(self):
        draft = self.draft(quantity_unit="箱", quantity_unit_alternative="個")
        self.assertIn("conflicting_quantity_units", draft["reason_codes"])
        self.assertIn("ご希望の単位をご確認", draft["review_note"])
        self.assertIsNone(draft["body"])

    def test_legacy_number_does_not_get_an_invented_unit(self):
        self.assertIsNone(self.draft()["quantity_unit"])
        self.assertNotIn("30個", self.draft()["body"])

    def test_inline_and_column_units_are_compared(self):
        self.assertEqual(self.draft(quantity="３０箱")["quantity_unit"], "箱")
        self.assertEqual(self.draft(quantity="30箱", quantity_unit="個")["route"], "manual_review")

    def test_unrecognized_status_is_review_only(self):
        self.assertIsNone(self.draft(status="approved")["body"])
        self.assertIsNone(self.draft(status="review")["body"])

    def test_empty_and_nonpositive_quantity(self):
        self.assertEqual(self.draft(quantity="")["route"], "clarify")
        self.assertEqual(self.draft(quantity="0")["route"], "manual_review")
        self.assertEqual(self.draft(quantity="-4")["route"], "manual_review")

    def test_real_day_one_export_shape(self):
        drafts = read_drafts(ROOT / "examples" / "day1-export.csv")
        self.assertEqual([d["route"] for d in drafts], ["acknowledge", "clarify", "clarify"])
        self.assertEqual(drafts[1]["reason_codes"], ["needs_quantity", "needs_due"])
        self.assertEqual(drafts[2]["reason_codes"], ["needs_quantity"])
        self.assertTrue(all(d["approval_required"] for d in drafts))
        self.assertTrue(all(d["quantity_unit"] is None for d in drafts))

    def test_csv_shape_failure_produces_no_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            incoming, outgoing = path / "broken.csv", path / "drafts.json"
            for text in ("product,quantity,due,status,missing\nAX-12,30\n",
                         "product,product,quantity,due,status,missing\n"):
                incoming.write_text(text, encoding="utf-8")
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(main([str(incoming), str(outgoing)]), 2)
                self.assertFalse(outgoing.exists())

    def test_cli_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "drafts.json"
            args = [str(ROOT / "examples" / "fictional.csv"), str(output)]
            self.assertEqual(main(args), 0)
            original = output.read_bytes()
            self.assertEqual(len(json.loads(original)), 4)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 2)
            self.assertEqual(output.read_bytes(), original)
