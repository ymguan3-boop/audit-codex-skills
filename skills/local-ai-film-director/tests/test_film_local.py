import contextlib
import hashlib
import http.server
import io
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import urllib.parse

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
import film_local as f

# This data is a synthetic signature placeholder, not a rendered image.
PAYLOAD=b"\x89PNG\r\n\x1a\nmock-local-protocol-only"
class MockHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def reply(self, data, content_type="application/json"):
        raw=json.dumps(data).encode() if content_type=="application/json" else data
        self.send_response(200)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def do_POST(self):
        assert self.path=="/prompt"
        body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        graph=body["prompt"]
        prefix=graph["1"]["inputs"]["filename_prefix"]
        self.server.submissions+=1
        pid=f"mock-{self.server.submissions}"
        subfolder=prefix.rsplit("/",1)[0]
        if self.server.windows_paths:
            subfolder=subfolder.replace("/", chr(92))
        self.server.jobs[pid]={"outputs":{"1":{"images":[{"type":"output","filename":prefix.rsplit("/",1)[1]+"_00001_.png","subfolder":subfolder}]}},"status":{"status_str":"success","completed":True}}
        self.reply({"prompt_id":pid})
    def do_GET(self):
        path=urllib.parse.urlsplit(self.path).path
        if path=="/object_info":
            self.reply({"SaveImage":{"input":{"required":{}}}})
        elif path=="/system_stats":
            self.reply({"system":{"comfyui_version":"MOCK"}})
        elif path=="/queue":
            self.reply({"queue_running":[],"queue_pending":[]})
        elif path.startswith("/history/"):
            pid=path.split("/")[-1]
            self.reply({pid:self.server.jobs[pid]} if pid in self.server.jobs else {})
        elif path=="/view":
            self.server.views.append(urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query))
            self.reply(PAYLOAD,"image/png")
        else:
            self.send_error(404)

@contextlib.contextmanager
def mock_service(windows_paths=False):
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),MockHandler)
    server.jobs={}
    server.windows_paths=windows_paths
    server.views=[]
    server.submissions=0
    worker=threading.Thread(target=server.serve_forever,daemon=True)
    worker.start()
    try:
        yield server,f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        worker.join()
        server.server_close()

def args(project,url,phase="sample",confirm=True):
    return types.SimpleNamespace(project=str(project),url=url,phase=phase,confirm=confirm,retry_failed=False,timeout=2,poll=.01)

def write_plan(project, approved=True):
    project=pathlib.Path(project)
    p={"project_id":"example","target_seconds":10,"approvals":dict.fromkeys(["story","materials","storyboard","environment","sample"],approved),"shots":[{"id":"s1","seconds":5,"sample":True,"workflow":"workflows/s1.json"},{"id":"s2","seconds":5,"workflow":"workflows/s2.json"}]}
    f.atomic_json(project/"plan.json",p)
    for k in ("s1","s2"):
        f.atomic_json(project/"workflows"/f"{k}.json",{"1":{"class_type":"SaveImage","inputs":{"filename_prefix":"ignore"}}})
    return p

class FilmTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.p=pathlib.Path(self.tmp.name)
    def tearDown(self):
        self.tmp.cleanup()
    def test_url_restrictions(self):
        for url in ("https://127.0.0.1:8188","http://example.org:8188","http://localhost:8188","http://127.0.0.1:8188/path","http://bad@127.0.0.1:8188"):
            with self.assertRaises(ValueError):
                f.LocalAPI(url)
    def test_paths(self):
        for x in ("../outside","/absolute","C:/private","nested\\evil"):
            with self.assertRaises(ValueError):
                f.confined(self.p,x)
    def test_missing_approval(self):
        write_plan(self.p,False)
        with self.assertRaises(ValueError):
            f.run(args(self.p,"http://127.0.0.1:8188"))
        with self.assertRaises(ValueError):
            f.run(args(self.p,"http://127.0.0.1:8188",confirm=False))
    def test_unapproved_node(self):
        plan=write_plan(self.p)
        f.atomic_json(self.p/"workflows/s1.json",{"1":{"class_type":"ExternalPaidModel","inputs":{}}})
        with self.assertRaises(ValueError):
            f.graph_for(self.p,plan,plan["shots"][0],"sample")
    def test_sample_resume_full(self):
        write_plan(self.p)
        with mock_service() as (server,url):
            with self.assertRaises(FileNotFoundError):
                f.run(args(self.p,url,"full"))
            s=f.run(args(self.p,url))
            self.assertEqual(server.submissions,1)
            self.assertEqual(s["shots"]["s1"]["status"],"done")
            self.assertEqual(s["shots"]["s1"]["files"][0]["sha256"],hashlib.sha256(PAYLOAD).hexdigest())
            f.run(args(self.p,url))
            self.assertEqual(server.submissions,1)
            done=f.run(args(self.p,url,"full"))
            self.assertEqual(set(done["shots"]),{"s1","s2"})
            self.assertEqual(server.submissions,3)
            f.run(args(self.p,url,"full"))
            self.assertEqual(server.submissions,3)
    def test_windows_history_subfolder_accepts_and_normalizes_view(self):
        write_plan(self.p)
        with mock_service(windows_paths=True) as (server,url):
            done=f.run(args(self.p,url))
            self.assertEqual(done["shots"]["s1"]["status"],"done")
            self.assertEqual(server.views[0]["subfolder"],["local-ai-film-director/example/sample"])
            self.assertEqual(server.views[0]["filename"],["s1_00001_.png"])
            self.assertEqual(server.submissions,1)
    def test_output_subfolder_invalid_paths(self):
        good="local-ai-film-director/example/sample"
        self.assertEqual(f.normalize_server_subfolder(good.replace("/", chr(92))),good)
        self.assertEqual(f.normalize_server_subfolder("local-ai-film-director"+chr(92)+"example/sample"),good)
        bad=("", None, "/local-ai-film-director/example/sample", chr(92)+"local-ai-film-director", chr(92)*2+"host"+chr(92)+"share",
             "C:/local-ai-film-director", "C:"+chr(92)+"example", "local-ai-film-director/../sample",
             "local-ai-film-director"+chr(92)+".."+"/sample", "local-ai-film-director//sample",
             "local-ai-film-director"+chr(92)+"/sample", "local-ai-film-director/./sample", "local-ai-film-director/sample/",
             "local-ai-film-director/%2e%2e/sample", "local-ai-film-director/sample:evil", "local-ai-film-director/?sample")
        for x in bad:
            with self.subTest(path=x):
                with self.assertRaises(ValueError):
                    f.normalize_server_subfolder(x)
    def test_filename_and_namespace_invalid(self):
        good="local-ai-film-director/example/sample"
        for name in ("../s1_00001_.png", "s1_"+chr(92)+"test.png", "C:s1.png", "s1_.svg", "s1_.png%00", "s1_..png", "s1_.png ", "other_001.png"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    f.validate_server_artifact({"filename":name,"subfolder":good,"type":"output"},good,"s1")
        with self.assertRaises(ValueError):
            f.validate_server_artifact({"filename":"s1_00001_.png","subfolder":"local-ai-film-director/other/sample","type":"output"},good,"s1")
    def test_pause(self):
        write_plan(self.p)
        (self.p/"PAUSE").touch()
        with mock_service() as (server,url):
            f.run(args(self.p,url))
            self.assertEqual(server.submissions,0)
    def test_tamper_reject(self):
        write_plan(self.p)
        with mock_service() as (server,url):
            state=f.run(args(self.p,url))
            (self.p/state["shots"]["s1"]["files"][0]["path"]).write_bytes(b"changed")
            with self.assertRaises(ValueError):
                f.run(args(self.p,url))
            self.assertEqual(server.submissions,1)
    def test_uncertain_submission_reject(self):
        plan=write_plan(self.p)
        _,_,fp=f.graph_for(self.p,plan,plan["shots"][0],"sample")
        f.atomic_json(self.p/"logs/state-sample.json",{"project_id":"example","phase":"sample","shots":{"s1":{"status":"submitting","fingerprint":fp}}})
        with mock_service() as (server,url):
            with self.assertRaises(ValueError):
                f.run(args(self.p,url))
            self.assertEqual(server.submissions,0)
    def test_resume_queued_not_resubmit(self):
        plan=write_plan(self.p)
        graph,_,fp=f.graph_for(self.p,plan,plan["shots"][0],"sample")
        with mock_service() as (server,url):
            submitted=f.LocalAPI(url).json("/prompt",{"prompt":graph})
            f.atomic_json(self.p/"logs/state-sample.json",{"project_id":"example","phase":"sample","shots":{"s1":{"status":"queued","fingerprint":fp,"prompt_id":submitted["prompt_id"],"attempt":1,"started":1}}})
            r=f.run(args(self.p,url))
            self.assertEqual(r["shots"]["s1"]["status"],"done")
            self.assertEqual(server.submissions,1)
    def test_retry_failed_is_explicit_and_bounded(self):
        plan=write_plan(self.p)
        _,_,fp=f.graph_for(self.p,plan,plan["shots"][0],"sample")
        row={"status":"failed","fingerprint":fp,"attempt":1,"error":{"status_str":"error"}}
        f.atomic_json(self.p/"logs/state-sample.json",{"project_id":"example","phase":"sample","shots":{"s1":row}})
        with mock_service() as (server,url):
            a=args(self.p,url)
            with self.assertRaises(ValueError):
                f.run(a)
            self.assertEqual(server.submissions,0)
            a.retry_failed=True
            r=f.run(a)
            self.assertEqual(r["shots"]["s1"]["attempt"],2)
            self.assertEqual(len(r["shots"]["s1"]["prior_failures"]),1)
            self.assertEqual(server.submissions,1)
    def test_inspect_hash(self):
        model=self.p/"fake.safetensors"
        model.write_bytes(b"not a model; synthetic hash only")
        manifest=self.p/"manifest.json"
        f.atomic_json(manifest,{"models":[{"path":model.name,"sha256":f.digest(model),"bytes":model.stat().st_size}]})
        with mock_service() as (server,url):
            report=f.inspect(types.SimpleNamespace(root=str(self.p),model_dir=str(self.p),manifest=str(manifest),hash=True,url=url,ffmpeg="ffmpeg",ffprobe="ffprobe"))
            self.assertTrue(report["models"][0]["hash_matches"])
            self.assertFalse(report["real_generation_tested"])
            self.assertTrue(report["comfyui"]["reachable"])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_real_ffprobe(self):
        media=self.p/"test.mp4"
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","testsrc2=size=160x120:rate=24","-f","lavfi","-i","sine=frequency=440:sample_rate=44100","-t","1","-c:v","libx264","-threads","1","-pix_fmt","yuv420p","-c:a","aac",str(media)],check=True)
        a=types.SimpleNamespace(media=str(media),ffmpeg="ffmpeg",ffprobe="ffprobe",seconds=1,tolerance=.2,width=160,height=120,fps=24,require_audio=True,scan=True,scan_timeout=30)
        r=f.qa(a)
        self.assertTrue(r["technical_pass"],r)
        self.assertTrue(r["semantic_review_required"])
        a.width=320
        self.assertFalse(f.qa(a)["technical_pass"])
if __name__=="__main__":
    unittest.main()
