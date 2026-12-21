"""Compare OCR at three text sizes on the same 24 synthetic orders."""
import argparse
import platform
import statistics
import subprocess
import tempfile
from pathlib import Path

from .adapters import normalize, ocr_configuration, read_order, similarity
from .core import corpus, fingerprint
from .runner import write_json


def missed_fields(expected: str, actual: str) -> list[str]:
    """Require one matching labelled line per field, including punctuation."""
    observed = {}
    for line in actual.splitlines():
        key, separator, value = line.partition(":")
        if separator:
            observed.setdefault(normalize(key), []).append(normalize(value))
    errors = []
    for line in expected.splitlines():
        key, separator, value = line.partition(":")
        if separator and observed.get(normalize(key)) != [normalize(value)]:
            errors.append(key)
    return errors


def score(expected: str, actual: str) -> dict:
    return {
        "similarity": similarity(expected, actual),
        "exact": normalize(expected) == normalize(actual),
        "missed_fields": missed_fields(expected, actual),
    }


def summarize(rows: list[dict]) -> dict:
    return {
        "orders": len(rows),
        "mean_similarity": statistics.mean(row["similarity"] for row in rows),
        "exact_orders": sum(row["exact"] for row in rows),
        "exact_totals": sum("Total cents" not in row["missed_fields"] for row in rows),
        "exact_references": sum("Reference" not in row["missed_fields"] for row in rows),
    }


def study() -> dict:
    orders = corpus(24, 42)
    conf = ocr_configuration()
    # The benchmark adapter normally uses one size. Record the varying size per group.
    conf["image_protocol"] = "pillow-default-900x320-spacing8"
    groups = []
    with tempfile.TemporaryDirectory() as tmp:
        for size in (16, 24, 32):
            rows = []
            for order in orders:
                actual = read_order(order, conf, Path(tmp) / "input.png", size)
                rows.append({"ref": order.ref, "transcript": actual,
                             **score(order.render(), actual)})
            groups.append({"font_px": size, "summary": summarize(rows), "rows": rows})
    return {"seed": 42, "corpus_sha256": fingerprint(orders), "backend": conf,
            "python": platform.python_version(), "os": platform.system(), "groups": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/ocr-study.json"))
    args = parser.parse_args()
    try:
        result = study()
        write_json(args.output, result)
    except (OSError, ImportError, RuntimeError, subprocess.SubprocessError, ValueError) as exc:
        parser.error(str(exc))
    for group in result["groups"]:
        print(group["font_px"], "px", group["summary"])
    print("Transcripts saved to", args.output)


if __name__ == "__main__":
    main()
