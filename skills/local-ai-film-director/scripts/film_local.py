#!/usr/bin/env python3
"""Local-only ComfyUI queue/verification assistant, Python standard library."""
import argparse
import contextlib
import hashlib
import json
import math
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

SAFE_NODES = set("""
UNETLoader CLIPLoader DualCLIPLoader TripleCLIPLoader VAELoader CheckpointLoaderSimple
CLIPTextEncode CLIPTextEncodeFlux TextEncodeBooguEdit ConditioningZeroOut
EmptyLatentImage EmptySD3LatentImage EmptyHunyuanLatentVideo Wan22ImageToVideoLatent
WanImageToVideo CLIPVisionLoader CLIPVisionEncode LoadImage ImageScale ImageScaleBy
VAEEncode VAEDecode VAEDecodeTiled VAELoader TiledVAEDecode
ModelSamplingAuraFlow ModelSamplingSD3 ModelSamplingDiscrete ModelSamplingFlux
KSampler KSamplerAdvanced KSamplerSelect BasicScheduler SamplerCustom SamplerCustomAdvanced
RandomNoise BasicGuider CFGGuider FluxGuidance LoraLoader LoraLoaderModelOnly
ImageBatch CreateVideo SaveImage SaveVideo
""".split())
SAFE_ID = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
SAFE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm", ".mov", ".gif", ".mkv"}

def normalize_server_subfolder(value):
    """Canonicalize only a ComfyUI output subfolder received from /history."""
    if not isinstance(value, str) or not value:
        raise ValueError("Invalid output subfolder")
    normalized = value.replace(chr(92), "/")
    # Every component belongs to our designated namespace and is an ASCII ID.
    # Reject UNC, absolute, drive, traversal, empty components, percent-encoding
    # and punctuation rather than normalizing away potentially unsafe segments.
    if any(not SAFE_ID.fullmatch(part) for part in normalized.split("/")):
        raise ValueError("Invalid output subfolder")
    return normalized

def validate_server_filename(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}\.[A-Za-z0-9]{1,5}", value):
        raise ValueError("Invalid filename")
    if pathlib.Path(value).suffix.lower() not in SAFE_EXT:
        raise ValueError("Unsupported artifact extension")
    return value

def validate_server_artifact(item, expected_subfolder, shot_id):
    if not isinstance(item, dict) or item.get("type") != "output":
        raise ValueError("Not a declared output artifact")
    subfolder = normalize_server_subfolder(item.get("subfolder"))
    filename = validate_server_filename(item.get("filename"))
    if subfolder != expected_subfolder or not filename.startswith(shot_id + "_"):
        raise ValueError("Output not in the designated project namespace")
    return {**item, "filename": filename, "subfolder": subfolder}


def confined(root, name):
    root = pathlib.Path(root).resolve()
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("Use a relative slash-separated path")
    p = pathlib.PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError("Path outside allowed directory")
    out = (root / name).resolve()
    if not out.is_relative_to(root):
        raise ValueError("Resolved path outside allowed directory")
    return out

def digest(path):
    h = hashlib.sha256()
    with pathlib.Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def atomic_json(path, value):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

def read_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirects are forbidden for local API")

class LocalAPI:
    def __init__(self, base):
        u = urllib.parse.urlsplit(base)
        # Explicit loopback IP only: avoids DNS, proxies, alternate IP syntax.
        if u.scheme != "http" or u.hostname not in ("127.0.0.1", "::1") or u.username or u.password or u.path not in ("", "/") or u.query or u.fragment:
            raise ValueError("API must be http://127.0.0.1:PORT or http://[::1]:PORT")
        if not u.port:
            raise ValueError("Explicit local API port required")
        self.base = base.rstrip("/")
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    def request(self, path, data=None):
        req = urllib.request.Request(self.base + path,
            data=None if data is None else json.dumps(data).encode(),
            headers={"Content-Type": "application/json"}, method="GET" if data is None else "POST")
        return self.opener.open(req, timeout=30)
    def json(self, path, data=None):
        with self.request(path, data) as r:
            body = r.read(64 * 1024 * 1024 + 1)
            if len(body) > 64 * 1024 * 1024:
                raise ValueError("Oversized API JSON")
            return json.loads(body)
    def artifact(self, item, target):
        if not isinstance(item, dict) or item.get("type") != "output":
            raise ValueError("Not a declared output artifact")
        filename = validate_server_filename(item.get("filename"))
        subfolder = normalize_server_subfolder(item.get("subfolder"))
        ext = pathlib.Path(filename).suffix.lower()
        query = urllib.parse.urlencode({"filename": filename, "subfolder": subfolder, "type":"output"})
        target = pathlib.Path(str(target) + ext)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".part")
        with self.request("/view?" + query) as r, tmp.open("wb") as f:
            shutil.copyfileobj(r, f, 1024 * 1024)
        if tmp.stat().st_size == 0:
            raise ValueError("Empty API artifact")
        # Reject arbitrary HTML/JSON returned by a misconfigured endpoint.
        with tmp.open("rb") as f:
            prefix = f.read(32)
        valid = (
            (ext == ".png" and prefix.startswith(b"\x89PNG\r\n\x1a\n"))
            or (ext in (".jpg", ".jpeg") and prefix.startswith(b"\xff\xd8"))
            or (ext == ".webp" and prefix[:4] == b"RIFF" and prefix[8:12] == b"WEBP")
            or (ext in (".mp4", ".mov") and prefix[4:8] in (b"ftyp", b"moov", b"mdat"))
            or (ext in (".webm", ".mkv") and prefix.startswith(b"\x1a\x45\xdf\xa3"))
            or (ext == ".gif" and prefix[:6] in (b"GIF87a", b"GIF89a")))
        if not valid:
            raise ValueError("Artifact format signature doesn't match extension")
        os.replace(tmp, target)
        return target

def tool_result(argv, timeout=20):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, errors="replace", timeout=timeout)
        return {"returncode":p.returncode, "stdout":p.stdout.strip(), "stderr":p.stderr.strip()}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"returncode":None, "error":str(e)}

def model_info(args):
    if not args.manifest:
        return []
    if not args.model_dir:
        raise ValueError("--manifest requires --model-dir")
    models = read_json(args.manifest)["models"]
    results = []
    for entry in models:
        p = confined(args.model_dir, entry["path"])
        result = {k: entry.get(k) for k in ("path", "source", "revision", "license", "sha256", "bytes")}
        result["metadata_verified"] = False
        result["present"] = p.is_file()
        result["actual_bytes"] = p.stat().st_size if p.is_file() else None
        result["size_matches"] = (result["actual_bytes"] == entry["bytes"]) if entry.get("bytes") is not None else None
        result["actual_sha256"] = digest(p) if p.is_file() and args.hash else None
        expected = entry.get("sha256")
        result["hash_matches"] = (result["actual_sha256"] == expected.lower()) if expected and result["actual_sha256"] else None
        results.append(result)
    return results

def memory_info():
    if platform.system() == "Windows":
        r = tool_result(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_OperatingSystem | Select-Object TotalVisibleMemorySize,FreePhysicalMemory | ConvertTo-Json -Compress)"])
        try:
            data = json.loads(r.get("stdout", ""))
            return {"total_bytes": int(data["TotalVisibleMemorySize"])*1024, "available_bytes": int(data["FreePhysicalMemory"])*1024}
        except (ValueError, KeyError, TypeError):
            return None
    try:
        vals = dict((ln.split(":")[0], int(ln.split()[1])*1024) for ln in pathlib.Path("/proc/meminfo").read_text().splitlines() if ln.startswith(("MemTotal:", "MemAvailable:")))
        return {"total_bytes": vals["MemTotal"], "available_bytes": vals["MemAvailable"]}
    except (OSError, ValueError, KeyError):
        return None

def inspect(args):
    root = pathlib.Path(args.root).resolve()
    if not root.is_dir():
        raise ValueError("Workstation root is not a directory")
    disk = shutil.disk_usage(root)
    result = {
        "host": platform.platform(), "python": sys.version,
        "memory": memory_info(),
        "disk_bytes": {"total":disk.total,"used":disk.used,"free":disk.free},
        "gpu":tool_result(["nvidia-smi","--query-gpu=name,memory.total,memory.free,driver_version","--format=csv,noheader"]),
        "ffmpeg":tool_result([args.ffmpeg,"-version"]),
        "ffprobe":tool_result([args.ffprobe,"-version"]),
        "models":model_info(args),
        "real_generation_tested":False
    }
    api = LocalAPI(args.url)
    try:
        stats = api.json("/system_stats")
        info = api.json("/object_info")
        queue = api.json("/queue")
        # show enumerated loader model choices, never arbitrary node output or queue prompts
        loaders = {}
        for node, desc in info.items():
            if node in SAFE_NODES and ("Loader" in node or node == "LoadImage"):
                opts = {}
                for key, form in desc.get("input",{}).get("required",{}).items():
                    if key != "image" and isinstance(form,list) and form and isinstance(form[0],list):
                        opts[key] = form[0]
                loaders[node] = opts
        result["comfyui"] = {"reachable":True,"stats":stats,"known_safe_nodes":sorted(SAFE_NODES & set(info)),
            "loader_options":loaders,"running":len(queue.get("queue_running",[])),"pending":len(queue.get("queue_pending",[]))}
    except Exception as e:
        result["comfyui"] = {"reachable":False,"error":str(e)}
    return result

def graph_for(project, plan, shot, phase):
    graph = read_json(confined(project,shot["workflow"]))
    if not isinstance(graph, dict) or not graph:
        raise ValueError("Workflow must be a nonempty API prompt map")
    outputs = []
    for k, node in graph.items():
        if not isinstance(node, dict) or not isinstance(node.get("inputs"),dict) or node.get("class_type") not in SAFE_NODES:
            raise ValueError(f"Unapproved or invalid node: {k}")
        if node["class_type"] in ("SaveImage","SaveVideo"):
            node["inputs"]["filename_prefix"] = f"local-ai-film-director/{plan['project_id']}/{phase}/{shot['id']}"
            outputs.append(str(k))
        if node["class_type"] == "LoadImage":
            image = node["inputs"].get("image")
            if not isinstance(image,str) or image.startswith("/") or "\\" in image or ":" in image or ".." in pathlib.PurePosixPath(image).parts:
                raise ValueError("LoadImage must refer to staged relative input")
    if not outputs:
        raise ValueError("Workflow must contain a permitted SaveImage or SaveVideo")
    fp = hashlib.sha256(json.dumps(graph, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return graph, outputs, fp

def approved(plan, phase):
    if not SAFE_ID.fullmatch(plan.get("project_id", "")):
        raise ValueError("Invalid project_id")
    gates = ["story","materials","storyboard","environment"] + (["sample"] if phase=="full" else [])
    if any(plan.get("approvals",{}).get(g) is not True for g in gates):
        raise ValueError("Required decision/approval gates are not confirmed")
    shots = plan.get("shots",[])
    if not isinstance(shots,list) or not shots:
        raise ValueError("Plan must contain shots")
    ids = set()
    total = 0
    for s in shots:
        k = s.get("id","")
        if not SAFE_ID.fullmatch(k) or k in ids:
            raise ValueError("Invalid or duplicate shot ID")
        ids.add(k)
        sec = s.get("seconds")
        if not isinstance(sec,(float,int)) or isinstance(sec,bool) or not math.isfinite(sec) or sec <= 0:
            raise ValueError("Invalid shot seconds")
        total += sec
    target = plan.get("target_seconds")
    if not isinstance(target,(int,float)) or isinstance(target,bool) or not math.isfinite(target) or abs(target-total)>.01:
        raise ValueError("Shot seconds must sum to target_seconds")
    if not any(s.get("sample") is True for s in shots):
        raise ValueError("Designate at least one sample shot")
    return shots

def checked_done(project, row, fp):
    if row.get("status") != "done" or row.get("fingerprint") != fp or not row.get("files"):
        return False
    return all((p := confined(project, x["path"])).is_file() and p.stat().st_size > 0 and digest(p) == x["sha256"] for x in row["files"])

def persist(path, state):
    atomic_json(path, state)

@contextlib.contextmanager
def project_lock(project):
    lock = confined(project, "logs/run.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError("Project lock exists: check for a running process before removing a stale lock")
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        yield
    finally:
        lock.unlink()

def wait_idle(api, deadline, poll, project):
    while time.monotonic() < deadline:
        if confined(project,"PAUSE").exists():
            return False
        q = api.json("/queue")
        if not q.get("queue_running") and not q.get("queue_pending"):
            return True
        time.sleep(poll)
    raise TimeoutError("Another queue remains busy; no new submission")

def run(args):
    if not args.confirm:
        raise ValueError("Use --confirm only after user approval")
    if args.timeout <= 0 or args.poll <= 0:
        raise ValueError("Timeout and poll must be positive")
    project = pathlib.Path(args.project).resolve()
    plan = read_json(confined(project, "plan.json"))
    shots = approved(plan, args.phase)
    api = LocalAPI(args.url)
    state_path = confined(project,f"logs/state-{args.phase}.json")
    with project_lock(project):
        # verify API schema and validation of all prompts before submitting any.
        info = api.json("/object_info")
        graphs = {}
        for shot in shots:
            g, nodes, fp = graph_for(project, plan, shot,args.phase)
            if any(n["class_type"] not in info for n in g.values()):
                raise ValueError(f"Installed node unavailable: {shot['id']}")
            graphs[shot["id"]] = (g,nodes,fp)
        if args.phase == "full":
            sample = read_json(confined(project,"logs/state-sample.json"))
            for shot in shots:
                if shot.get("sample") is True:
                    _,_,fp = graph_for(project,plan,shot,"sample")
                    if not checked_done(project, sample.get("shots",{}).get(shot["id"],{}), fp):
                        raise ValueError("Approved sample is missing, changed or unverified")
        else:
            shots = [s for s in shots if s.get("sample") is True]
        state = read_json(state_path) if state_path.exists() else {"project_id":plan["project_id"],"phase":args.phase,"shots":{}}
        if state.get("project_id") != plan["project_id"] or state.get("phase") != args.phase:
            raise ValueError("State project/phase mismatch")
        for shot in shots:
            sid = shot["id"]
            graph, nodes, fp = graphs[sid]
            row = state["shots"].get(sid)
            if row:
                if row.get("fingerprint") != fp:
                    raise ValueError(f"Workflow changed for {sid}; preserve originals and create a new version")
                if checked_done(project,row,fp):
                    print(f"SKIP verified {sid}",flush=True)
                    continue
                if row.get("status") == "done":
                    raise ValueError(f"Verified artifact changed or missing for {sid}")
                if row.get("status") == "submitting":
                    raise ValueError(f"Uncertain submission for {sid}; reconcile API queue/history manually")
                if row.get("status") == "failed":
                    if not args.retry_failed or row.get("attempt",0) >= 3:
                        raise ValueError(f"Failed {sid}; inspect error before bounded retry")
                    previous = row
                    row = {"attempt":previous["attempt"],"prior_failures":previous.get("prior_failures",[])+[previous.copy()],"fingerprint":fp,"status":"ready"}
            else:
                row = {"attempt":0,"fingerprint":fp,"status":"ready"}
            if confined(project,"PAUSE").exists():
                print("PAUSED before next shot",flush=True)
                break
            deadline = time.monotonic()+args.timeout
            if row["status"] == "ready":
                if not wait_idle(api,deadline,args.poll,project):
                    print("PAUSED before submission",flush=True)
                    break
                row.update({"status":"submitting","attempt":row["attempt"]+1,"started":time.time()})
                state["shots"][sid]=row
                persist(state_path,state)
                response=api.json("/prompt",{"prompt":graph,"client_id":f"local-ai-film-{plan['project_id']}"})
                pid=response.get("prompt_id")
                if not isinstance(pid,str) or not SAFE_ID.fullmatch(pid):
                    raise ValueError("Missing or invalid prompt ID; reconcile manually")
                row.update({"status":"queued","prompt_id":pid})
                persist(state_path,state)
                print(f"QUEUED {sid} {pid}",flush=True)
            if row.get("status") != "queued":
                raise ValueError("Unexpected state")
            pid=row["prompt_id"]
            while time.monotonic()<deadline:
                job=api.json("/history/"+urllib.parse.quote(pid,safe="")).get(pid)
                if not job:
                    time.sleep(args.poll)
                    continue
                status=job.get("status",{})
                if status.get("status_str") != "success" or not status.get("completed"):
                    row.update({"status":"failed","error":status})
                    persist(state_path,state)
                    raise RuntimeError(f"ComfyUI failed {sid}")
                files=[]
                for node_id in nodes:
                    node_out=job.get("outputs",{}).get(node_id,{})
                    items=[]
                    for key in ("images","gifs","videos"):
                        items.extend(node_out.get(key,[]))
                    for index,item in enumerate(items):
                        if not SAFE_ID.fullmatch(node_id):
                            raise ValueError("Unsafe output node id")
                        prefix = f"local-ai-film-director/{plan['project_id']}/{args.phase}/{sid}"
                        item = validate_server_artifact(item, str(pathlib.PurePosixPath(prefix).parent), sid)
                        target=confined(project,f"renders/{args.phase}/{sid}/node-{node_id}-{index}")
                        out=api.artifact(item,target)
                        files.append({"path":out.relative_to(project).as_posix(),"sha256":digest(out),"bytes":out.stat().st_size})
                if not files:
                    raise ValueError(f"Success history without artifacts for {sid}; inspect the workflow")
                row.update({"status":"done","files":files,"elapsed_seconds":time.time()-row["started"]})
                persist(state_path,state)
                print(f"DONE {sid} ({len(files)} artifacts)",flush=True)
                break
            else:
                raise TimeoutError(f"{sid} still pending; existing prompt ID retained: {pid}")
        return state

def qa(args):
    p=pathlib.Path(args.media).resolve()
    if not p.is_file() or p.stat().st_size == 0:
        raise ValueError("Media file missing/empty")
    r=tool_result([args.ffprobe,"-v","error","-show_format","-show_streams","-of","json",str(p)],60)
    if r["returncode"]!=0:
        raise ValueError(f"ffprobe failed: {r}")
    data=json.loads(r["stdout"])
    v=next((x for x in data["streams"] if x["codec_type"]=="video"),None)
    a=next((x for x in data["streams"] if x["codec_type"]=="audio"),None)
    if not v:
        raise ValueError("No video stream")
    fps_parts=v.get("avg_frame_rate","0/1").split("/")
    fps=float(fps_parts[0])/float(fps_parts[1]) if float(fps_parts[1]) else None
    duration=float(data["format"].get("duration","nan"))
    errors=[]
    checks=[(args.seconds is None or math.isfinite(duration) and abs(duration-args.seconds)<=args.tolerance,"duration"),
            (args.width is None or v.get("width")==args.width,"width"),
            (args.height is None or v.get("height")==args.height,"height"),
            (args.fps is None or fps is not None and abs(fps-args.fps)<.02,"fps"),
            (not args.require_audio or a is not None,"audio")]
    errors.extend(name for ok,name in checks if not ok)
    scan=None
    if args.scan:
        scan=tool_result([args.ffmpeg,"-hide_banner","-nostdin","-i",str(p),"-vf","blackdetect=d=0.5:pix_th=0.10,freezedetect=n=-50dB:d=1.0",
          *(["-af","volumedetect"] if a else []),"-f","null","-"],args.scan_timeout)
        if scan["returncode"]!=0:
            errors.append("scan")
        else:
            scan={"returncode":0,"candidate_flags":[x.strip() for x in scan["stderr"].splitlines() if any(t in x for t in ("black_start:","freeze_start:","freeze_end:","mean_volume:","max_volume:"))]}
    return {"technical_pass":not errors,"failed_checks":errors,"sha256":digest(p),"video":v,"audio":a,"duration":duration if math.isfinite(duration) else None,"fps":fps,"scan":scan,"semantic_review_required":True}

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("inspect")
    a.add_argument("--root",required=True)
    a.add_argument("--model-dir")
    a.add_argument("--manifest")
    a.add_argument("--hash",action="store_true")
    a.add_argument("--url",default="http://127.0.0.1:8188")
    a.add_argument("--ffmpeg",default="ffmpeg")
    a.add_argument("--ffprobe",default="ffprobe")
    b=sub.add_parser("run")
    b.add_argument("--project",required=True)
    b.add_argument("--phase",choices=["sample","full"],required=True)
    b.add_argument("--confirm",action="store_true")
    b.add_argument("--retry-failed",action="store_true")
    b.add_argument("--url",default="http://127.0.0.1:8188")
    b.add_argument("--timeout",type=float,default=5400)
    b.add_argument("--poll",type=float,default=5)
    c=sub.add_parser("qa")
    c.add_argument("media")
    c.add_argument("--seconds",type=float)
    c.add_argument("--width",type=int)
    c.add_argument("--height",type=int)
    c.add_argument("--fps",type=float)
    c.add_argument("--tolerance",type=float,default=.2)
    c.add_argument("--require-audio",action="store_true")
    c.add_argument("--scan",action="store_true")
    c.add_argument("--scan-timeout",type=float,default=1800)
    c.add_argument("--ffmpeg",default="ffmpeg")
    c.add_argument("--ffprobe",default="ffprobe")
    args=ap.parse_args(argv)
    try:
        result={"inspect":inspect,"run":run,"qa":qa}[args.cmd](args)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 2 if args.cmd=="qa" and not result["technical_pass"] else 0
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr)
        return 1
if __name__=="__main__":
    sys.exit(main())
