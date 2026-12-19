import json
import tempfile
import unittest
from pathlib import Path
from edgebench.core import corpus, fingerprint, parse, document_workload, workflow, Record, check
from edgebench.runner import run, write_json, measure

class CoreTests(unittest.TestCase):
    def test_known_document(self):
        r = Record("SIM-000000","Vendor-01",3,145)
        self.assertEqual(parse(r.render()), ("SIM-000000","Vendor-01",3,145,435))
    def test_invalid_total(self):
        r = Record("SIM-000000","Vendor-01",3,145)
        with self.assertRaises(ValueError):
            parse(r.render().replace("435","434"))
    def test_duplicate_field_rejected(self):
        row=Record("SIM-000000","Vendor-01",3,145)
        with self.assertRaises(ValueError): parse(row.render()+"Quantity: 3\n")
    def test_fingerprint(self):
        self.assertEqual(fingerprint(corpus(32,42)), fingerprint(corpus(32,42)))
        self.assertNotEqual(fingerprint(corpus(32,42)), fingerprint(corpus(32,43)))
    def test_bounded(self):
        for n in [0,2001]:
            with self.assertRaises(ValueError): corpus(n,42)
    def test_workloads(self):
        rows = corpus(24,42)
        for got in [document_workload(rows),workflow(rows,2)]:
            self.assertEqual(got["correct"],24)
            self.assertTrue(got["valid"])
    def test_extra_wrong(self):
        self.assertFalse(check(corpus(2,42), [])["valid"])
    def test_failure_not_scored(self):
        r = measure("x","test",1,2,lambda: {"valid":False})
        self.assertEqual(r["status"],"failed")
        self.assertIsNone(r["median_units_per_s"])
    def test_report(self):
        d = run("smoke",42,2)
        self.assertEqual(len(d["workloads"]),5)
        self.assertTrue(all(w["status"]=="measured" for w in d["workloads"][:3]))
        self.assertIsNone(d["system"]["energy_j"])
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/"run.json"; write_json(p,d)
            self.assertEqual(json.loads(p.read_text()),d)

if __name__ == "__main__":
    unittest.main()
