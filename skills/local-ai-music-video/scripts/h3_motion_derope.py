#!/usr/bin/env python3
"""Local H3 MAINodes restricted C workflow. No automatic downloads, launch, or interruption.
Run in the existing approved Python environment. Only a separately started loopback server is used.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
RESOURCE = SKILL / 'resources' / 'h3-motionlab-gpl'
EXAMPLE = SKILL / 'examples' / 'h3-derope-baseline.api.json'
NODE_SHA256 = '5e29e517868843b11e616ab6cb9adc125dc8f86b97a50fef42ccae3aac85b179'
NODES = {'DotH3DeropeSigmas', 'DotH3UniformSmear', 'DotH3V2VInit', 'DotH3ExactRecover'}
FORBIDDEN = {'H3JerkOracle','MAIRenderPreset','H3TimeSmear','H3TrajectoryLoad','H3LatentBank','H3AnyFlow2LoRA'}
SAFE_REF = re.compile(r'^[A-Za-z0-9_-]+\.png$')


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def dump_new(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as out:
        json.dump(value, out, indent=2, ensure_ascii=False)
        out.write('\n')


def node(kind, **inputs):
    return {'class_type': kind, 'inputs': inputs}


def validate_baseline(graph):
    """Only this exact tested schema/model family and limited clip dimensions.
    Whitelist every node and link; no arbitrary graph is executable by this helper.
    """
    template = read_json(EXAMPLE)
    if not isinstance(graph, dict) or graph.keys() != template.keys():
        raise ValueError('Use the provided H3 API baseline schema, not a GUI/foreign graph.')
    allowed_changes = {'5': {'image'}, '6': {'prompt', 'width', 'height'}, '12': {'noise_seed'}}
    for key, expected in template.items():
        actual = graph[key]
        if not isinstance(actual, dict) or set(actual) != {'class_type','inputs'} or actual['class_type'] != expected['class_type'] or not isinstance(actual['inputs'],dict):
            raise ValueError(f'Unexpected node {key}')
        if actual['inputs'].keys() != expected['inputs'].keys():
            raise ValueError(f'Unexpected node inputs {key}')
        for field, value in expected['inputs'].items():
            if field not in allowed_changes.get(key, set()) and actual['inputs'][field] != value:
                raise ValueError(f'Unsupported node value {key}.{field}; review a new workflow separately.')
    i = graph['6']['inputs']
    if (i['width'],i['height']) not in [(512,832),(832,480)]:
        raise ValueError('Bounded 512x832 measured C or 832x480 candidate only; validate other sizes separately.')
    if not isinstance(i['prompt'],str) or not (1 <= len(i['prompt']) <= 5000):
        raise ValueError('Supply a local original prompt up to 5000 characters.')
    ref = graph['5']['inputs']['image']
    if not isinstance(ref,str) or not SAFE_REF.fullmatch(ref):
        raise ValueError('Use a simple ASCII PNG basename inside the isolated input directory.')
    seed = graph['12']['inputs']['noise_seed']
    if type(seed) is not int or not 0 <= seed < 2**63-1:
        raise ValueError('Use an integer seed 0..2**63-2.')
    return graph


def make_graphs(base):
    """Same stage 1 nodes for cache reuse. Stage 2 noise seed is shared by B and C."""
    a = copy.deepcopy(validate_baseline(base))
    seed = a['12']['inputs']['noise_seed'] + 1
    b = copy.deepcopy(a); b.pop('16'); b.pop('17')
    b['20'] = node('DotH3DeropeSigmas', model=['8',0], sigmas=['11',0], inject=.48)
    b['21'] = node('RandomNoise', noise_seed=seed)
    b['22'] = node('SamplerCustomAdvanced', noise=['21',0], guider=['9',0], sampler=['10',0], sigmas=['20',0], latent_image=['13',0])
    b['23'] = node('VAEDecode', samples=['22',0], vae=['3',0])
    b['24'] = node('CreateVideo', images=['23',0], fps=24, bit_depth=8)
    b['25'] = node('SaveVideo', video=['24',0], filename_prefix='B_sigma_redraw', format='auto', codec='auto')
    c = copy.deepcopy(a); c.pop('16'); c.pop('17')
    c['20'] = copy.deepcopy(b['20']); c['21'] = copy.deepcopy(b['21'])
    c['30'] = node('DotH3UniformSmear', images=['14',0], dilation=2)
    c['31'] = node('VAEEncode', pixels=['30',0], vae=['3',0])
    c['32'] = node('DotH3V2VInit', samples=['31',0], length=['30',2])
    c['33'] = copy.deepcopy(c['6']); c['33']['inputs']['length'] = ['30',2]
    c['34'] = node('MiniMaxH3AddGuide', positive=['33',0], latent=['33',1], frame_idx=0, vae=['3',0], image=['5',0])
    c['35'] = node('BasicGuider', model=['8',0], conditioning=['34',0])
    c['36'] = node('SamplerCustomAdvanced', noise=['21',0], guider=['35',0], sampler=['10',0], sigmas=['20',0], latent_image=['32',0])
    c['37'] = node('VAEDecode', samples=['36',0], vae=['3',0])
    c['38'] = node('DotH3ExactRecover', images=['37',0], hold_map=['30',1])
    c['39'] = node('CreateVideo', images=['38',0], fps=24, bit_depth=8)
    c['40'] = node('SaveVideo', video=['39',0], filename_prefix='C_motionlab_uniform', format='auto', codec='auto')
    return {'A':(a,'17'), 'B':(b,'25'), 'C':(c,'40')}


def normalized_sha(path):
    return hashlib.sha256(Path(path).read_text(encoding='utf8').encode('utf8')).hexdigest()


def stage(base):
    """Create an entirely new isolated base; reject existing directories and links."""
    base = Path(base).absolute()
    if base.exists() or base.is_symlink() or base.parent.resolve() != base.parent:
        raise ValueError('Choose a new isolated directory under an existing real parent (not a symlink).')
    if not base.parent.is_dir():
        raise ValueError('Isolated parent directory must already exist.')
    if normalized_sha(RESOURCE/'__init__.py') != NODE_SHA256:
        raise ValueError('Reviewed node SHA256 differs; stop.')
    dest = base/'custom_nodes'/'dot-mainodes-reviewed'
    dest.mkdir(parents=True)
    for filename in ('__init__.py','LICENSE','NOTICE.txt'):
        shutil.copyfile(RESOURCE/filename, dest/filename)
    for name in ('input','output','user','temp','models'):
        (base/name).mkdir()
    return base


def base_url(port):
    if type(port) is not int or not (1024 <= port <= 65535) or port == 8188:
        raise ValueError('Use a distinct loopback-only port, not the existing 8188.')
    return f'http://127.0.0.1:{port}'


# Avoid proxy use or redirects for local-only requests.
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect refused for local-only workflow')

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


def request(url, route, payload=None, timeout=15):
    body = None if payload is None else json.dumps(payload).encode('utf8')
    with OPENER.open(urllib.request.Request(url+route,data=body,headers={'Content-Type':'application/json'}),timeout=timeout) as response:
        return json.load(response)


def idle(queue):
    return not queue['queue_running'] and not queue['queue_pending']


def gpu_stats():
    raw = subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu','--format=csv,noheader,nounits'],text=True,timeout=10).strip().splitlines()
    if len(raw)!=1:
        raise ValueError('Only one visible GPU supported by this benchmark; review multi-GPU separately.')
    return [int(x.strip()) for x in raw[0].split(',')]


def verify_whitelist(obj, graphs):
    if not NODES <= obj.keys() or FORBIDDEN & obj.keys():
        raise ValueError('Isolated exact-node whitelist missing or unexpected full upstream pack found.')
    if any(obj[k].get('python_module') != 'custom_nodes.dot-mainodes-reviewed' for k in NODES):
        raise ValueError('Unexpected reviewed node provenance.')
    if any('custom_nodes.' in str(v.get('python_module','')) and k not in NODES for k,v in obj.items()):
        raise ValueError('Other custom nodes registered; use a clean isolated service.')
    required = {v['class_type'] for graph,_ in graphs.values() for v in graph.values()}
    if not required <= obj.keys():
        raise ValueError(f'Missing runtime classes {sorted(required-obj.keys())}')
    model_names = [('UNETLoader','unet_name',graphs['A'][0]['1']['inputs']['unet_name']),('CLIPLoader','clip_name',graphs['A'][0]['2']['inputs']['clip_name']),('VAELoader','vae_name',graphs['A'][0]['3']['inputs']['vae_name']),('VAELoader','vae_name',graphs['A'][0]['4']['inputs']['vae_name']),('LoraLoaderModelOnly','lora_name',graphs['A'][0]['8']['inputs']['lora_name'])]
    for cls,field,value in model_names:
        schema = obj[cls]['input']['required'][field]
        if value not in schema[0]:
            raise ValueError(f'Missing existing verified {value}; do not download automatically.')


def verify_staged_base(base, graph):
    base = Path(base).resolve(strict=True)
    owned = base/'custom_nodes'/'dot-mainodes-reviewed'/'__init__.py'
    if not owned.resolve().is_relative_to(base) or normalized_sha(owned) != NODE_SHA256:
        raise ValueError('Isolated node hash mismatch.')
    png = base/'input'/graph['5']['inputs']['image']
    if not png.is_file() or not png.resolve().is_relative_to(base/'input'):
        raise ValueError('Provide the authorized PNG inside isolated input first.')
    with png.open('rb') as inp:
        if inp.read(8) != b'\x89PNG\r\n\x1a\n':
            raise ValueError('Only authorized PNG data is supported.')
    return base


def preflight(base, port, graphs):
    # Only local device, no package installation or network calls outside loopback.
    import psutil
    base = verify_staged_base(base, graphs['A'][0]); url=base_url(port)
    # Existing ordinary service, if present, must not be busy. Never interrupt it.
    try:
        q=request('http://127.0.0.1:8188','/queue',timeout=3)
    except urllib.error.URLError as exc:
        if not isinstance(exc.reason, ConnectionRefusedError):
            raise ValueError('Existing 8188 service status uncertain; stop and verify before running.') from exc
        q=None
    if q is not None and not idle(q):
        raise ValueError('Existing ComfyUI work pending; wait; no interruption.')
    obj=request(url,'/object_info'); verify_whitelist(obj,graphs)
    if not idle(request(url,'/queue')):
        raise ValueError('Isolated queue busy; wait; no interruption.')
    ram=psutil.virtual_memory().available/1024**3
    used,free,util=gpu_stats()
    # Conservative guard from the measured case; no guarantees of later availability.
    if free < 6656 or ram < 36:
        raise ValueError(f'Insufficient free resources for measured C: GPU {free} MiB, RAM {ram:.2f} GiB. Stop; do not install more models.')
    return {'url':url,'gpu_used_mib':used,'gpu_free_mib':free,'gpu_util_pct':util,'ram_available_gib':ram,'isolated_base':str(base)}


def run(base, port, graphs, report_dir, variants, ffprobe, timeout):
    """Serial local prompt run. No launch, interrupt, retry, upload, or file overwrite."""
    import psutil
    state=preflight(base,port,graphs); url=state['url']; base=Path(base).resolve()
    report_dir=Path(report_dir); report_dir.mkdir(exist_ok=False)
    dump_new(report_dir/'preflight.json',state)
    results=[]
    for label in variants:
        if not idle(request(url,'/queue')):
            raise ValueError('Queue busy; preserve completed/pending outputs.')
        graph,outid=graphs[label]; dump_new(report_dir/(label+'.api.json'),graph)
        start=time.monotonic(); pid=request(url,'/prompt',{'prompt':graph,'client_id':'reviewed-h3-motionlab'})['prompt_id']
        dump_new(report_dir/(label+'.prompt.json'),{'prompt_id':pid,'started':time.time()})
        samples=[]; row=None
        while time.monotonic()-start < timeout:
            samples.append([round(time.monotonic()-start,3),*gpu_stats(),round(psutil.virtual_memory().available/1024**3,3)])
            history=request(url,'/history/'+pid)
            if pid in history:
                row=history[pid];break
            # Stop monitoring, preserve live server/ID. Never interrupt on behalf of user.
            if samples[-1][-1] < 1.0:
                dump_new(report_dir/(label+'.telemetry.json'),samples)
                raise RuntimeError('RAM critically low; report promptly, inspect live prompt before any decision; do not resubmit.')
            time.sleep(2)
        dump_new(report_dir/(label+'.telemetry.json'),samples)
        if row is None:
            raise TimeoutError(f'Prompt {pid} still unverified; inspect history; do not resubmit.')
        dump_new(report_dir/(label+'.history.json'),row)
        if row['status']['status_str']!='success':
            raise RuntimeError(f'{label} failed; see saved history. Preserve previous results.')
        out=row['outputs'][outid]['images'][0]
        src=(base/'output'/out['subfolder']/out['filename']).resolve(strict=True)
        if not src.is_relative_to(base/'output') or src.suffix.lower()!='.mp4':
            raise ValueError('Unexpected output location or codec container.')
        probe=json.loads(subprocess.check_output([str(ffprobe),'-v','error','-show_streams','-show_format','-of','json',str(src)],timeout=30))
        v=next(s for s in probe['streams'] if s['codec_type']=='video'); dims=graphs['A'][0]['6']['inputs']
        if (v['width'],v['height'],int(v.get('nb_frames',0))) != (dims['width'],dims['height'],56):
            raise ValueError('Output geometry/frame-count mismatch; preserve for QA, do not call accepted.')
        msg=dict(row['status']['messages']); result={'variant':label,'output':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'frames':56,'duration':float(probe['format']['duration']),'workflow_seconds':(msg['execution_success']['timestamp']-msg['execution_start']['timestamp'])/1000,'wall_seconds':time.monotonic()-start,'sampled_peak_total_gpu_mib':max(s[1] for s in samples),'min_available_ram_gib':min(s[-1] for s in samples),'cached_nodes':msg.get('execution_cached',{}).get('nodes',[])}
        dump_new(report_dir/(label+'.result.json'),result);results.append(result)
    dump_new(report_dir/'results.json',results)
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    st=sub.add_parser('stage');st.add_argument('--isolated-base',type=Path,required=True)
    for command in ('prepare','preflight','run'):
        q=sub.add_parser(command);q.add_argument('--baseline',type=Path,required=True)
        if command=='prepare':q.add_argument('--output-dir',type=Path,required=True)
        if command!='prepare':q.add_argument('--isolated-base',type=Path,required=True);q.add_argument('--port',type=int,default=8192)
        if command=='run':
            q.add_argument('--report-dir',type=Path,required=True);q.add_argument('--ffprobe',type=Path,required=True);q.add_argument('--variants',nargs='+',choices=['A','B','C'],default=['A','C']);q.add_argument('--timeout',type=int,default=1800)
    args=p.parse_args()
    if args.command=='stage':print(stage(args.isolated_base));return
    graphs=make_graphs(read_json(args.baseline))
    if args.command=='prepare':
        args.output_dir.mkdir(exist_ok=False)
        for key,(graph,_) in graphs.items():dump_new(args.output_dir/(key+'.api.json'),graph)
        print(args.output_dir);return
    if args.command=='preflight':print(json.dumps(preflight(args.isolated_base,args.port,graphs),indent=2));return
    if args.variants[0]!='A' or len(set(args.variants))!=len(args.variants):
        raise ValueError('Run A first followed by unique requested variants; no blind reruns.')
    print(json.dumps(run(args.isolated_base,args.port,graphs,args.report_dir,args.variants,args.ffprobe,args.timeout),indent=2))

if __name__=='__main__':
    main()

