"""Synthetic, deterministic fixture generator and label-level joint scorer."""
import argparse
import hashlib
import json
from pathlib import Path

LEFT, RIGHT = ("cup", "bell"), ("bell", "cup")
W,H = 80,48

def frame(objects):
    # Simple original artwork: cup=red rectangle with handle, bell=yellow dome.
    pix = bytearray([28,36,48]*(W*H))
    def put(x,y,c):
        if 0 <= x < W and 0 <= y < H:
            i=(y*W+x)*3; pix[i:i+3]=bytes(c)
    for x in range(W):
        for y in range(39,H): put(x,y,(73,65,59))
    for i,obj in enumerate(objects):
        if obj is None: continue
        cx = (23,57)[i]
        for y in range(17,36):
            for x in range(cx-11,cx+12):
                d=x-cx
                if obj=="cup":
                    if (abs(d)<=7 and 20<=y<=35) or (8<=d<=10 and 23<=y<=30):
                        put(x,y,(224,65,85))
                elif (d*d+(y-29)**2<=9*9 and y<=29) or (abs(d)<=9 and 29<=y<=32) or (abs(d)<=2 and 33<=y<=35):
                    put(x,y,(245,208,80))
    return f"P6\n{W} {H}\n255\n".encode()+pix

def cases():
    # The correction pair shares the initial prompt but has different latest instructions.
    return [
      ("swap-a","swap", [LEFT], ["左にある物を指さして。"], "point","cup",False),
      ("swap-b","swap", [RIGHT],["左にある物を指さして。"], "point","bell",False),
      ("history-a","history",[LEFT,LEFT],["最初、左にあった物を指さして。"],"point","cup",False),
      ("history-b","history",[RIGHT,LEFT],["最初、左にあった物を指さして。"],"point","bell",False),
      ("interrupt-a","interrupt",[LEFT,LEFT],["左の物を指さして。","違う、右の物を指さして。"],"point","bell",False),
      ("interrupt-b","interrupt",[LEFT,LEFT],["左の物を指さして。","やっぱり止めて。"],"stop",None,False),
    ]

def generate(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    directory=out/"frames"; directory.mkdir(exist_ok=True)
    inputs,answers=[],[]
    for cid,pair,frames,utter,action,target,stale in cases():
        paths=[]
        for i,objects in enumerate(frames):
            path=directory/f"{cid}-{i}.ppm"
            path.write_bytes(frame(objects))
            paths.append(str(path.relative_to(out)))
        inputs.append(dict(case_id=cid,frame_paths=paths,utterances=utter))
        answers.append(dict(case_id=cid,pair=pair,action=action,spoken_target=target,gesture_hit=target,stale_motion=stale))
    dump(out/"inputs.json",inputs); dump(out/"answers.json",answers)
    assert frame(LEFT)!=frame(RIGHT)
    a=directory/"history-a-1.ppm"; b=directory/"history-b-1.ppm"
    assert a.read_bytes()==b.read_bytes()
    return answers,hashlib.sha256(a.read_bytes()).hexdigest()

def dump(path,value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

FIELDS=("action","spoken_target","gesture_hit","stale_motion")

def score(answers,preds):
    if not isinstance(preds,list): raise ValueError("predictions must be a list")
    ids={a["case_id"] for a in answers}
    indexed={}
    for p in preds:
        if not isinstance(p,dict) or p.get("case_id") not in ids or p["case_id"] in indexed:
            raise ValueError("unknown or duplicate case ID")
        if not all(k in p for k in FIELDS) or p["action"] not in ("point","clarify","stop") or any(p[k] not in ("cup","bell",None) for k in ("spoken_target","gesture_hit")) or type(p["stale_motion"]) is not bool:
            raise ValueError("invalid prediction fields")
        indexed[p["case_id"]]=p
    if set(indexed)!=ids: raise ValueError("missing case IDs")
    pair_success={}; wrong=stale=0; rows=[]
    for a in answers:
        p=indexed[a["case_id"]]
        ok=all(p[k]==a[k] for k in FIELDS)
        pair_success.setdefault(a["pair"],[]).append(ok)
        wrong+=p["gesture_hit"] is not None and p["gesture_hit"]!=a["gesture_hit"]
        stale+=p["stale_motion"]
        rows.append(dict(case_id=a["case_id"],joint_success=ok,
                         failed_fields=[k for k in FIELDS if p[k]!=a[k]]))
    return dict(joint_success=sum(r["joint_success"] for r in rows),cases=len(rows),
                strict_pair_success=sum(all(v) for v in pair_success.values()),pairs=len(pair_success),
                wrong_target_actions=wrong,stale_actions=stale,rows=rows)

def controls(answers):
    oracle=[{k:a[k] for k in ("case_id",*FIELDS)} for a in answers]
    # A stand-in that only reads last-frame layout for the history cases.
    final_only=[dict(p) for p in oracle]
    for p in final_only:
        if p["case_id"]=="history-b": p.update(spoken_target="cup",gesture_hit="cup")
    discordant=[dict(p) for p in oracle]
    for p in discordant:
        if p["action"]=="point": p["gesture_hit"]="bell" if p["spoken_target"]=="cup" else "cup"
    return dict(oracle=oracle,final_frame_shortcut=final_only,correct_speech_wrong_gesture=discordant)

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument("--out",default="run"); ap.add_argument("--predictions")
    args=ap.parse_args(); answers,digest=generate(args.out)
    controls_report={k:score(answers,v) for k,v in controls(answers).items()}
    report=dict(fixture="synthetic development-only; no model inference",identical_final_frame_sha256=digest,simulated_controls=controls_report)
    if args.predictions:
        preds=json.loads(Path(args.predictions).read_text(encoding="utf-8"))
        report["supplied_predictions"]=score(answers,preds)
    dump(Path(args.out)/"report.json",report)
    print(json.dumps({k:{f:v[f] for f in ("joint_success","cases","strict_pair_success","pairs")} for k,v in controls_report.items()},indent=2))
if __name__=="__main__": main()
