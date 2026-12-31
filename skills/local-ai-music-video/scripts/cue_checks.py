"""Check render-plan cue invariants (not actual visual/audio quality).
Inputs: JSON arrays of cues and intersection spans, in integer frame units.
Each cue: id,start,end,text,highlights (1-2 entries, each {"text":...,"color":...}),icon.
Each span: cue_id,shot_id,start,end,anchor [x,y],layout_hash,phase_frame.
phase_frame is start minus cue.start. Anchor is normalized [0,1].
"""
import argparse, json, math

def validate(cues, spans):
    errors, byid, groups = [], {}, {}
    def frames(r):
        return type(r.get("start")) is int and type(r.get("end")) is int and 0 <= r["start"] < r["end"]
    for c in cues:
        k = c.get("id")
        if not isinstance(k,str) or not k or k in byid:
            errors.append("Cue id missing or duplicated")
            continue
        if not frames(c):
            errors.append(f"{k}: invalid frame interval")
            continue
        text = c.get("text")
        h = c.get("highlights",[])
        if not isinstance(text,str) or not isinstance(h,list) or not 1 <= len(h) <= 2 or not all(isinstance(x,dict) and isinstance(x.get("text"),str) and x["text"] and x["text"] in text and isinstance(x.get("color"),str) and len(x["color"]) == 7 and x["color"][0] == "#" and all(ch in "0123456789abcdefABCDEF" for ch in x["color"][1:]) for x in h):
            errors.append(f"{k}: invalid highlights")
        if not c.get("icon"):
            errors.append(f"{k}: missing semantic icon")
        byid[k] = c
        groups[k] = []
    for s in spans:
        k = s.get("cue_id")
        if k not in byid:
            errors.append("Span points to unknown cue")
            continue
        if not frames(s):
            errors.append(f"{k}: invalid span frame interval")
            continue
        groups[k].append(s)
    for k,c in byid.items():
        group = sorted(groups[k],key=lambda s:s["start"])
        if not group:
            errors.append(f"{k}: no spans")
            continue
        anchor, layout = group[0].get("anchor"),group[0].get("layout_hash")
        if not isinstance(anchor,list) or len(anchor)!=2 or not all(type(v) in (int,float) and math.isfinite(v) and 0 <= v <= 1 for v in anchor) or not isinstance(layout,str) or not layout:
            errors.append(f"{k}: invalid anchor/layout")
        pos = c["start"]
        shot_ids = set()
        for s in group:
            if s["start"] != pos:
                errors.append(f"{k}: gap or overlap at frame {pos}")
            pos = s["end"]
            if s.get("anchor") != anchor or s.get("layout_hash") != layout:
                errors.append(f"{k}: cross-shot anchor/layout changed")
            if s.get("phase_frame") != s["start"] - c["start"]:
                errors.append(f"{k}: animation phase reset or mismatch")
            shot = s.get("shot_id")
            if not isinstance(shot,str) or not shot or shot in shot_ids:
                errors.append(f"{k}: invalid or duplicate shot id")
            else:
                shot_ids.add(shot)
        if pos != c["end"]:
            errors.append(f"{k}: end coverage mismatch")
    return errors

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cues",required=True)
    p.add_argument("--spans",required=True)
    a=p.parse_args()
    try:
        with open(a.cues,encoding="utf-8") as f:c=json.load(f)
        with open(a.spans,encoding="utf-8") as f:s=json.load(f)
        if not isinstance(c,list) or not isinstance(s,list) or not all(isinstance(x,dict) for x in c+s):
            raise ValueError("Expected arrays of objects")
        errors=validate(c,s)
    except (OSError,ValueError,TypeError) as e:
        p.error(str(e))
    print(json.dumps({"cues":len(c),"spans":len(s),"errors":errors,"render_plan_valid":not errors},ensure_ascii=True,indent=2))
    return bool(errors)
if __name__=="__main__":
    raise SystemExit(main())
