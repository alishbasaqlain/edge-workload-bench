"""Offline report and conservative comparison (no ranking on incompatible runs)."""
from __future__ import annotations
import html
import json
import math
from pathlib import Path

def load_report(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        report=json.load(f)
    if not isinstance(report,dict) or report.get("schema_version")!=1 or not isinstance(report.get("workloads"),list):
        raise ValueError("unsupported report schema")
    names=[w.get("name") for w in report["workloads"]]
    if len(names)!=len(set(names)) or not all(isinstance(n,str) for n in names):
        raise ValueError("duplicate or invalid workload")
    return report

def accuracy(w: dict) -> tuple[int,int] | None:
    details=[s.get("details",{}) for s in w.get("samples",[])]
    if not details or any(type(d.get("correct")) is not int or type(d.get("expected")) is not int
                          or not 0<=d["correct"]<=d["expected"] or d["expected"]<=0 for d in details):
        return None
    return sum(d["correct"] for d in details),sum(d["expected"] for d in details)

def positive(v) -> bool:
    return type(v) in (float,int) and math.isfinite(v) and v>0

def compare(base: dict, candidate: dict) -> dict:
    issues=[]
    for field in ("schema_version","benchmark_version","workload_version","source_revision","config"):
        if base.get(field)!=candidate.get(field):
            issues.append(field)
    if base.get("system",{}).get("python")!=candidate.get("system",{}).get("python"):
        issues.append("python")
    if base.get("power_mode","unknown")!=candidate.get("power_mode","unknown"):
        issues.append("power_mode")
    if issues:
        raise ValueError("incompatible run: "+", ".join(issues))
    a={w["name"]:w for w in base["workloads"]}
    b={w["name"]:w for w in candidate["workloads"]}
    metrics=[]
    for name in sorted(a.keys()|b.keys()):
        left,right=a.get(name,{}),b.get(name,{})
        row={"name":name,"baseline_accuracy":accuracy(left),"candidate_accuracy":accuracy(right),
             "speedup":None}
        if left.get("status")!="measured" or right.get("status")!="measured":
            row["status"]="not comparable: unavailable or failed"
        elif left.get("backend")!=right.get("backend") or left.get("units")!=right.get("units"):
            row["status"]="not comparable: different backend or workload size"
        elif not positive(left.get("median_wall_s")) or not positive(right.get("median_wall_s")):
            row["status"]="not comparable: invalid timing"
        elif row["baseline_accuracy"] is None or row["candidate_accuracy"] is None:
            row["status"]="not comparable: correctness unavailable"
        else:
            row["status"]="comparable; accuracy must be considered"
            row["speedup"]=left["median_wall_s"]/right["median_wall_s"]
        metrics.append(row)
    return {"baseline_label":base.get("environment_label","unlabelled"),"candidate_label":candidate.get("environment_label","unlabelled"),
            "metrics":metrics,"note":"Speedup is a workload timing ratio, not an overall hardware score."}

def format_accuracy(value):
    return "—" if value is None else f"{value[0]}/{value[1]}"

def display_number(value,digits=3):
    return f"{value:.{digits}f}" if positive(value) else "—"

def render_html(report: dict) -> str:
    esc=lambda v:html.escape(str(v),quote=True)
    label=esc(report.get("environment_label","unlabelled environment"))
    cfg=report["config"]; sys=report["system"]
    rows=[]
    for w in report["workloads"]:
        timing=display_number(w.get("median_wall_s"),4)
        rate=display_number(w.get("median_units_per_s"),1)
        acc=format_accuracy(accuracy(w))
        state=w.get("status","unknown")
        scope=w.get("scope",w.get("reason",""))
        rss=max((s.get("sampled_parent_peak_rss_bytes") or 0 for s in w.get("samples",[])),default=0)
        details=w.get("backend")
        if details:
            scope+=f" / {json.dumps(details,sort_keys=True)}"
        rows.append(f'<tr><td><strong>{esc(w["name"])}</strong><small>{esc(scope)}</small></td><td><span class="state">{esc(state)}</span></td><td>{timing}</td><td>{rate}</td><td>{acc}</td><td>{rss/1048576:.1f} MiB</td></tr>' if rss else f'<tr><td><strong>{esc(w["name"])}</strong><small>{esc(scope)}</small></td><td><span class="state">{esc(state)}</span></td><td>{timing}</td><td>{rate}</td><td>{acc}</td><td>—</td></tr>')
    body="".join(rows)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Edge Workload Bench — Run report</title>
<style>
:root{{color-scheme:light;--ink:#192b38;--muted:#506675;--rule:#c8d4da;--accent:#17666b;--paper:#f4f7f8}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1120px;margin:auto;padding:56px 26px 70px}}header{{border-top:5px solid var(--accent);padding:26px 0 18px}}
h1{{font-size:clamp(30px,5vw,52px);letter-spacing:-.04em;line-height:1.05;margin:0 0 12px}}h2{{font-size:22px;margin:28px 0 12px}}
p{{margin:6px 0 12px}}.context{{color:var(--muted)}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));border:1px solid var(--rule);background:white}}
.grid div{{padding:16px;border-right:1px solid var(--rule)}}.grid b{{display:block;font-size:21px}}small{{display:block;color:var(--muted);font-size:12px;overflow-wrap:anywhere}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;background:white;min-width:690px}}th,td{{padding:13px;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top;font-variant-numeric:tabular-nums}}
th{{background:#e4eef0;font-size:13px}}td:first-child{{width:36%}}.state{{font-size:13px;font-weight:600;color:var(--accent)}}footer{{color:var(--muted);border-top:1px solid var(--rule);margin-top:30px;padding-top:14px;font-size:14px}}code{{overflow-wrap:anywhere}}
</style></head><body><main>
<header><p class="context">EDGE WORKLOAD BENCH / RUN REPORT</p><h1>{label}</h1><p class="context">{esc(report.get("created_at",""))} · synthetic workload protocol {esc(report.get("workload_version"))}</p></header>
<div class="grid"><div><small>Profile</small><b>{esc(cfg.get("profile"))}</b></div><div><small>Records</small><b>{esc(cfg.get("records"))}</b></div><div><small>Repeats</small><b>{esc(cfg.get("repeats"))}</b></div><div><small>Runtime</small><b>Python {esc(sys.get("python"))}</b></div></div>
<h2>Measured workloads</h2><div class="scroll"><table><thead><tr><th>Workload / scope</th><th>Status</th><th>Median s</th><th>Units/s</th><th>Exact checks</th><th>Sampled parent RSS</th></tr></thead><tbody>{body}</tbody></table></div>
<h2>Measurement context</h2><p>{esc(sys.get("os"))} · {esc(sys.get("architecture"))} · logical CPUs: {esc(sys.get("logical_cpus"))}. Energy: {esc(str(sys["energy_j"])+" J ("+str(sys.get("energy_scope"))+")" if sys.get("energy_j") is not None else sys.get("energy_reason","not measured"))}.</p>
<p>Corpus SHA-256: <code>{esc(cfg.get("corpus_sha256"))}</code></p><footer>Correctness is aggregated over measured repeats. OCR exactness and LLM quality are distinct from speed. Missing telemetry is not estimated. Synthetic workers and compile tests do not represent full Docker stacks or LLM agents. This report is not an overall hardware ranking.</footer></main></body></html>"""
