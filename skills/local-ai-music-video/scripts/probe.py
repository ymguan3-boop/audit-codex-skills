"""Read-only hardware and software inventory; never installs or queues work."""
import argparse, json, os, pathlib, platform, shutil, subprocess, sys, urllib.request, urllib.parse

MODELS = {
    "diffusion_models": ["qwen_image_edit_2511_fp8mixed.safetensors", "minimax_h3_ref2va_pruned_int8_convrot.safetensors"],
    "text_encoders": ["qwen_2.5_vl_7b_fp8_scaled.safetensors", "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"],
    "vae": ["qwen_image_vae.safetensors", "minimax_h3_video_vae_int8_convrot.safetensors", "minimax_h3_audio_vae_fp32.safetensors"],
    "loras": ["minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"],
}
GIB = 1024 ** 3

def run(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=20)
        return p.stdout.strip() if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None

def ram():
    try:
        if os.name == "nt":
            import ctypes
            class MEM(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("total","available","page","availpage","virtual","availvirtual","extended")]
            m = MEM()
            m.length = ctypes.sizeof(m)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return {"total_gib": round(m.total/GIB,2), "available_gib": round(m.available/GIB,2)}
        return {"total_gib": round(os.sysconf("SC_PHYS_PAGES")*os.sysconf("SC_PAGE_SIZE")/GIB,2),
                "available_gib": round(os.sysconf("SC_AVPHYS_PAGES")*os.sysconf("SC_PAGE_SIZE")/GIB,2)}
    except (OSError, ValueError, AttributeError):
        return {}

def gpu():
    raw = run(["nvidia-smi","--query-gpu=name,driver_version,memory.total,memory.free","--format=csv,noheader,nounits"])
    rows = []
    for line in (raw or "").splitlines():
        try:
            name, driver, total, free = [x.strip() for x in line.split(",")]
            rows.append({"name":name, "driver":driver, "total_mib":int(total), "free_mib":int(free)})
        except ValueError:
            pass
    return rows

def version(p):
    raw = run([p,"-version"]) if p else None
    return raw.splitlines()[0] if raw else None

def packages(python):
    code = """import importlib.metadata as m,json,sys
r={'python':sys.version.split()[0]}
for k in ['torch','Pillow','numpy','scipy','safetensors','transformers','accelerate']:
 try:r[k]=m.version(k)
 except m.PackageNotFoundError:r[k]=None
print(json.dumps(r))"""
    try:
        return json.loads(run([python, "-B", "-c", code]) or "{}")
    except ValueError:
        return {}

def model_files(root, models_root=None):
    result = {}
    for kind, names in MODELS.items():
        for name in names:
            base = pathlib.Path(models_root) if models_root else (pathlib.Path(root) / "models" if root else None)
            p = base / kind / name if base else None
            try:
                result[name] = {"found": p.is_file(), "bytes": p.stat().st_size if p.is_file() else 0} if p else {"found":False, "bytes":0}
            except OSError:
                result[name] = {"found":False,"bytes":0}
    return result

def loopback(url):
    u = urllib.parse.urlparse(url)
    return u.scheme == "http" and u.hostname in ("127.0.0.1","localhost","::1") and not (u.username or u.password or u.query or u.fragment or u.path not in ("","/"))

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def schema_summary(obj):
    def options(node):
        fields = obj.get(node,{}).get("input",{}).get("required",{})
        r = []
        for spec in fields.values():
            if isinstance(spec,list) and spec and isinstance(spec[0],list):
                r.extend(str(s) for s in spec[0])
        return r
    loaders = {"diffusion_models":"UNETLoader", "text_encoders":"CLIPLoader", "vae":"VAELoader", "loras":"LoraLoaderModelOnly"}
    return {
        "nodes": {n:n in obj for n in ("UNETLoader","CLIPLoader","VAELoader","LoadAudio","MiniMaxH3ReferenceToVideo","MiniMaxH3AddGuide","KSampler","BasicScheduler")},
        "required_model_options": {name:any(x == name or x.replace("\\","/").split("/")[-1] == name for x in options(loaders[k])) for k, names in MODELS.items() for name in names},
    }

def comfy(url):
    if not url:
        return {"checked":False}
    if not loopback(url):
        return {"checked":False,"error":"Only plain HTTP loopback root is allowed"}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        def get(endpoint):
            with opener.open(url.rstrip("/") + endpoint, timeout=8) as h:
                data = h.read(24 * 1024 * 1024 + 1)
                if len(data) > 24 * 1024 * 1024:
                    raise ValueError("response too large")
                return json.loads(data)
        get("/system_stats")
        return {"checked":True, "reachable":True, **schema_summary(get("/object_info"))}
    except (OSError, ValueError) as e:
        return {"checked":True, "reachable":False, "error":type(e).__name__}

def assess(report, profile):
    concern = []
    py = report["packages"]
    if not report["ffmpeg"] or not report["ffprobe"]:
        concern.append("FFmpeg/ffprobe unavailable")
    if not all(py.get(k) for k in ("Pillow","numpy","scipy")):
        concern.append("Post-production Python dependencies unconfirmed")
    if profile in ("music","full") and not report["ace_code_present"]:
        concern.append("ACE-Step installation unconfirmed (not required when preserving provided soundtrack)")
    if profile == "full":
        if max((g["total_mib"] for g in report["nvidia_gpu"]),default=0) < 16000:
            concern.append("Below demonstrated local GPU tier; benchmark an authorized lower-resource workflow")
        if report["nvidia_gpu"] and max(g["free_mib"] for g in report["nvidia_gpu"]) < 12000:
            concern.append("Low currently free VRAM; wait for existing GPU workload or review safe offload before testing")
        if report["ram"].get("total_gib",0) < 60:
            concern.append("Below demonstrated RAM tier")
        if report["disk_free_gib"] < 100:
            concern.append("Less than suggested 100 GiB workspace headroom; assess actual downloads/cache")
        if not py.get("torch"):
            concern.append("Torch package unconfirmed")
        if not report["comfy"].get("reachable"):
            concern.append("ComfyUI API unconfirmed")
        elif not all(report["comfy"]["nodes"].values()) or not all(report["comfy"]["required_model_options"].values()):
            concern.append("Expected runtime nodes/model options differ; inspect real schemas and compatible loaders")
        if any(not x["found"] or x["bytes"] == 0 for x in report["models"].values()):
            concern.append("Some reference-model files not found under standard folders; check extra model paths")
    return {"profile":profile,"preflight_concerns":concern,"inference_tested":False,"authorization_and_license_checked":False,"status":"needs_review" if concern else "inventory_clear_not_runtime_validated"}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile", choices=["edit","music","full"], default="full")
    p.add_argument("--workspace", default=".")
    p.add_argument("--python", default=sys.executable)
    p.add_argument("--ffmpeg", default=shutil.which("ffmpeg"))
    p.add_argument("--ffprobe", default=shutil.which("ffprobe"))
    p.add_argument("--comfy-root")
    p.add_argument("--models-root",help="Optional explicit shared model directory; avoids false negatives when using extra_model_paths.yaml")
    p.add_argument("--comfy-url")
    p.add_argument("--ace-root")
    p.add_argument("--font")
    a = p.parse_args()
    try:
        free = round(shutil.disk_usage(a.workspace).free/GIB,2)
    except OSError as e:
        p.error("workspace must exist and be accessible")
    ace = pathlib.Path(a.ace_root) if a.ace_root else None
    report = {"os":platform.system(),"os_release":platform.release(),"cpu": platform.processor() or platform.machine(),
              "logical_cpu":os.cpu_count(), "ram":ram(),"disk_free_gib":free, "nvidia_gpu":gpu(),
              "packages":packages(a.python),"ffmpeg":version(a.ffmpeg),"ffprobe":version(a.ffprobe),
              "comfy":comfy(a.comfy_url),"models":model_files(a.comfy_root,a.models_root),
              "ace_code_present": bool(ace and ace.is_dir() and any((ace/n).exists() for n in ("pyproject.toml","acestep","requirements.txt"))),
              "font_file_present":bool(a.font and pathlib.Path(a.font).is_file())}
    report["assessment"] = assess(report,a.profile)
    print(json.dumps(report,ensure_ascii=True,indent=2))
if __name__ == "__main__":
    main()
