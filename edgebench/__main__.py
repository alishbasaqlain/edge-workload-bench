from __future__ import annotations
import argparse
from pathlib import Path
from .runner import PROFILES, run, write_json
from .reporting import compare, load_report, render_html, format_accuracy
from .meter import record_meter

def main() -> int:
    parser = argparse.ArgumentParser(description="Edge Workload Bench")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="run synthetic local workloads")
    p.add_argument("--profile", choices=PROFILES, default="smoke")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--repeats", type=int, choices=range(1, 11), default=3)
    p.add_argument("--ocr", action="store_true", help="run installed Tesseract + Pillow OCR")
    p.add_argument("--model", help="exact installed Ollama model tag; never pulls")
    p.add_argument("--label", default="unlabelled environment", help="non-sensitive label for this device/run")
    p.add_argument("--power-mode", default="unknown", choices=["unknown","battery","plugged-balanced","plugged-performance"])
    p.add_argument("--output", type=Path, default=Path("results/run.json"))
    h = sub.add_parser("report", help="render offline HTML from a run")
    h.add_argument("input", type=Path)
    h.add_argument("--output", type=Path, default=Path("results/report.html"))
    c = sub.add_parser("compare", help="compare matching run configs")
    c.add_argument("baseline", type=Path)
    c.add_argument("candidate", type=Path)
    c.add_argument("--output", type=Path, default=Path("results/comparison.json"))
    m=sub.add_parser("record-meter",help="annotate report with independent external wall-meter readings")
    m.add_argument("input",type=Path)
    m.add_argument("--initial-wh",type=float,required=True)
    m.add_argument("--final-wh",type=float,required=True)
    m.add_argument("--instrument",required=True)
    m.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    if args.command != "run":
        try:
            if args.command=="report":
                data=render_html(load_report(args.input))
                args.output.parent.mkdir(parents=True,exist_ok=True)
                args.output.write_text(data,encoding="utf-8")
            elif args.command=="record-meter":
                write_json(args.output,record_meter(load_report(args.input),args.initial_wh,args.final_wh,args.instrument))
            else:
                result=compare(load_report(args.baseline),load_report(args.candidate))
                write_json(args.output,result)
                for w in result["metrics"]:
                    print(w["name"],w["status"],w["speedup"],
                          format_accuracy(w["baseline_accuracy"]),format_accuracy(w["candidate_accuracy"]))
            print(f"Report: {args.output}")
            return 0
        except (ValueError,KeyError,TypeError,OSError) as e:
            parser.error(str(e))

    try:
        report = run(args.profile, args.seed, args.repeats, ocr=args.ocr, model=args.model)
        report["environment_label"]=args.label[:120]
        report["power_mode"]=args.power_mode
        write_json(args.output, report)
    except (ValueError, OSError) as e:
        parser.error(type(e).__name__)
    for w in report["workloads"]:
        print(f"{w['name']:15} {w['status']:10} {w.get('median_wall_s')} s")
    print(f"Report: {args.output}")
    return int(any(w["status"] == "failed" for w in report["workloads"]))

if __name__ == "__main__":
    raise SystemExit(main())
