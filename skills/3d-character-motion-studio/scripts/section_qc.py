#!/usr/bin/env python3
"""Read-only game-art mesh section QC; evaluated triangles, not skeletal guesses.

JSON: {"frames":[{"frame":0,"vertices":[[x,y,z],...],"triangles":[[i,j,k],...],
 "axis":{"start":[x,y,z],"end":[x,y,z],"width_hint":[x,y,z]}}]}.
Shared triangles/axis may instead be at document level. Coordinates in a consistent
world space and common unit. NPZ supports vertices (F,V,3), triangles (T,3) or
(F,T,3), axis_start/axis_end (3,) or (F,3), optional width_hint and frame_indices.
NPZ needs an already installed NumPy; JSON uses only Python standard library.
Only envelope measures; no anatomical, collision, or motion-performance claim.
"""
import argparse
import json
import math
from collections import defaultdict
from itertools import product
from pathlib import Path


def sub(a, b): return tuple(x-y for x, y in zip(a, b))
def add(a, b): return tuple(x+y for x, y in zip(a, b))
def mul(a, s): return tuple(x*s for x in a)
def dot(a, b): return sum(x*y for x, y in zip(a, b))
def norm(a): return math.sqrt(dot(a, a))
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def unit(a):
    n = norm(a)
    if n <= 1e-12: raise ValueError("zero axis or width direction")
    return mul(a, 1/n)


def vec3(x):
    if len(x) != 3 or not all(math.isfinite(float(a)) for a in x):
        raise ValueError("expected a finite three-dimensional coordinate")
    return tuple(map(float, x))


def basis(axis):
    start, end = vec3(axis['start']), vec3(axis['end'])
    longitudinal = unit(sub(end, start))
    # Prefer explicit artist/rig width vector (in the same world space).
    hint = vec3(axis['width_hint']) if 'width_hint' in axis else min(
        ((1,0,0),(0,1,0),(0,0,1)), key=lambda v: abs(dot(v, longitudinal)))
    width = unit(sub(hint, mul(longitudinal, dot(hint, longitudinal))))
    return start, end, longitudinal, width, cross(longitudinal, width)


def polygon_area(points):
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(points,points[1:]+points[:1])))/2


def inside_origin(points):
    inside = False
    for a,b in zip(points,points[1:]+points[:1]):
        if (a[1] > 0) != (b[1] > 0) and a[0] + (b[0]-a[0])*(-a[1])/(b[1]-a[1]) > 0:
            inside = not inside
    return inside


def proper_intersection(a,b,c,d,eps):
    def orient(x,y,z): return (y[0]-x[0])*(z[1]-x[1])-(y[1]-x[1])*(z[0]-x[0])
    p,q,r,s = orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
    return ((p>eps and q<-eps) or (p<-eps and q>eps)) and ((r>eps and s<-eps) or (r<-eps and s>eps))


def section(vertices, triangles, axis, fraction, *, tolerance=1e-6,
            max_gap=80.0, max_center_offset=None, max_radius=None):
    """Measure only a single eligible *closed* contour. Explicitly flag uncertainty."""
    if not 0 < fraction < 1 or tolerance <= 0:
        raise ValueError("fraction must be inside (0,1), tolerance must be positive")
    start,end,ax,x,y = basis(axis)
    center=add(start,mul(sub(end,start),fraction))
    local=[(dot(sub(v,center),x),dot(sub(v,center),y),dot(sub(v,center),ax)) for v in map(vec3,vertices)]
    points=[]; cells=defaultdict(list); edges=set(); coplanar=0; ambiguous=0
    def weld(p):
        cell=tuple(math.floor(v/tolerance) for v in p)
        for dx,dy in product((-1,0,1),repeat=2):
            for i in cells[(cell[0]+dx,cell[1]+dy)]:
                if norm(sub(points[i], p)) <= tolerance: return i
        i=len(points); points.append(p); cells[cell].append(i); return i
    for t in triangles:
        if len(t)!=3 or any(int(i)!=i or i<0 or i>=len(local) for i in t):
            raise ValueError("invalid triangle vertex index")
        a=[local[int(i)] for i in t]; h=[p[2] for p in a]
        z=[abs(v)<=tolerance for v in h]
        if all(z): coplanar+=1; continue
        cut=[]
        for i,j in ((0,1),(1,2),(2,0)):
            if z[i]: cut.append(a[i][:2])
            if not z[i] and not z[j] and h[i]*h[j]<0:
                k=h[i]/(h[i]-h[j]);cut.append(tuple(a[i][u]+k*(a[j][u]-a[i][u]) for u in (0,1)))
        ids=list(dict.fromkeys(weld(p) for p in cut))
        if len(ids)==2: edges.add(tuple(sorted(ids)))
        elif len(ids)>2: ambiguous+=1
    adj=defaultdict(set)
    for i,j in edges: adj[i].add(j); adj[j].add(i)
    todo=set(adj); loops=[]; open_components=0
    while todo:
        stack=[todo.pop()]; component=[]
        while stack:
            v=stack.pop(); component.append(v)
            for q in adj[v]:
                if q in todo: todo.remove(q); stack.append(q)
        if len(component)<3 or any(len(adj[v])!=2 for v in component):
            open_components+=1;continue
        order=[component[0]];prev=None;v=order[0]
        while True:
            n=next(q for q in sorted(adj[v]) if q!=prev)
            if n==order[0]: break
            order.append(n);prev,v=v,n
            if len(order)>len(component): raise ValueError("invalid contour graph")
        pp=[points[i] for i in order];
        if len(order)!=len(component): open_components+=1;continue
        # Do not silently measure a figure-eight with intersecting non-adjacent edges.
        if any(proper_intersection(pp[i],pp[(i+1)%len(pp)],pp[j],pp[(j+1)%len(pp)],tolerance*tolerance)
               for i in range(len(pp)) for j in range(i+2,len(pp)) if not (i==0 and j==len(pp)-1)):
            open_components+=1;continue
        lo=[min(q[i] for q in pp) for i in (0,1)];hi=[max(q[i] for q in pp) for i in (0,1)]
        mid=tuple((a+b)/2 for a,b in zip(lo,hi)); angles=sorted(math.atan2(p[1],p[0]) for p in pp)
        gap=max(b-a for a,b in zip(angles,angles[1:]+[angles[0]+2*math.pi]))*180/math.pi
        loops.append({'width':hi[0]-lo[0],'depth':hi[1]-lo[1],'area':polygon_area(pp),
                      'center_offset':norm(mid),'center_xy':mid,'angular_gap_deg':gap,
                      'outer_radius':max(norm(p) for p in pp),'contains_axis':inside_origin(pp),
                      'vertices':len(pp)})
    result={'fraction':fraction,'coverage':False,'closed_loop_count':len(loops),
            'open_or_crossed_components':open_components,'coplanar_triangles':coplanar,
            'ambiguous_triangles':ambiguous,'loops':loops}
    if coplanar or ambiguous or open_components:
        return dict(result,reason='open/crossed/ambiguous section; no forced measurement')
    if not loops: return dict(result,reason='section not covered')
    # A nearby additional contour is ambiguous (other leg, nested cloth, or joined region).
    # Explicit radius may exclude a wholly remote contour; never silently choose biggest.
    nearby=[q for q in loops if max_radius is None or q['center_offset'] <= max_radius]
    if len(nearby)!=1: return dict(result,reason='multiple or no eligible loops; possible opposite limb/garment/connected region')
    q=nearby[0]
    if (not q['contains_axis'] or q['angular_gap_deg']>max_gap or q['area']<=tolerance*tolerance or
        (max_center_offset is not None and q['center_offset']>max_center_offset) or
        (max_radius is not None and q['outer_radius']>max_radius)):
        return dict(result,reason='off-axis, merged-region or incomplete angular coverage; investigate visually')
    result.update(q,coverage=True,reason='single eligible closed contour; visual region assignment still required')
    return result


def evaluate(frames, fractions=(.25,.45,.65,.75), *, min_area=.78, min_diameter=.8,
             min_run=4, **section_options):
    if not frames or min_run<1 or not 0<min_area<=1 or not 0<min_diameter<=1:
        raise ValueError("need at least one frame and positive valid thresholds/run")
    frame_ids=[f.get('frame',i) for i,f in enumerate(frames)]
    if any(int(i)!=i for i in frame_ids) or any(a>=b for a,b in zip(frame_ids,frame_ids[1:])):
        raise ValueError("frame numbers must be increasing integers")
    results=[]
    for frac in fractions:
        samples=[]; base=None; runs=[]; cur=[]
        for i,f in enumerate(frames):
            m=section(f['vertices'],f['triangles'],f['axis'],frac,**section_options);m['frame']=frame_ids[i]
            if i==0 and m['coverage']:base={k:m[k] for k in ('width','depth','area')}
            m['ratios']=None; m['below_threshold']=None
            if base and m['coverage']:
                m['ratios']={k:m[k]/base[k] for k in base};r=m['ratios'];m['below_threshold']=r['area']<min_area or min(r['width'],r['depth'])<min_diameter
            if cur and (not m['below_threshold'] or m['frame']!=cur[-1]+1):
                if len(cur)>=min_run:runs.append([cur[0],cur[-1]])
                cur=[]
            if m['below_threshold']:cur.append(m['frame'])
            samples.append(m)
        if len(cur)>=min_run:runs.append([cur[0],cur[-1]])
        results.append({'fraction':frac,'baseline':base,'coverage_frames':sum(m['coverage'] for m in samples),
                        'warning_runs':runs,'warning_frames':sum(b-a+1 for a,b in runs),'samples':samples})
    return {'method':'Plane-triangle intersection, tolerance welding, single closed contour; polygon area, not physical volume.',
            'limitations':'Units of supplied mesh; widths need consistent width_hint for moving axes. A centered single pelvis-joined contour cannot always be inferred from geometry: use region bounds and visual checking. Thresholds are user-selected art QC, not anatomical norms or collision proof.',
            'thresholds':{'min_area_ratio':min_area,'min_diameter_ratio':min_diameter,'min_run':min_run,**section_options},
            'frames':len(frames),'sections':results}


def load_frames(path):
    if path.suffix.lower()=='.npz':
        try: import numpy as np
        except ImportError as e: raise ValueError('NPZ requires preinstalled NumPy; use JSON otherwise') from e
        with np.load(path,allow_pickle=False) as a:
            v=a['vertices'];t=a['triangles'];starts=a['axis_start'];ends=a['axis_end'];n=len(v)
            if v.ndim!=3 or v.shape[2]!=3:raise ValueError('vertices must be (F,V,3)')
            def sample(x,i,rank):return (x if x.ndim==rank else x[i]).tolist()
            return [{'frame':int(a['frame_indices'][i]) if 'frame_indices' in a else i,'vertices':v[i].tolist(),
                     'triangles':sample(t,i,2),'axis':{'start':sample(starts,i,1),'end':sample(ends,i,1),
                     **({'width_hint':sample(a['width_hint'],i,1)} if 'width_hint' in a else {})}} for i in range(n)]
    d=json.loads(path.read_text(encoding='utf-8'))
    return [dict(f,triangles=f.get('triangles',d.get('triangles')),axis=f.get('axis',d.get('axis'))) for f in d['frames']]


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('input',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--fractions',nargs='+',type=float,default=[.25,.45,.65,.75]);p.add_argument('--tolerance',type=float,default=1e-6)
    p.add_argument('--max-gap',type=float,default=80);p.add_argument('--max-center-offset',type=float);p.add_argument('--max-radius',type=float)
    p.add_argument('--min-area',type=float,default=.78);p.add_argument('--min-diameter',type=float,default=.8);p.add_argument('--min-run',type=int,default=4)
    a=p.parse_args()
    if a.input.resolve()==a.out.resolve():p.error('output must differ from input')
    r=evaluate(load_frames(a.input),a.fractions,min_area=a.min_area,min_diameter=a.min_diameter,min_run=a.min_run,
               tolerance=a.tolerance,max_gap=a.max_gap,max_center_offset=a.max_center_offset,max_radius=a.max_radius)
    a.out.write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf-8')
    print(f"frames={r['frames']}, sections={len(r['sections'])}, persistent warning frames={sum(x['warning_frames'] for x in r['sections'])}")

if __name__=='__main__':main()
