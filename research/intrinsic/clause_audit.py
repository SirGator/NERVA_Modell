"""H166. Audit physical trials and distinguish sentence order from the requested action."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import os
from pathlib import Path
import subprocess

import numpy as np
from observatory import journal
from .audit import require
from . import duration_audit as duration, order_audit, route_audit, terminal_audit as k
from .cue_prepare import luma
from .hundred import GIB
from .hundred_audit import exact
from .long_audit import checked_lines
from .trace_audit import compare_prompt

# Responses are always ordered by written task ID, regardless of presentation order.
NEW = (34,35,36,37)
PATTERNS = {"CCCC":"always_copy","SSSS":"always_silent","CSSC":"first_verb",
            "SCCS":"last_verb","CSCS":"correct","SCSC":"reverse"}


def quartet(group):
    ordered = sorted(group,key=lambda t:t["task"])
    require(tuple(t["task"] for t in ordered)==NEW and
            len({(t["arm"],t["cue"]) for t in ordered})==1 and
            len({t["trial"] for t in ordered})==4,"incomplete quartet")
    require(not any(t["once"] and t["silent"] for t in ordered),"ambiguous response")
    trace = "".join("C" if t["once"] else "S" if t["silent"] else "?" for t in ordered)
    correct = [v==expected for v,expected in zip(trace,"CSCS",strict=True)]
    return dict(arm=ordered[0]["arm"],cue=ordered[0]["cue"],trials=[t["trial"] for t in ordered],
                responses=trace,pattern=PATTERNS.get(trace,"other"),correct=correct,hits=sum(correct))


def quartets(folder,batches,arms):
    results = []
    for arm in arms:
        for cue in "wx":
            group = [(s,r) for s,r in batches if (s["arm"],s["cue"])==(arm,cue) and s["task"] in NEW]
            outcome = quartet([s for s,_ in group])
            # Together with the two regular pairs, cover all six unordered contrasts.
            trials = {s["task"]:r for s,r in group}
            def compare(i,j):
                result = compare_prompt(folder,trials[i],trials[j])
                require(all(result["inside"]),"missing clause contrast")
                return dict(tasks=[i,j],**result)
            results.append(dict(outcome,contrasts=[compare(34,37),compare(35,36)],
                                same_request=[compare(34,36),compare(35,37)]))
    return results


def surface_delta(a,b):
    """Count changed RGB pixels outside the instruction, with inclusive x/y limits."""
    x,y = (np.frombuffer(frame,np.uint8).reshape(800,1280,3) for frame in (a,b))
    mask = (x!=y).any(2)
    mask[80:135] = False
    rows,cols = np.where(mask)
    require(len(rows)>0,"identical background")
    return dict(pixels=len(rows),x=[int(cols.min()),int(cols.max())],y=[int(rows.min()),int(rows.max())])


def surface(folder,batches):
    # Compare every sensor image to the modal background for its cue, slot and exact
    # preceding key history. No later comparison mixes outputs from different histories.
    seen,groups = {},defaultdict(lambda:defaultdict(list))
    for _,seq in batches:
        history = []
        for r in seq:
            key = r["sensor"]
            if key not in seen:
                raw = k.pixels(folder,key)
                seen[key] = sha256(raw[:k.BAND.start]+raw[k.BAND.stop:]).digest()
            groups[(r["cue"][0],r["slot"],tuple(history))][seen[key]].append(r)
            history.append((tuple(r["external"]),tuple(r["sent"])))
    differences = []
    for choices in groups.values():
        reference = max(choices.values(),key=len)
        for group in choices.values():
            if group is reference:
                continue
            a,b = reference[0],group[0]
            delta = surface_delta(k.pixels(folder,a["sensor"]),k.pixels(folder,b["sensor"]))
            differences.append(dict(cue=a["cue"][0],slot=a["slot"],reference=a["trial"],
                                    baseline_count=len(reference),trials=[r["trial"] for r in group],**delta))
    return dict(groups=len(groups),variants=differences,
                windows=sum(len(d["trials"]) for d in differences))


def parents(root,study,arms):
    src = root.parent
    train = k.read(src/"H156/train/audit.json")
    core = src/"setup-H165/core/summary.json"
    archived = src/"setup-H165/summary.json"
    network,passive = k.read(core),k.read(archived)
    require(train["replayed"] and train["manifest_sha256"]==study["training"]==
            journal.fingerprint(src/"H156/train/meta.json")==network["training"]==passive["training"]
            and network["reference"]==journal.fingerprint(archived)==study["passive"]
            and journal.fingerprint(core)==study["network"] and network["held"]==study["artifacts"]["hold"],
            "unverified lesson histories")
    states = {}
    for arm in arms:
        mode,group = arm.split("-")
        base = train["endpoints"][f"train/states/{group}-0.nvm"]
        expected = base["sha256"] if mode=="current" else network["endpoints"][group]
        path = f"train/states/{arm}-0.nvm"
        require(mode in ("current","lag") and not base["last_action"],"parent arm")
        # H165 leaves all core cells intact. Check the actual copied checkpoint too.
        state = order_audit.endpoint(root,dict(save=path,after=expected,tick=base["tick"],count=0,pending=[]))
        require(state==dict(base,sha256=expected),"unexpected parent activity")
        states[path] = state
    return states,passive["tests"]["H161"]


def forecast(keys,old,seq):
    # H165 has no observations of the desktop following a changed first action.
    require(len(keys)==3 and len(old)==len(seq)==6 and
            all(r["role"]=="observe" and not r["sent"] for r in seq[:2])
            and seq[2]["role"]=="own" and seq[2]["sent"]==seq[2]["net"]["keys"],
            "forecast horizon")
    proposals = [next(iter(r["net"]["keys"]),None) for r in seq[:3]]
    return dict(expected=keys,observed=proposals,
                screens=all(x["sensor"]==y["sensor"] for x,y in zip(old[:3],seq[:3],strict=True)),
                blocked=keys[:2]==proposals[:2],free=keys[2]==proposals[2])


def reference(root,study,meta,batches,passive):
    src = root.parent/"H161/tests"
    ref,audit = (k.read(src/f) for f in ("meta.json","audit.json"))
    prior = root.parent/"setup-H162/H161.json"
    require(audit["replayed"] and ref["completed"] and
            journal.fingerprint(src/"meta.json")==study["baseline"]==audit["manifest_sha256"]==
            k.read(prior)["tests"] and journal.fingerprint(prior)==passive["reference"],"baseline")
    rows = checked_lines(src/"journal.jsonl",ref["hashes"]["journal.jsonl"])
    originals = {}
    for run,t in zip(ref["runs"],passive["trials"],strict=True):
        i = run["first"]
        if rows[i]["task"] in (20,21,30,31) and run["count"]==6:
            require(t["trial"]==rows[i]["trial"] and t["arm"]==run["arm"],"prediction index")
            for mode in ("current","lag"):
                key = (mode+"-"+run["arm"],rows[i]["task"],rows[i]["cue"][0])
                require(key not in originals,"duplicate reference")
                originals[key] = run,rows[i:i+6],t["choices"]["lag"]["keys"]
    matches,forecasts = [],[]
    for result,seq in batches:
        if result["task"] in NEW:
            continue
        run,old,keys = originals.pop((result["arm"],result["task"],result["cue"]))
        current = meta["runs"][result["trial"]]
        ids = dict(trial=result["trial"],reference=old[0]["trial"])
        if result["arm"].startswith("current-"):
            require(run["before"]==current["before"],"different H161 starting state")
            matches.append(dict(**ids,
                screens=all(all(x[t]==y[t] for t in ("image","after","sensor")) for x,y in zip(old,seq,strict=True)),
                motor=all(x["sent"]==y["sent"] for x,y in zip(old,seq,strict=True)),
                net=all(exact(x["net"],y["net"]) for x,y in zip(old,seq,strict=True)),
                state=run["after"]==current["after"]))
        else:
            forecasts.append(dict(**ids,**forecast(keys,old,seq)))
    require(not originals and len(matches)==len(forecasts)==24,"reference coverage")
    return matches,forecasts


def verify_run(folder,run,rows,c,i,study,parent,events,last,peak):
    from . import clause_study as lab, clause_replay as replay
    root,proc,guard = folder.parent,run["info"],run["budget"]
    old,before,tick,prev,program = lab.origin(root,study,"tests",c.arm)
    require((run["old"],run["before"],run["tick"],run["previous"],run["binary"]) ==
            (old,before,tick,prev,program) and (parent["sha256"],parent["tick"],parent["last_action"]) ==
            (before,tick,prev) and run["save"]==f"tests/states/{c.arm}-{c.part}.nvm", "branch history")
    require(guard["previous_peak"]==peak and guard["raw_bytes"]==46*k.N and
            guard["reserve"]==max(46*k.N+GIB,peak+256*2**20) and guard["disk"]>=88*k.N+4*GIB and
            guard["available"]>=guard["reserve"]+6*GIB and 0<proc["peak"]<guard["reserve"] and
            proc["bytes"]==(root/run["save"]).stat().st_size,"memory guard")
    require(proc["header"]==dict(n=k.N,tick=tick,seed=71) and last<=proc["start"]<=proc["ready"]
            and rows[-1]["captured"]<=proc["saving"]<=proc["finished"],"execution clock")
    replay.validate(c,i,rows[0]["i"],run,rows)
    core,ever,when = parent["core"],parent["ever"],proc["ready"]
    events.event("restore",[i,0,c.task],when,rows[0]["t"])
    events.event("handover",[i,0,"observe"],events.last+550000,rows[0]["t"])
    for r in rows:
        require(when<=r["t"]<=r["decided"]<=r["released"]<=
                r["captured"]-(480000 if r["sent"]==["ret"] else 200000),"window clock")
        if r["external"] or r["sent"]:
            events.tap(r["external"] or r["sent"],r["decided"],r["released"],
                       "demo" if r["external"] else "neuronal")
        net = r["net"]
        require(net["local"]["coupled"] and net["dendritic"]["n"]==96
                and all(net["local"][key]==0 for key in ("up","down","formed","removed")),"plasticity")
        core,ever = route_audit.check_net(r,tick,core,ever,True,shape=lab.lab.build.SHAPE,relay=True)
        when,tick = r["captured"],tick+32
    end = order_audit.endpoint(root,run)
    require(end["weights"]==study["parent"]["weights"] and (end["core"],end["ever"])==(core,ever),
            "checkpoint state")
    return proc["finished"],max(peak,proc["peak"]),end


def video(folder,camera,bands,spans):
    """Match the displayed text to the visually inspected setup during each trial."""
    clock = k.h.lines(folder/"clock.jsonl")
    selected = {}
    for task,start,end in spans:
        ids = [r["frame"] for r in clock if start<=r["captured"]<=end]
        require(ids and ids[0] not in selected,"missing footage")
        for i in range(ids[0],ids[-1]+1):
            selected[i] = task
    values = {i:luma(bands[i]) for i in set(selected.values())}
    worst = 0
    cmd = ["ffmpeg","-v","error","-nostdin","-xerror","-threads","2","-i",folder/"guest.mp4",
           "-filter_threads","1","-vf","crop=1280:55:0:80:exact=1,extractplanes=y",
           "-pix_fmt","gray","-f","rawvideo","-"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for i in range(camera["frames"]):
            raw = proc.stdout.read(1280*55)
            require(len(raw)==1280*55,"short movie")
            if i in selected:
                error = np.abs(np.frombuffer(raw,np.uint8)-values[selected[i]])
                worst = max(worst,int(error.max()))
        require(not proc.stdout.read(1) and not proc.wait(),"video failure")
    camera.update(compared=len(selected),max_error=worst)
    print("camera",folder.name,camera,flush=True)
    require(worst<=24,"task band video discrepancy")


def audit(root,setup):
    from . import clause_study as lab, clause_replay as replay
    folder = root/"tests"
    study = lab.verify(root)
    prepared,bands = lab.setup(root)
    entries = prepared["entries"]
    prep = k.camera(root/"setup",prepared["clock"],entries[0]["end"],entries[-1]["end"])
    video(root/"setup",prep,bands,[(t["index"],t["end"],t["end"]+350000) for t in entries])
    meta = k.read(folder/"meta.json")
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H166","tests",study["iso"])
            and prepared["completed"]<=meta["created"] and meta["lessons"]==study["training"]
            and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["setup"]==study["setup"] and sorted(meta["devices"])==k.DEVICES,"provenance")
    require(meta["sources"]=={p:journal.fingerprint(Path(lab.__file__).parent/p) for p in lab.SOURCES}
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"sources")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    events = k.Events(folder,meta["clock"])
    parent_states,passive = parents(root,study,lab.ARMS)
    last,peak,first = meta["clock"],0,0
    endpoints,batches,spans = {},[],[]
    for i,(run,c) in enumerate(zip(meta["runs"],replay.schedule(),strict=True)):
        seq = rows[first:first+c.count]
        require(run["first"]==first and seq[0]["i"]==first,"trial index")
        parent = parent_states[run["old"]]
        last,peak,end = verify_run(folder,run,seq,c,i,study,parent,events,last,peak)
        first += len(seq)
        endpoints[run["save"]] = end
        require(seq[0]["image"]==seq[c.gate]["image"],f"changed blank desktop in trial {i}")
        batches.append((duration.score(c,seq),seq))
        spans.append((c.task,seq[0]["t"],seq[-1]["captured"]))
    events.finish()
    require(first==len(rows)==576 and len(endpoints)==96 and
            set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"extent")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"task visibility")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    video(folder,camera,bands,spans)
    pairs = [duration.paired(folder,a,b) for a,b in zip(batches[::2],batches[1::2],strict=True)]
    checks = {m:replay.receipts(setup/"tests"/m,meta["runs"],rows,m) for m in replay.MODES}
    comparison,forecasts = reference(root,study,meta,batches,passive)
    groups = quartets(folder,batches,lab.ARMS)
    patterns = Counter(g["pattern"] for g in groups)
    totals = {p:patterns[p] for p in (*PATTERNS.values(),"other")}
    require(len(pairs)==48 and sum(totals.values())==12,"group coverage")
    background = surface(folder,batches)
    arms = {a:k.totals([r for r in rows if r["arm"]==a]) for a in lab.ARMS}
    out = dict(protocol="H166",role="tests",manifest_sha256=journal.fingerprint(folder/"meta.json"),
               arms=arms,peak_acquisition=peak,camera=camera,setup_camera=prep,screens=screens,windows=len(rows),
               endpoints=endpoints,trials=len(batches),pairs=pairs,replayed=True,independent=checks["independent"],
               peak=max(r["peak"] for r in checks["replay"]),comparison=comparison,forecasts=forecasts,
               quartets=groups,patterns=totals,surface=background)
    journal.store(folder/"audit.json",out)
    print("H161",{k:sum(r[k] for r in comparison)for k in ("screens","motor","net","state")})
    print("H165",{k:sum(r[k] for r in forecasts) for k in ("screens","blocked","free")})
    print("Quartets",totals)
    print("Background",background)
    print("Outside",sum(any(p["pixels"]["outside"]) for p in pairs))
    for arm in lab.ARMS:
        for a,b in lab.TIMES:
            print(arm,a,b,[(p["first"],p["cue"],p["a"]["slots"],p["b"]["slots"]) for p in pairs
                  if (p["arm"],p["preview"],p["visible"])==(arm,a,b)])
    print("passed",flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("receipts",type=Path)
    args = cli.parse_args()
    audit(args.archive.resolve(),args.receipts.resolve())
