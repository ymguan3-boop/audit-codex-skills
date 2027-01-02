#!/usr/bin/env python3
"""Read-only inventory of explicitly chosen game directory; stage selected exact files into editor copy.
No private credentials, arbitrary network, source overwrite, or external dependency."""
import argparse, json, hashlib, pathlib, shutil, struct, zipfile
SUFFIXES={'.glb','.vrm','.nekoanim','.fbx'}
MAX_SIZE=256*1024*1024
SKIP={'.git','.codex','.agents','node_modules','__pycache__','.env','review-roles','dist-neko','neko-zh-tw'}
def sha(p):
    x=hashlib.sha256()
    with p.open('rb') as f:
        for part in iter(lambda:f.read(1024*1024),b''): x.update(part)
    return x.hexdigest()
def metadata(p):
    suffix=p.suffix.lower()
    if suffix in ('.glb','.vrm'):
        with p.open('rb') as f:
            h=f.read(20)
            if len(h)!=20: raise ValueError('Invalid GLB header')
            magic, ver, total, length, typ=struct.unpack('<4sIIII',h)
            if magic!=b'glTF' or ver!=2 or total!=p.stat().st_size or typ!=0x4e4f534a or length>16*1024*1024: raise ValueError('Invalid or oversized GLB JSON')
            raw=json.loads(f.read(length).decode('utf-8').rstrip('\0 '))
        if any('uri' in x and not str(x['uri']).startswith('data:') for x in [*(raw.get('buffers',[])),*(raw.get('images',[]))]): raise ValueError('external resource; make a self-contained GLB')
        animations=[{'index':i,'name':a.get('name') or f'Animation {i+1}','channels':len(a.get('channels',[])),'morph_channels':sum(ch.get('target',{}).get('path')=='weights' for ch in a.get('channels',[]))} for i,a in enumerate(raw.get('animations',[]))]
        return {'rigged':bool(raw.get('skins')),'bones':sum(len(s.get('joints',[])) for s in raw.get('skins',[])),'clips':animations,'count':len(animations),'status':'ready' if raw.get('skins') else 'no skeleton'}
    if suffix=='.nekoanim':
        with zipfile.ZipFile(p) as z:
            infos=z.infolist()
            if len(infos)>1024 or sum(i.file_size for i in infos)>MAX_SIZE*2: raise ValueError('project archive too large')
            info=z.getinfo('project.json')
            if info.file_size>16*1024*1024: raise ValueError('oversized project manifest')
            raw=json.loads(z.read(info))
        if raw.get('format')!='neko-animation':raise ValueError('not a Neko project')
        clips=[{'index':i,'name':a.get('name'),'clip_id':a.get('id'),'frames':a.get('length'),'fps':a.get('fps'),'morph_tracks':sum(k.endswith('|w') for k in a.get('tracks',{}))} for i,a in enumerate(raw.get('clips',[]))]
        return {'rigged':None,'clips':clips,'count':len(clips),'status':'ready; verify after loading'}
    return {'rigged':None,'clips':None,'count':None,'status':'FBX requires editor import check; do not guess'}
def inventory(root):
    root=root.resolve(strict=True)
    if not root.is_dir():raise ValueError('project directory required')
    result=[]
    for p in sorted(root.rglob('*')):
        if p.is_symlink() or not p.is_file() or p.suffix.lower() not in SUFFIXES:continue
        if any(x in SKIP or x.startswith('.') for x in p.relative_to(root).parts):continue
        if not p.resolve().is_relative_to(root) or p.stat().st_size>MAX_SIZE:continue
        try: d=metadata(p)
        except (ValueError,OSError,KeyError,zipfile.BadZipFile) as e:d={'status':'blocked: '+str(e),'clips':None,'count':None,'rigged':None}
        h=sha(p)
        result.append({'id':h[:16],'path':p.relative_to(root).as_posix(),'label':p.stem,'sha256':h,'bytes':p.stat().st_size,**d})
        if len(result)>500: raise ValueError('Too many candidate assets; choose a narrower character directory')
    return result
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('project',type=pathlib.Path)
    ap.add_argument('--stage',type=pathlib.Path,help='existing dedicated build editor directory, never the game directory')
    ap.add_argument('--select',action='append',default=[],help='accepted candidate ID(s); required to stage')
    a=ap.parse_args(); root=a.project.resolve(strict=True); rows=inventory(root)
    if not a.stage:
        print(json.dumps({'project':str(root),'roles':rows},ensure_ascii=False,indent=2));return
    out=a.stage.resolve(strict=True)
    if out==root or not (out/'index.html').is_file() or not a.select:ap.error('use distinct editor build directory and selected IDs')
    if (out/'role-catalog.json').exists():ap.error('catalog exists; use new workspace rather than overwriting')
    candidates={x['id']:x for x in rows}
    selected=[candidates[x] for x in dict.fromkeys(a.select)]
    if any(x['status'].startswith('blocked') or x.get('rigged') is False for x in selected):ap.error('invalid or unrigged candidate')
    d=out/'review-roles';d.mkdir(exist_ok=False); catalog=[]
    for x in selected:
        src=(root/x['path']).resolve(strict=True); assert src.is_relative_to(root)
        name=x['id']+src.suffix.lower(); dest=d/name
        if dest.exists() or dest.is_symlink():raise FileExistsError(dest)
        shutil.copyfile(src,dest)
        if sha(dest)!=x['sha256']:raise ValueError('copied hash mismatch')
        catalog.append({'id':x['id'],'label':x['label'],'file':'review-roles/'+name,'fileName':src.name,'sha256':x['sha256'],'clips':x['clips']})
    (out/'role-catalog.json').write_text(json.dumps({'roles':catalog},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'catalog':str(out/'role-catalog.json'),'roles':catalog},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
