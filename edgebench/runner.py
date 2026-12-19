"""Repeatable measurements, atomic reports and honest scope labels."""
from __future__ import annotations

import json
import os
import platform
import statistics
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from . import VERSION, WORKLOAD_VERSION
from .core import corpus, fingerprint, document_workload, workflow

PROFILES = {"smoke": (24, 2), "standard": (250, 4), "extended": (1000, 8)}

def measure(name: str, scope: str, units: int, repeats: int, task: Callable[[], dict]) -> dict:
    samples = []
    for _ in range(repeats):
        start, cpu = time.perf_counter(), time.process_time()
        try:
            details = task()
            valid = details.get("valid") is True
        except Exception as exc:
            # Do not serialize absolute paths, document contents or exceptions with private input.
            details, valid = {"error_type": type(exc).__name__}, False
        wall = time.perf_counter() - start
        samples.append({"wall_s": wall, "coordinator_cpu_s": time.process_time()-cpu,
                        "units_per_s": units / wall if wall > 0 and valid else None,
                        "valid": valid, "details": details})
    success = all(s["valid"] for s in samples)
    return {"name": name, "scope": scope, "status": "measured" if success else "failed",
            "units": units, "samples": samples,
            "median_wall_s": statistics.median(s["wall_s"] for s in samples) if success else None,
            "median_units_per_s": statistics.median(s["units_per_s"] for s in samples) if success else None}

def run(profile: str, seed: int, repeats: int) -> dict:
    if profile not in PROFILES or not 1 <= repeats <= 10 or not 0 <= seed <= 2**32-1:
        raise ValueError("invalid profile, repeat count or seed")
    count, workers = PROFILES[profile]
    rows = corpus(count, seed)
    return {"schema_version": 1, "benchmark_version": VERSION,
            "workload_version": WORKLOAD_VERSION,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "config": {"profile": profile, "seed": seed, "repeats": repeats,
                       "records": count, "workers": workers, "corpus_sha256": fingerprint(rows)},
            "system": {"os": platform.system(), "architecture": platform.machine(),
                       "python": platform.python_version(), "logical_cpus": os.cpu_count(),
                       "cpu_identifier": platform.processor() or None,
                       "energy_j": None, "energy_reason": "not instrumented"},
            "workloads": [
                measure("documents", "synthetic text parsing and file I/O", count, repeats, lambda: document_workload(rows)),
                measure("workflow", "deterministic concurrent workers and SQLite; not LLM agents", count, repeats, lambda: workflow(rows, workers)),
            ]}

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
