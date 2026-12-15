import copy
import json
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from check_manifest import validate

BASE = Path(__file__).resolve().parents[1]
class ContractTests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((BASE/"assets/manifest.example.json").read_text(encoding="utf-8"))
    def test_record_pass(self): self.assertEqual(validate(self.d),([],[]))
    def test_missing_direction(self):
        del self.d["targets"][0]["views"]["back"]
        self.assertTrue(validate(self.d)[0])
    def test_unverified(self):
        self.d["targets"][0]["views"]["back"]["near"].update(status="unknown",source_ids=[],note="遮蔽")
        errors,pending=validate(self.d); self.assertFalse(errors); self.assertTrue(pending)
    def test_rights(self):
        self.d["sources"][0]["usage"]=["reference"]
        self.assertTrue(validate(self.d)[0])
    def test_early_approach(self):
        self.d["tour"]["stops"][0]["approach_at"]=1
        self.assertTrue(validate(self.d)[0])
    def test_late_asset(self):
        self.d["tour"]["stops"][0]["asset_ready_at"]["A1"]=999
        self.assertTrue(validate(self.d)[0])
    def test_model_qa_failed(self):
        self.d["targets"][0]["qa"]["roads"]["status"]="fail"
        self.assertTrue(validate(self.d)[0])
    def test_unknown_asset(self):
        self.d["tour"]["stops"][0]["required_assets"]=["NO"]
        self.assertTrue(validate(self.d)[0])
    def test_physical_pending(self):
        self.d["tour"]["tests"]["physical_device"]["status"]="pending"
        self.assertTrue(validate(self.d)[1])
    def test_duplicate_id(self):
        self.d["assets"].append(copy.deepcopy(self.d["assets"][0]))
        self.assertTrue(validate(self.d)[0])
    def test_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            self.assertTrue(validate(self.d,p)[0])
            f=p/"geometry/sample.glb"; f.parent.mkdir(); f.write_bytes(b"synthetic dummy")
            self.assertEqual(validate(self.d,p),([],[]))
            self.d["assets"][0]["path"]="../other"
            self.assertTrue(validate(self.d,p)[0])

if __name__=="__main__": unittest.main()
