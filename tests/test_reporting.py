import copy
import unittest
from edgebench.runner import run
from edgebench.reporting import compare, render_html, accuracy
from edgebench.meter import record_meter

class ReportTests(unittest.TestCase):
    def test_self_compare(self):
        r=run("smoke",42,1)
        d=compare(r,r)
        measured=[w for w in d["metrics"] if w["speedup"] is not None]
        self.assertEqual(len(measured),3)
        self.assertTrue(all(w["speedup"]==1 for w in measured))
    def test_incompatible_seed(self):
        with self.assertRaises(ValueError):
            compare(run("smoke",42,1),run("smoke",43,1))
    def test_backend_difference(self):
        a=run("smoke",42,1)
        b=copy.deepcopy(a); b["workloads"][0]["backend"]={"version":"different"}
        w=next(w for w in compare(a,b)["metrics"] if w["name"]=="documents")
        self.assertIsNone(w["speedup"])
    def test_invalid_timing(self):
        a=run("smoke",42,1); b=copy.deepcopy(a)
        b["workloads"][0]["median_wall_s"]=float("nan")
        row=next(w for w in compare(a,b)["metrics"] if w["name"]=="documents")
        self.assertIsNone(row["speedup"])
    def test_escaped_label(self):
        r=run("smoke",42,1);r["environment_label"]="<script>alert(1)</script>"
        html=render_html(r)
        self.assertIn("&lt;script&gt;",html)
        self.assertNotIn("<script>",html)
    def test_meter_measured_delta(self):
        a=run("smoke",42,1)
        self.assertAlmostEqual(record_meter(a,10,10.5,"external meter")["system"]["energy_j"],1800)
    def test_meter_invalid_or_duplicate(self):
        a=run("smoke",42,1)
        for initial,final in [(4,3),(1,1),(0,float("nan"))]:
            with self.assertRaises(ValueError): record_meter(a,initial,final,"meter")
        record_meter(a,1,2,"meter")
        with self.assertRaises(ValueError): record_meter(a,1,2,"meter")
    def test_power_mismatch(self):
        a=run("smoke",42,1);b=copy.deepcopy(a)
        a["power_mode"]="battery";b["power_mode"]="plugged-balanced"
        with self.assertRaises(ValueError): compare(a,b)
    def test_aggregate(self):
        self.assertEqual(accuracy(run("smoke",42,2)["workloads"][0]),(48,48))

if __name__=="__main__": unittest.main()
