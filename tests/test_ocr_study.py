import json
import unittest
from pathlib import Path
from unittest.mock import patch

from edgebench.core import corpus, fingerprint
from edgebench.ocr_study import score, study, summarize


class OrderScoring(unittest.TestCase):
    def setUp(self):
        self.text = corpus(1, 42)[0].render()

    def test_one_digit_changes_a_bill(self):
        edited = self.text.replace("Total cents: ", "Total cents: 9")
        result = score(self.text, edited)
        self.assertGreater(result["similarity"], 0.99)
        self.assertFalse(result["exact"])
        self.assertEqual(result["missed_fields"], ["Total cents"])

    def test_normalize_case_and_spacing_only(self):
        edited = self.text.upper().replace(" ", "   ")
        self.assertEqual(score(self.text, edited),
                         {"exact": True, "missed_fields": [], "similarity": 1.0})

    def test_duplicate_or_missing_label(self):
        line = self.text.splitlines()[1]
        for changed in (self.text + line, self.text.replace(line, "")):
            self.assertEqual(score(self.text, changed)["missed_fields"], ["Reference"])

    def test_unrelated_header_is_not_a_field_error(self):
        result = score(self.text, self.text.replace("ORDER", "0RDER"))
        self.assertFalse(result["exact"])
        self.assertEqual(result["missed_fields"], [])

    def test_same_documents_at_every_size(self):
        with patch("edgebench.ocr_study.ocr_configuration", return_value={}), \
             patch("edgebench.ocr_study.read_order", side_effect=lambda r, c, p, s: r.render()):
            groups = study()["groups"]
        self.assertEqual([g["font_px"] for g in groups], [16, 24, 32])
        for group in groups:
            self.assertEqual(group["summary"]["exact_orders"], 24)
            self.assertEqual(groups[0]["rows"], group["rows"])


class PublishedResults(unittest.TestCase):
    def test_recompute_every_transcript_without_tesseract(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "ocr-study.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        expected = corpus(24, report["seed"])
        self.assertEqual(fingerprint(expected), report["corpus_sha256"])
        self.assertEqual([g["font_px"] for g in report["groups"]], [16, 24, 32])
        for group in report["groups"]:
            scores = []
            for order, row in zip(expected, group["rows"], strict=True):
                self.assertEqual(order.ref, row["ref"])
                result = score(order.render(), row["transcript"])
                self.assertAlmostEqual(result["similarity"], row["similarity"])
                self.assertEqual(result["exact"], row["exact"])
                self.assertEqual(result["missed_fields"], row["missed_fields"])
                scores.append(result)
            for metric, value in summarize(scores).items():
                self.assertAlmostEqual(value, group["summary"][metric])
