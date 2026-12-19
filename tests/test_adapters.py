import unittest
import json
import re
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
    def test_full_model_pipeline_with_mock_transport(self):
        def fake(path,payload=None,timeout=10):
            if path=="/api/tags":
                return {"models":[{"name":"local:latest","digest":"test-digest","details":{"quantization_level":"Q4"}}]}
            if path=="/api/version":
                return {"version":"mock-v1"}
            self.assertEqual(path,"/api/generate")
            self.assertEqual(payload["model"],"local:latest")
            self.assertFalse(payload["stream"])
            fields=dict(re.findall(r"^(Reference|Quantity|Total cents): (.+)$",payload["prompt"],re.M))
            return {"done":True,"eval_count":20,"eval_duration":1_000_000_000,
                    "response":json.dumps({"reference":fields["Reference"],"quantity":int(fields["Quantity"]),"total_cents":int(fields["Total cents"])})}
        with patch("edgebench.adapters.local_json",side_effect=fake):
            report=run("smoke",42,1,model="local:latest")
        workload=report["workloads"][-1]
        self.assertEqual(workload["status"],"measured")
        self.assertEqual(workload["samples"][0]["details"]["correct"],3)
        self.assertEqual(workload["backend"]["digest"],"test-digest")
    def test_unknown_backend_failure(self):
        with patch("edgebench.adapters.model_configuration",side_effect=OSError):
            report=run("smoke",42,1,model="local:latest")
        self.assertEqual(report["workloads"][-1]["status"],"failed")
    def test_endpoint_whitelist(self):
        with self.assertRaises(ValueError): adapters.local_json("https://example.com")
    def test_ocr_normalization(self):
        self.assertEqual(adapters.normalize(" A  B\nC"),"a b c")

if __name__=="__main__": unittest.main()
