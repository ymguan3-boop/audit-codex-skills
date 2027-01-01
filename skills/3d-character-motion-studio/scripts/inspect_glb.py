#!/usr/bin/env python3
"""Read-only structural GLB inspection. Does not render or validate skin deformation."""
import argparse, hashlib, json, math, struct
from pathlib import Path

def inspect(path, require_animation=False):
    raw=Path(path).read_bytes()
    if len(raw)<20: raise ValueError("truncated GLB")
    magic,version,length=struct.unpack_from("<4sII",raw)
    if magic!=b"glTF" or version!=2 or length!=len(raw): raise ValueError("invalid GLB v2 header")
    p=12; chunks={}
    while p<len(raw):
        if p+8>len(raw): raise ValueError("truncated chunk header")
        n,t=struct.unpack_from("<II",raw,p);p+=8
        if n%4 or p+n>len(raw) or t in chunks: raise ValueError("invalid chunk")
        chunks[t]=raw[p:p+n];p+=n
    if 0x4E4F534A not in chunks: raise ValueError("missing JSON chunk")
    doc=json.loads(chunks[0x4E4F534A].decode("utf-8").rstrip(" \t\r\n\x00"))
    data=chunks.get(0x004E4942,b"")
    buffers=doc.get("buffers",[]);views=doc.get("bufferViews",[]);acc=doc.get("accessors",[])
    if not isinstance(doc,dict) or doc.get("asset",{}).get("version")!="2.0": raise ValueError("invalid asset JSON")
    if any("uri" in b for b in buffers):raise ValueError("external buffer not inspected (never fetched)")
    if len(buffers)>1 or (buffers and (buffers[0]["byteLength"]>len(data) or len(data)-buffers[0]["byteLength"]>3)):raise ValueError("BIN length mismatch")
    def ix(seq,idx,kind):
        if not isinstance(idx,int) or not 0<=idx<len(seq):raise ValueError("invalid "+kind+" index")
        return seq[idx]
    for v in views:
        b=ix(buffers,v["buffer"],"buffer")
        off=v.get("byteOffset",0);n=v["byteLength"]
        if off<0 or n<0 or off+n>b["byteLength"]:raise ValueError("bufferView out of bounds")
    def times(k):
        a=ix(acc,k,"accessor")
        if a.get("sparse") or a.get("componentType")!=5126 or a.get("type")!="SCALAR":raise ValueError("unsupported or invalid animation time accessor")
        v=ix(views,a["bufferView"],"bufferView")
        n=a["count"];off=v.get("byteOffset",0)+a.get("byteOffset",0);step=v.get("byteStride",4)
        if n<1 or step<4 or off<v.get("byteOffset",0) or off+(n-1)*step+4>v.get("byteOffset",0)+v["byteLength"]:raise ValueError("animation time accessor out of bounds")
        x=[struct.unpack_from("<f",data,off+i*step)[0] for i in range(n)]
        if any(not math.isfinite(t) or t<0 for t in x) or any(b<=a for a,b in zip(x,x[1:])):raise ValueError("non-monotonic animation time")
        return x
    nodes=doc.get("nodes",[]);meshes=doc.get("meshes",[]);skins=doc.get("skins",[])
    for sk in skins:
        for j in sk.get("joints",[]):ix(nodes,j,"joint")
    animations=[]
    for an in doc.get("animations",[]):
        sam=an.get("samplers",[]);ch=an.get("channels",[]);dur=[];kinds={};samples=[]
        for c in ch:
            s=ix(sam,c["sampler"],"sampler");t=c["target"]
            ix(nodes,t["node"],"channel node")
            ix(acc,s["output"],"animation output")
            ts=times(s["input"]);dur.append(ts[-1]);samples.append(len(ts));kinds[t["path"]]=kinds.get(t["path"],0)+1
        animations.append({"name":an.get("name",""),"duration_seconds":round(max(dur,default=0),6),"channel_count":len(ch),"paths":kinds,"min_time_samples":min(samples,default=0),"max_time_samples":max(samples,default=0)})
    if require_animation and not any(a["channel_count"] for a in animations):raise ValueError("no animation channels")
    triangles=0
    for m in meshes:
        for prim in m.get("primitives",[]):
            if prim.get("mode",4)==4:
                a=ix(acc,prim["indices"] if "indices" in prim else prim["attributes"]["POSITION"],"primitive accessor")
                triangles+=a["count"]//3
    return {"file":Path(path).name,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"nodes":len(nodes),"meshes":len(meshes),"triangles":triangles,"skin_count":len(skins),"unique_joint_count":len({j for sk in skins for j in sk.get("joints",[])}),"animation_count":len(animations),"animations":animations,"scope":"structural and animation time checks only, not geometry deformation/collision/render or art approval"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("glb");p.add_argument("--require-animation",action="store_true");args=p.parse_args()
    try: print(json.dumps(inspect(args.glb,args.require_animation),ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError,IndexError,TypeError,struct.error) as e:p.exit(1,"GLB check failed: "+str(e)+"\n")
if __name__=="__main__":main()
