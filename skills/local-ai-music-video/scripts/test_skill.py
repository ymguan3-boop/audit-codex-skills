import unittest, copy
from cue_checks import validate
from probe import loopback, schema_summary, assess, model_files

class CueTests(unittest.TestCase):
    def setUp(self):
        self.c=[{"id":"example","start":0,"end":48,"text":"晴空","highlights":[{"text":"晴","color":"#FFCB55"}],"icon":"sun"}]
        self.s=[{"cue_id":"example","shot_id":str(i),"start":i*24,"end":(i+1)*24,"anchor":[.5,.25],"layout_hash":"layout-a","phase_frame":i*24} for i in range(2)]
    def test_valid(self):self.assertEqual(validate(self.c,self.s),[])
    def test_phase(self):
        self.s[1]["phase_frame"]=0
        self.assertTrue(any("phase" in e for e in validate(self.c,self.s)))
    def test_anchor(self):
        self.s[1]["anchor"]=[.5,.5]
        self.assertTrue(any("anchor" in e for e in validate(self.c,self.s)))
    def test_gap(self):
        self.s[1]["start"]=25
        self.assertTrue(any("gap" in e for e in validate(self.c,self.s)))
    def test_overlap(self):
        self.s[1]["start"]=23
        self.assertTrue(any("overlap" in e for e in validate(self.c,self.s)))
    def test_end(self):
        self.s[1]["end"]=47
        self.assertTrue(any("end coverage" in e for e in validate(self.c,self.s)))
    def test_highlight(self):
        self.c[0]["highlights"][0]["text"]="雨"
        self.assertTrue(any("highlights" in e for e in validate(self.c,self.s)))
    def test_icon(self):
        self.c[0]["icon"]=""
        self.assertTrue(any("icon" in e for e in validate(self.c,self.s)))

class ProbeTests(unittest.TestCase):
    def test_loopback(self):
        self.assertTrue(loopback("http://127.0.0.1:8188/"))
        self.assertTrue(loopback("http://[::1]:8188"))
        for url in ("http://example.com","http://localhost@untrusted.example","https://localhost","http://localhost/a","http://localhost/?x=y"):
            self.assertFalse(loopback(url))
    def test_schema(self):
        schema={"UNETLoader":{"input":{"required":{"unet_name":[["qwen_image_edit_2511_fp8mixed.safetensors"]]}}}}
        a=schema_summary(schema)
        self.assertTrue(a["nodes"]["UNETLoader"])
        self.assertTrue(a["required_model_options"]["qwen_image_edit_2511_fp8mixed.safetensors"])
        self.assertFalse(a["nodes"]["MiniMaxH3AddGuide"])
    def test_no_models(self):
        self.assertFalse(any(v["found"] for v in model_files(None).values()))
    def test_no_false_runtime_claim(self):
        a={"packages":{"Pillow":"1","numpy":"1","scipy":"1"},"ffmpeg":"ok","ffprobe":"ok","ace_code_present":False}
        r=assess(a,"edit")
        self.assertFalse(r["inference_tested"])
        self.assertEqual(r["status"],"inventory_clear_not_runtime_validated")
if __name__=="__main__": unittest.main()
