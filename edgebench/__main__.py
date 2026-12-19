from __future__ import annotations
import argparse
from pathlib import Path
from .runner import PROFILES, run, write_json

def main() -> int:
    parser = argparse.ArgumentParser(description="Edge Workload Bench")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="run synthetic local workloads")
    p.add_argument("--profile", choices=PROFILES, default="smoke")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--repeats", type=int, choices=range(1, 11), default=3)
    p.add_argument("--ocr", action="store_true", help="run installed Tesseract + Pillow OCR")
    p.add_argument("--model", help="exact installed Ollama model tag; never pulls")
    p.add_argument("--output", type=Path, default=Path("results/run.json"))
    args = parser.parse_args()
    try:
        report = run(args.profile, args.seed, args.repeats, ocr=args.ocr, model=args.model)
        write_json(args.output, report)
    except (ValueError, OSError) as e:
        parser.error(type(e).__name__)
    for w in report["workloads"]:
        print(f"{w['name']:15} {w['status']:10} {w.get('median_wall_s')} s")
    print(f"Report: {args.output}")
    return int(any(w["status"] == "failed" for w in report["workloads"]))

if __name__ == "__main__":
    raise SystemExit(main())
