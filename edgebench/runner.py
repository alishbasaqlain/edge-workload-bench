"""Repeatable measurements, atomic reports and honest scope labels."""
from __future__ import annotations

import json
import os
import platform
import statistics
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from . import VERSION, WORKLOAD_VERSION
from .core import corpus, fingerprint, document_workload, workflow, developer_mix
from .resources import SampleResources, context
from . import adapters

def source_revision() -> str | None:
    try:
        value=subprocess.run(["git","-C",str(Path(__file__).resolve().parent.parent),"rev-parse","HEAD"],
                             capture_output=True,text=True,timeout=3,check=True).stdout.strip()
        return value if len(value) in (40,64) and all(c in "0123456789abcdef" for c in value) else None
    except (OSError,subprocess.SubprocessError):
        return None

PROFILES = {"smoke": (24, 2), "standard": (250, 4), "extended": (1000, 8)}

def measure(name: str, scope: str, units: int, repeats: int, task: Callable[[], dict]) -> dict:
    samples = []
    for _ in range(repeats):
        start, cpu = time.perf_counter(), time.process_time()
        with SampleResources() as resources:
            try:
                details = task()
                valid = details.get("valid") is True
            except Exception as exc:
                # Do not serialize exception contents or paths.
                details, valid = {"error_type": type(exc).__name__}, False
        wall = time.perf_counter() - start
        samples.append({"wall_s": wall, "coordinator_cpu_s": time.process_time()-cpu,
                        "units_per_s": units / wall if wall > 0 and valid else None,
                        "valid": valid, "details": details, **resources.report()})
    success = all(s["valid"] for s in samples)
    return {"name": name, "scope": scope, "status": "measured" if success else "failed",
            "units": units, "samples": samples,
            "median_wall_s": statistics.median(s["wall_s"] for s in samples) if success else None,
            "median_units_per_s": statistics.median(s["units_per_s"] for s in samples) if success else None}

def run(profile: str, seed: int, repeats: int, *, ocr: bool = False, model: str | None = None) -> dict:
    if profile not in PROFILES or not 1 <= repeats <= 10 or not 0 <= seed <= 2**32-1:
        raise ValueError("invalid profile, repeat count or seed")
    count, workers = PROFILES[profile]
    rows = corpus(count, seed)
    report = {"schema_version": 1, "benchmark_version": VERSION,
            "workload_version": WORKLOAD_VERSION, "source_revision":source_revision(),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "config": {"profile": profile, "seed": seed, "repeats": repeats,
                       "records": count, "workers": workers, "corpus_sha256": fingerprint(rows)},
            "system": {"os": platform.system(), "architecture": platform.machine(),
                       "python": platform.python_version(), "logical_cpus": os.cpu_count(),
                       "cpu_identifier": platform.processor() or None,
                       "energy_j": None, "energy_reason": "not instrumented", **context()},
            "workloads": [
                measure("documents", "synthetic text parsing and file I/O", count, repeats, lambda: document_workload(rows)),
                measure("workflow", "deterministic concurrent workers and SQLite; not LLM agents", count, repeats, lambda: workflow(rows, workers)),
                measure("developer_mix", "synthetic Python compile/check plus concurrent workflow; not Docker", count, repeats, lambda: developer_mix(rows, workers)),
            ]}
    for name, requested, setup, task, limit in [
        ("ocr", ocr, adapters.ocr_configuration, adapters.ocr_workload, {"smoke":2,"standard":8,"extended":12}[profile]),
        ("local_model", model is not None, lambda: adapters.model_configuration(model), adapters.model_workload, 3),
    ]:
        if not requested:
            report["workloads"].append({"name":name,"status":"skipped","reason":"not requested"})
            continue
        try:
            config = setup()
        except Exception as exc:
            report["workloads"].append({"name":name,"status":"failed","reason":"backend unavailable or invalid", "error_type":type(exc).__name__})
            continue
        sample_rows = rows[:limit]
        result = measure(name, "actual local backend; correctness reported separately", len(sample_rows), repeats, lambda: task(sample_rows,config))
        result["backend"] = config
        report["workloads"].append(result)
    return report

def write_json(path: Path, data: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".edgebench-", dir=path.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, allow_nan=False)
            f.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
