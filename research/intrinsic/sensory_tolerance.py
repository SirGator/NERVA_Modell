"""H275. Two confirmed local deviations from a continuous sequence of screen images."""
from collections import Counter
import json
from pathlib import Path
from observatory import journal
from .audit import require
from . import anticipate, anticipation_study, effect_range, live_contacts
from .local_pattern import patterns
from .sequence_origin import archive, raster
from .terminal_audit import PORTS

SHA=journal.fingerprint
N=len(PORTS)


def initial():
    return dict(pending=[],seen=[0]*N,largest=[[] for _ in PORTS],familiar=[[] for _ in PORTS])


def observe(memory,raw,optical):
    """Only observations following an eligible impulse can change that local cell."""
    changes=[]
    for p,all_missing,known_missing in memory["pending"]:
        if p in optical:
            memory["seen"][p]+=1
            for key,amount in (("largest",all_missing),("familiar",known_missing)):
                memory[key][p]=sorted(memory[key][p]+[amount],reverse=True)[:2]
            changes.append(p)
    memory["pending"]=[[p,raw["active"]-raw["excite"][p],raw["familiar"]-raw["excite"][p]]
                       for p in raw["fired"]]
    return changes


def bounds(memory):
    return [[bank[1] if len(bank)==2 else None for bank in memory[k]] for k in ("largest","familiar")]


def layer(saved):
    net=anticipate.Anticipation()
    def counters(m):
        return Counter({(0,int(j)):n for j,n in m.items()})
    net.seen=counters(saved["seen"])
    net.coactive=[counters(c) for c in saved["coactive"]]
    require(len(net.coactive)==N,"incomplete prediction state")
    return net


def calibration(root):
    origin=root.parent/"H220"
    _,audit,rows=archive(origin,"tests")
    require(len(rows)==audit["windows"]==216,"H220 coverage")
    source=root.parent/"H273/course.nvm"
    old=anticipation_study.header(origin/"course.nvm")
    saved=anticipation_study.header(source)
    require(old["prediction"]==saved["prediction"] and old["reentry"]["on"]==saved["reentry"]["on"],
            "changed optical history")
    net=layer(saved["prediction"])
    model,_,_=live_contacts.history(source,saved["tick"])
    folder=origin/"tests"
    memo={}
    history=[]
    state=initial()
    previous=None
    interrupted=None
    for i,r in enumerate(rows):
        if i==108:
            # The stored state includes the pending local trace. Restore the last optical raster separately.
            interrupted=json.loads(journal.compact(state))
            resumed=raster(folder,rows[i-1])
        gray=raster(folder,r)
        key=r["sensor"]
        if key not in memo:
            memo[key]=anticipation_study.predict(net,anticipate.features(gray,"pooled"),"tolerant",[])
        raw=memo[key]
        optical=effect_range.response(model.on,patterns(previous,gray),"dual")
        confirmed=observe(state,raw,optical)
        if interrupted is not None:
            resumed_optical=effect_range.response(model.on,patterns(resumed,gray),"dual")
            require(observe(interrupted,raw,resumed_optical)==confirmed and interrupted==state,"lost experience")
            resumed=gray
        history.append(dict(sensor=key,confirmations=confirmed,raw=raw["fired"],optical=optical,
                            pending=state["pending"],limits=bounds(state)))
        previous=gray
    # Compare against H220 telemetry only after computing the full history from pixels.
    different=[]
    for i,(r,h) in enumerate(zip(rows,history,strict=True)):
        initial_record=r["net"]["prediction"]
        require(all(memo[r["sensor"]][key]==initial_record[key] for key in ("active","familiar","excite","fired")),
                "earlier raw response")
        if h["optical"]!=initial_record["optical"]:
            different.append(i)
    require(all(i%9==0 for i in different),"unexpected change within a recording")
    return dict(protocol="H275",history=SHA(folder/"audit.json"),start=SHA(source),frames=len(rows),
                different=different,restored=108,state=state,limits=bounds(state),trace=history)


def restrict(prediction,limits,mode):
    require(mode in (0,1,2) and len(limits)==2 and all(len(v)==N for v in limits),"tolerance profile")
    used=limits[mode] if mode<2 else [None]*N
    count=prediction["active" if mode==0 else "familiar"]
    raw=prediction["fired"]
    rejected=[p for p in raw if used[p] is not None and count-prediction["excite"][p]>used[p]]
    return [p for p in raw if p not in rejected],dict(raw=raw,limits=used,blocked=rejected,mode=mode)


if __name__=="__main__":
    import sys
    root=Path(sys.argv[1]).resolve()
    require(root.name=="H275" and not (root/"limits.json").exists(),"preserve prior experience")
    result=calibration(root)
    journal.store(root/"limits.json",result)
    print(result["different"],[(PORTS[p],n,result["state"]["largest"][p]) for p,n in
                                enumerate(result["state"]["seen"]) if n],flush=True)
