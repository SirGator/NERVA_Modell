"""H161. Check the physical keyboard, new text, timing, archived states and paired responses."""
import argparse
import os
from pathlib import Path
import subprocess

import numpy as np
from observatory import journal
from .audit import require
from . import duration_study as lab, duration_replay as replay, drive_audit, order_audit
from . import route_audit, terminal_audit as k
from .cue_prepare import luma
from .hundred import GIB
from .hundred_audit import exact
from .long_audit import checked_lines
from .panel_history import SCROLL, scrollbar
from .trace_audit import score_trial


def verify_run(folder,run,rows,c,i,study,parent,events,last,peak):
    root,proc,guard = folder.parent,run["info"],run["budget"]
    old,before,tick,prev,program = lab.lab.origin(root,study,"tests",c.arm)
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
    for keys,_ in lab.desk.taps(c.task):
        events.tap(keys,when,rows[0]["t"])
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


def score(c,seq,folder=None):
    drive_audit.continuity(seq)
    blank,shown = seq[0],seq[c.preview]
    cleared = seq[c.gate]
    changed = blank["image"]!=cleared["image"]
    if changed:
        require(folder is not None and blank["trial"]==94 and c.task==31 and
                {blank["image"],cleared["image"]}==SCROLL,"unexpected blank image")
        for field in ("image","sensor"):
            scrollbar(k.pixels(folder,blank[field]),k.pixels(folder,cleared[field]),field=="sensor")
    require(len(seq)==c.count and blank["image"]!=shown["image"] and
            all(r["image"]==blank["image"] for r in seq[:c.preview]) and
            all(r["image"]==shown["image"] for r in seq[c.preview:c.gate]),"presentation")
    # Use the established scoring of the first preview, first visible letter and four free turns.
    result = score_trial([blank,shown]+seq[c.gate:])
    p = k.PORTS.index(c.cue)
    charge = seq[c.gate]["net"]["bins"][0]["relay"][p]
    fired = [r["slot"] for r in seq if p in r["net"]["local"]["fired"]]
    rates = [56 if r["net"]["dendritic"]["current"][p]<0 else 63 for r in seq]
    spikes = [[j for j,t in enumerate(r["net"]["bins"]) if t["motor"][p]] for r in seq]
    single = c.preview in fired and all(s not in fired for s in range(c.preview+1,c.gate))
    if single:
        first = {56:1041,63:40209}[rates[c.preview]]
        second = {(56,56):11,(56,63):618,(63,56):557,(63,63):24279}
        expected = first if c.visible==1 else second[tuple(rates[c.preview:c.gate])]
        require(charge==expected,"residual charge")
    return dict(result,charge=charge,rates=rates,fired=fired,spikes=spikes,single=single,scrollbar=changed,
                preview=c.preview,visible_frames=c.visible)


def paired(folder,a,b):
    (x,left),(y,right) = sorted((a,b),key=lambda entry:entry[0]["task"])
    require(x["task"]%2==0 and y["task"]==x["task"]+1 and
            all(x[f]==y[f] for f in ("arm","cue","preview","visible_frames")),"unpaired trials")
    inside,outside = [],[]
    first = None
    for l,r in zip(left,right,strict=True):
        require(l["executed"]==r["executed"] and l["external"]==r["external"],"different histories")
        d,e = (np.frombuffer(k.pixels(folder,s["sensor"]),np.uint8) for s in (l,r))
        diff = (d!=e).reshape(800,1280,3).any(axis=2)
        n = int(diff[80:135].sum())
        inside.append(n)
        outside.append(int(diff.sum())-n)
        if l["sent"]!=r["sent"]:
            first = l["slot"]
            break
    require(all(inside),"missing task contrast")
    return dict(arm=x["arm"],first=x["task"],cue=x["cue"],preview=x["preview"],
                visible=x["visible_frames"],a=x,b=y,joint=x["once"] and y["silent"],
                reverse=y["once"] and x["silent"],equal=x["slots"]==y["slots"],
                pixels=dict(inside=inside,outside=outside,first=first))


def reference(root,study,meta,batches):
    src = root.parent/"H159/tests"
    require(journal.fingerprint(src/"meta.json")==study["baseline"],"baseline")
    ref = k.read(src/"meta.json")
    rows = checked_lines(src/"journal.jsonl",ref["hashes"]["journal.jsonl"])
    originals = {}
    for run in ref["runs"]:
        i = run["first"]
        if rows[i]["task"] in (20,21):
            originals[run["arm"],rows[i]["task"],rows[i]["cue"][0]] = (run,rows[i:i+6])
    matches = []
    for result,seq in batches:
        if result["task"] in (20,21) and len(seq)==6:
            run,prior = originals.pop((result["arm"],result["task"],result["cue"]))
            current = meta["runs"][result["trial"]]
            require(run["before"]==current["before"],"different H159 starting state")
            matches.append(dict(trial=result["trial"],reference=prior[0]["trial"],
                screens=all(all(x[t]==y[t] for t in ("image","after","sensor")) for x,y in zip(prior,seq,strict=True)),
                motor=all(x["sent"]==y["sent"] for x,y in zip(prior,seq,strict=True)),
                net=all(exact(x["net"],y["net"]) for x,y in zip(prior,seq,strict=True)),
                state=run["after"]==current["after"]))
    require(not originals and len(matches)==12,"reference coverage")
    return matches


def video(folder,camera,bands,spans):
    """Match the displayed text to the visually inspected setup during each trial."""
    clock = k.h.lines(folder/"clock.jsonl")
    selected = {}
    for task,start,end in spans:
        ids = [r["frame"] for r in clock if start<=r["captured"]<=end]
        require(ids and ids[0] not in selected,"missing footage")
        for i in range(ids[0],ids[-1]+1):
            selected[i] = task
    values = {i:luma(bands[i]) for i in lab.desk.INDICES}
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
    folder = root/"tests"
    study = lab.verify(root)
    prepared,bands = lab.setup(root)
    entries = prepared["entries"]
    prep = k.camera(root/"setup",prepared["clock"],entries[0]["end"],entries[-1]["end"])
    video(root/"setup",prep,bands,[(t["index"],t["end"],t["end"]+350000) for t in entries])
    meta = k.read(folder/"meta.json")
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H161","tests",study["iso"])
            and prepared["completed"]<=meta["created"] and meta["lessons"]==study["training"]
            and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["setup"]==study["setup"] and sorted(meta["devices"])==k.DEVICES,"provenance")
    require(meta["sources"]=={p:journal.fingerprint(Path(lab.__file__).parent/p) for p in lab.SOURCES}
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"sources")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    events = k.Events(folder,meta["clock"])
    training = k.read(root.parent/"H156/train/audit.json")
    require(training["manifest_sha256"]==study["training"] and training["replayed"],"incomplete training")
    last,peak,first = meta["clock"],0,0
    endpoints,batches,spans = {},[],[]
    for i,(run,c) in enumerate(zip(meta["runs"],replay.schedule(),strict=True)):
        seq = rows[first:first+c.count]
        require(run["first"]==first and seq[0]["i"]==first,"trial index")
        parent = training["endpoints"][run["old"]]
        last,peak,end = verify_run(folder,run,seq,c,i,study,parent,events,last,peak)
        first += len(seq)
        endpoints[run["save"]] = end
        batches.append((score(c,seq,folder),seq))
        spans.append((c.task,seq[0]["t"],seq[-1]["captured"]))
    events.finish()
    require(first==len(rows)==720 and len(endpoints)==108 and
            set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"extent")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"task visibility")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    video(folder,camera,bands,spans)
    pairs = [paired(folder,a,b) for a,b in zip(batches[::2],batches[1::2],strict=True)]
    checks = {m:replay.receipts(setup/"tests"/m,meta["runs"],rows,m) for m in replay.MODES}
    comparison = reference(root,study,meta,batches)
    arms = {a:k.totals([r for r in rows if r["arm"]==a]) for a in lab.lab.ARMS}
    out = dict(protocol="H161",role="tests",manifest_sha256=journal.fingerprint(folder/"meta.json"),
               arms=arms,peak_acquisition=peak,camera=camera,setup_camera=prep,screens=screens,windows=len(rows),
               endpoints=endpoints,trials=len(batches),pairs=pairs,replayed=True,independent=checks["independent"],
               peak=max(r["peak"] for r in checks["replay"]),comparison=comparison)
    journal.store(folder/"audit.json",out)
    print("H159",{k:sum(r[k] for r in comparison)for k in ("screens","motor","net","state")})
    print("Outside",sum(any(p["pixels"]["outside"]) for p in pairs))
    for arm in lab.lab.ARMS:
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
