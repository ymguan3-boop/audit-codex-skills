#!/usr/bin/env python3
"""Validate GeoScene's recorded QA contract, not the underlying real-world scene."""
import argparse
import json
import math
from pathlib import Path

DIRECTIONS = ("front", "right", "back", "left")
QA_KEYS = ("identity", "terrain", "roads", "water", "footprints", "structure",
           "boundary", "surroundings", "vegetation", "signs", "render", "rights")
MODES = {"building", "district", "tour", "repair"}
OBS = {"observed", "estimated", "unknown", "not_applicable"}
QA = {"pass", "fail", "pending", "not_applicable"}


def validate(data, root=None):
    errors, pending = [], []
    def err(where, msg): errors.append(f"{where}: {msg}")
    def pend(where, msg): pending.append(f"{where}: {msg}")
    def obj(value, where):
        if not isinstance(value, dict):
            err(where, "expected object"); return {}
        return value
    def arr(value, where, nonempty=False):
        if not isinstance(value, list) or (nonempty and not value):
            err(where, "expected " + ("nonempty " if nonempty else "") + "array")
            return []
        return value
    def nonblank(v): return isinstance(v, str) and bool(v.strip())
    def req(o, keys, where):
        for k in keys:
            if not nonblank(o.get(k)): err(where, f"missing {k}")
    def num(v): return isinstance(v, (int,float)) and not isinstance(v,bool) and math.isfinite(v)
    def index(rows, where):
        result = {}
        for i, val in enumerate(arr(rows, where, True)):
            row = obj(val, f"{where}[{i}]")
            key = row.get("id")
            if not nonblank(key): err(where, "missing id")
            elif key in result: err(where, f"duplicate id {key}")
            else: result[key] = row
        return result
    def refs(value, mapping, where, required=True, permission=None):
        ids = arr(value, where, required)
        for key in ids:
            if not isinstance(key, str) or key not in mapping:
                err(where, f"unknown reference {key!r}"); continue
            if permission and permission not in mapping[key].get("usage", []):
                err(where, f"{key} not permitted for {permission}")
        return [key for key in ids if isinstance(key,str) and key in mapping]

    data = obj(data, "manifest")
    if data.get("schema_version") != 1: err("manifest", "schema_version must be 1")
    project = obj(data.get("project"), "project")
    req(project, ("name", "crs", "vertical_datum", "scope", "precision_limit", "date"), "project")
    mode = project.get("mode")
    if not isinstance(mode,str) or mode not in MODES: err("project", "invalid mode")
    public = project.get("public")
    if type(public) is not bool: err("project", "public must be boolean")
    if project.get("vertical_datum") == "unknown": pend("project", "vertical datum unknown")

    sources = index(data.get("sources"), "sources")
    for sid, s in sources.items():
        where = f"source {sid}"
        req(s, ("title","locator","license","license_url","attribution","acquired_at","data_date","coverage","precision"), where)
        allowed = arr(s.get("usage"), where+".usage", True)
        if any(not isinstance(x,str) or x not in {"locate","reference","model","publish"} for x in allowed):
            err(where, "invalid usage")
        if "publish" in allowed and "model" not in allowed:
            err(where, "publish requires model permission")
        if any(k in allowed for k in ("model","publish")) and str(s.get("license","")).strip().lower() in {"unknown","未確認","待確認"}:
            err(where, "unverified license for model/publish")
    assets = index(data.get("assets"), "assets")
    for aid, a in assets.items():
        where=f"asset {aid}"
        req(a, ("path","kind"), where)
        permission = "publish" if public is True else "model"
        refs(a.get("source_ids"), sources, where+".sources", permission=permission)
        path=a.get("path")
        if nonblank(path):
            if Path(path).is_absolute() or ".." in Path(path).parts or chr(92) in path or ":" in path:
                err(where,"unsafe relative path")
            elif root is not None:
                full=(root/path).resolve()
                try: full.relative_to(root)
                except ValueError: err(where,"path escapes root")
                else:
                    if not full.is_file() or full.stat().st_size == 0: err(where,"missing/empty artifact")

    targets=index(data.get("targets"), "targets")
    for tid, t in targets.items():
        where=f"target {tid}"
        req(t, ("name","identity_note"), where)
        coords=t.get("coordinates")
        if not (isinstance(coords,list) and len(coords)==2 and all(num(v) for v in coords) and -180<=coords[0]<=180 and -90<=coords[1]<=90):
            err(where,"coordinates must be WGS84 [lon,lat]")
        bearing=t.get("front_bearing")
        if bearing is None: pend(where,"front bearing unknown")
        elif not num(bearing) or not 0<=bearing<360: err(where,"front bearing must be [0,360)")
        refs(t.get("asset_ids"),assets,where+".assets")
        sides=obj(t.get("views"),where+".views")
        for direction in DIRECTIONS:
            side=obj(sides.get(direction),where+"."+direction)
            for scale in ("near","far"):
                pos=f"{where}.{direction}.{scale}"
                view=obj(side.get(scale),pos)
                state=view.get("status")
                if not isinstance(state,str) or state not in OBS: err(pos,"invalid observation status"); continue
                req(view,("note",),pos)
                refs(view.get("source_ids"), sources,pos,required=state in {"observed","estimated"})
                if state in {"estimated","unknown"}: pend(pos,str(state))
        checks=obj(t.get("qa"),where+".qa")
        for k in QA_KEYS:
            pos=f"{where}.qa.{k}"
            q=obj(checks.get(k),pos)
            state=q.get("status")
            if not isinstance(state,str) or state not in QA: err(pos,"invalid QA status"); continue
            req(q,("evidence",),pos)
            if state=="fail": err(pos,"recorded fail")
            if state=="pending": pend(pos,"recorded pending")

    tour=data.get("tour")
    if mode=="tour" or tour is not None:
        tour=obj(tour,"tour")
        stop_ids=set()
        for i,v in enumerate(arr(tour.get("stops"),"tour.stops",True)):
            pos=f"tour.stops[{i}]"; st=obj(v,pos)
            sid=st.get("id")
            if not nonblank(sid) or sid in stop_ids: err(pos,"missing/duplicate stop id")
            else: stop_ids.add(sid)
            target=st.get("target_id")
            if not isinstance(target,str) or target not in targets: err(pos,"invalid target_id")
            ids=refs(st.get("required_assets"), assets,pos+".required_assets")
            state=st.get("status")
            if state=="pending": pend(pos,"tour not tested"); continue
            if state!="pass": err(pos,"tour state must be pass or pending"); continue
            req(st,("evidence",),pos)
            times=obj(st.get("asset_ready_at"),pos+".asset_ready_at")
            ready,frame,approach=(st.get(k) for k in ("ready_at","first_frame_at","approach_at"))
            if not all(num(v) and v>=0 for v in (ready,frame,approach)):
                err(pos,"missing/invalid runtime timestamps"); continue
            if not frame <= ready <= approach: err(pos,"approach began before first frame/readiness")
            for aid in ids:
                ts=times.get(aid)
                if not num(ts) or ts<0 or ts>frame:
                    err(pos,f"{aid} missing readiness or not ready before first frame")
        tests=obj(tour.get("tests"),"tour.tests")
        for k in ("cold_load","slow_network","retry","navigation","pause_resume","mobile_layout","physical_device"):
            v=obj(tests.get(k),f"tour.tests.{k}")
            if v.get("status")=="pass": req(v,("evidence",),f"tour.tests.{k}")
            elif v.get("status")=="pending":
                req(v,("evidence",),f"tour.tests.{k}"); pend("tour.tests."+k,"not verified")
            else: err("tour.tests."+k,"missing/failed test")
    return errors,pending


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("--root",type=Path,help="optional artifact directory")
    args=parser.parse_args()
    try:
        data=json.loads(args.manifest.read_text(encoding="utf-8-sig"))
        errors,pending=validate(data,args.root.resolve() if args.root else None)
    except (OSError,ValueError,TypeError) as exc:
        errors,pending=[str(exc)],[]
    print(json.dumps({"status":"FAIL" if errors else "PENDING" if pending else "RECORDS_PASS",
                      "errors":errors,"pending":pending,
                      "limit":"Checks records only; does not establish real-world accuracy or visual/runtime QA."}, ensure_ascii=False, indent=2))
    return 2 if errors else 3 if pending else 0

if __name__=="__main__":
    raise SystemExit(main())
