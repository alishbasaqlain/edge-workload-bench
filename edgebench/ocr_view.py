"""Export an OCR study as a browser report with the expected text alongside it."""
import argparse
import json
from pathlib import Path

from .core import corpus, fingerprint
from .ocr_study import score, summarize


def render(report: dict) -> str:
    expected = corpus(24, report["seed"])
    if fingerprint(expected) != report["corpus_sha256"]:
        raise ValueError("Expected orders do not match the study")
    if [g["font_px"] for g in report["groups"]] != [16, 24, 32]:
        raise ValueError("Expected the three study sizes")
    data = {"source": [r.render() for r in expected], "groups": []}
    for group in report["groups"]:
        rows = []
        for order, saved in zip(expected, group["rows"], strict=True):
            if order.ref != saved["ref"]:
                raise ValueError("Mismatched order sequence")
            actual = saved["transcript"]
            rows.append({"ref": order.ref, "text": actual, **score(order.render(), actual)})
        data["groups"].append({"size": group["font_px"], "summary": summarize(rows), "rows": rows})
    template = Path(__file__).with_name("ocr_view.html").read_text(encoding="utf-8")
    content = json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    return template.replace("<!-- STUDY -->", content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results/ocr-view.html"))
    args = parser.parse_args()
    try:
        html = render(json.loads(args.study.read_text(encoding="utf-8")))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(html, encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
