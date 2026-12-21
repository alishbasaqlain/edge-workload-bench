import json
from pathlib import Path
import unittest

from edgebench.ocr_view import render

ROOT = Path(__file__).resolve().parents[1]


class Viewer(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/ocr-study.json").read_text(encoding="utf-8"))

    def test_published_viewer_is_current(self):
        html = render(self.data)
        self.assertEqual(html, (ROOT / "docs/index.html").read_text(encoding="utf-8"))

    def test_rescore_and_escape_transcripts(self):
        row = self.data["groups"][1]["rows"][0]
        row["transcript"] = "</script><p>plain text</p>"
        html = render(self.data)
        self.assertNotIn(row["transcript"], html)
        payload = json.loads(html.split('id="study">')[1].split("</script>")[0])
        self.assertEqual(payload["groups"][1]["summary"]["exact_totals"], 23)

    def test_wrong_corpus(self):
        self.data["seed"] += 1
        with self.assertRaises(ValueError):
            render(self.data)

    def test_reordered_transcripts(self):
        self.data["groups"][0]["rows"].reverse()
        with self.assertRaises(ValueError):
            render(self.data)
