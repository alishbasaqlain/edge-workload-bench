"""Deterministic corpus, local workflow and independent validation."""
from __future__ import annotations

import hashlib
import json
import random
import re
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Record:
    ref: str
    supplier: str
    quantity: int
    unit_cents: int

    @property
    def total(self) -> int:
        return self.quantity * self.unit_cents

    def render(self) -> str:
        return (f"SYNTHETIC ORDER\nReference: {self.ref}\nSupplier: {self.supplier}\n"
                f"Quantity: {self.quantity}\nUnit cents: {self.unit_cents}\n"
                f"Total cents: {self.total}\n")

def corpus(size: int, seed: int) -> list[Record]:
    if not 1 <= size <= 2000:
        raise ValueError("size must be 1–2000")
    rng = random.Random(seed)
    return [Record(f"SIM-{i:06d}", f"Vendor-{rng.randrange(1, 31):02d}",
                   rng.randrange(1, 30), rng.randrange(100, 30000)) for i in range(size)]

def fingerprint(records: list[Record]) -> str:
    return hashlib.sha256("".join(r.render() for r in records).encode()).hexdigest()

def parse(text: str) -> tuple[str, str, int, int, int]:
    fields = dict(re.findall(r"^(Reference|Supplier|Quantity|Unit cents|Total cents): (.+)$", text, re.M))
    if len(fields) != 5:
        raise ValueError("missing field")
    q, u, t = (int(fields[k]) for k in ("Quantity", "Unit cents", "Total cents"))
    if q < 1 or u < 1 or q * u != t:
        raise ValueError("invalid arithmetic")
    return fields["Reference"], fields["Supplier"], q, u, t

def expected(records: list[Record]) -> list[tuple[str, str, int, int, int]]:
    return [(r.ref, r.supplier, r.quantity, r.unit_cents, r.total) for r in records]

def check(records: list[Record], actual: list[tuple]) -> dict:
    target = expected(records)
    correct = sum(a == b for a, b in zip(target, actual))
    return {"correct": correct, "expected": len(target), "valid": correct == len(target) == len(actual)}

def document_workload(records: list[Record]) -> dict:
    with tempfile.TemporaryDirectory(prefix="edgebench-") as tmp:
        root = Path(tmp)
        for r in records:
            (root / f"{r.ref}.txt").write_text(r.render(), encoding="utf-8")
        actual = [parse(p.read_text(encoding="utf-8")) for p in sorted(root.glob("*.txt"))]
    return check(records, actual)

def workflow(records: list[Record], workers: int) -> dict:
    """Concurrent parse/validate agents + single transactional storage coordinator."""
    if not 1 <= workers <= 16:
        raise ValueError("workers must be 1–16")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        parsed = list(pool.map(parse, (r.render() for r in records)))
    with tempfile.TemporaryDirectory(prefix="edgebench-") as tmp:
        with sqlite3.connect(Path(tmp) / "work.sqlite") as db:
            db.execute("CREATE TABLE orders(ref TEXT PRIMARY KEY, supplier TEXT, q INTEGER, u INTEGER, t INTEGER)")
            db.executemany("INSERT INTO orders VALUES(?,?,?,?,?)", parsed)
            result = db.execute("SELECT * FROM orders ORDER BY ref").fetchall()
            tally = db.execute("SELECT SUM(t) FROM orders").fetchone()[0]
        # sqlite connection context commits but does not close; close before Windows temp cleanup.
        db.close()
    outcome = check(records, result)
    outcome["valid"] &= tally == sum(r.total for r in records)
    return outcome
