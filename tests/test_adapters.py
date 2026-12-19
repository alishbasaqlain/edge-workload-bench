import unittest
from unittest.mock import patch
from edgebench import adapters
from edgebench.core import Record
from edgebench.runner import run

class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.row = Record("SIM-000000","Vendor-01",3,145)
    def test_generation_exact(self):
        d = {"done":True,"eval_count":10,"eval_duration":2_000_000_000,
             "response":'{"reference":"SIM-000000","quantity":3,"total_cents":435}'}
        self.assertEqual(adapters.score_generation(d,self.row)["tokens_per_s"],5)
        self.assertTrue(adapters.score_generation(d,self.row)["exact"])
        d["response"] = '{"reference":"SIM-000000","quantity":3,"total_cents":434}'
        self.assertFalse(adapters.score_generation(d,self.row)["exact"])
    def test_invalid_counter(self):
        with self.assertRaises(ValueError):
            adapters.score_generation({"done":True,"eval_count":10,"eval_duration":0},self.row)
    def test_installed_model_only(self):
        with patch("edgebench.adapters.local_json", return_value={"models":[]}):
            with self.assertRaises(ValueError): adapters.model_configuration("missing:latest")
    def test_cloud_model_blocked(self):
        with patch("edgebench.adapters.local_json", return_value={"models":[{"name":"foo:cloud","digest":"abc"}]}):
            with self.assertRaises(ValueError): adapters.model_configuration("foo:cloud")
    def test_remote_model_blocked(self):
        with patch("edgebench.adapters.local_json", return_value={"models":[{"name":"foo:latest","digest":"abc","remote_host":"example.invalid"}]}):
            with self.assertRaises(ValueError): adapters.model_configuration("foo:latest")
    def test_unknown_backend_failure(self):
        with patch("edgebench.adapters.model_configuration",side_effect=OSError):
            report=run("smoke",42,1,model="local:latest")
        self.assertEqual(report["workloads"][-1]["status"],"failed")
    def test_endpoint_whitelist(self):
        with self.assertRaises(ValueError): adapters.local_json("https://example.com")
    def test_ocr_normalization(self):
        self.assertEqual(adapters.normalize(" A  B\nC"),"a b c")

if __name__=="__main__": unittest.main()
