"""H192. Verify live training and tests against the plan, camera and complete model."""
import argparse
from hashlib import sha256
import os
import subprocess
from pathlib import Path

import numpy as np

from observatory import journal
from .audit import require
from .cue_prepare import luma
from . import clause_audit as previous
from . import order_audit, route_audit, terminal_audit as k
from . import sequence_study as lab, sequence_replay as path
from .scale_audit import recorded_budget
from .long_audit import checked_lines


def video(folder,camera,bands,spans):
    """Report the original 24-level test even when the independent text check passes.

    The second check uses every distinct calibrated line. No phase may pass it
    if a competing line is within twice the observed maximum luma error.
    Both checks concern only the compressed camera, never the lossless inputs.
    """
    try:
        previous.video(folder,camera,bands,spans)
    except ValueError as exc:
        require(str(exc) == "task band video discrepancy" and camera["max_error"] > 24,
                "unexpected camera error")
    else:
        camera["strict"] = True
        return
    times = k.h.lines(folder/"clock.jsonl")
    frames = {}
    for task,start,end in spans:
        ids = [r["frame"] for r in times if start <= r["captured"] <= end]
        for i in range(ids[0],ids[-1]+1):
            frames[i] = task
    values = {band:luma(band) for band in bands if band is not None}
    require(len(values) == len(set(lab.TEXTS)) == 4,"distinct lines")
    margin = 256
    cmd = ["ffmpeg","-v","error","-nostdin","-xerror","-threads","2","-i",folder/"guest.mp4",
           "-filter_threads","1","-vf","crop=1280:55:0:80:exact=1,extractplanes=y",
           "-pix_fmt","gray","-f","rawvideo","-"]
    outliers = []
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for i in range(camera["frames"]):
            raw = proc.stdout.read(1280*55)
            require(len(raw) == 1280*55, "short camera recording")
            if i not in frames:
                continue
            t = frames[i]
            sample = np.frombuffer(raw,np.uint8)
            err = np.abs(sample-values[bands[t]])
            alternative = min(int(np.abs(sample-v).max()) for band,v in values.items() if band != bands[t])
            margin = min(margin,alternative-2*int(err.max()))
            require(margin > 0, "ambiguous camera text")
            for j in np.flatnonzero(err > 24):
                outliers.append([i,t,int(j%1280),int(j//1280)+80,int(values[bands[t]][j]),int(sample[j]),alternative])
        require(not proc.stdout.read(1) and not proc.wait(), "camera decode")
    require(len(frames) == camera["compared"] and outliers and
            max(abs(a[4]-a[5]) for a in outliers) == camera["max_error"],"secondary decode")
    camera.update(strict=False,margin=margin,exceptions=outliers)
    print(folder.name,"strict video check failed",len(outliers),"pixels in",
          len({o[0] for o in outliers}),"frames, minimum margin",margin,flush=True)


def score(trial,c,batch):
    gate,cue = c["gate"],c["cue"]
    own = batch[gate:]
    slots = [next(iter(r["sent"]),None) for r in own]
    keys = [x for x in slots if x is not None]
    visible = batch[-1]["after"] == batch[len(cue)]["image"] if cue else None
    exact = bool(cue) and keys == cue and visible
    silent = not keys and all(r["image"] == r["after"] == batch[0]["image"] for r in own)
    passed = (exact if c["task"] == 78 else silent) if cue else None
    return dict(trial=trial,arm=c["arm"],task=c["task"],cue=cue,slots=slots,visible=visible,
                exact=exact,silent=silent,passed=passed,keys=keys,
                first=bool(cue) and slots[0] == cue[0],reverse=len(cue)==2 and cue[0]!=cue[1] and keys==cue[::-1],
                fired=[r["net"]["local"]["fired"] for r in batch])


def verify_run(root,study,run,c,trial,rows,events,last,peak):
    arm,part = c["arm"],c["part"]
    task,cue,gate = c["task"],c["cue"],c["gate"]
    old,before,tick,binary = lab.origin(study,arm)
    parent = study["parents"][old]
    require((run["old"],run["before"],run["tick"],run["previous"],run["binary"]) ==
            (old,before,tick,[],binary) and (parent["sha256"],parent["tick"],parent["last_action"]) ==
            (before,tick,[]) and (run["arm"],run["part"],run["save"],run["count"],run["first"]) ==
            (arm,part,f"tests/states/{arm}-{part}.nvm",10,10*trial) and gate == len(cue)*2,
            "branch history")
    proc = run["info"]
    recorded_budget(run["budget"],k.N,peak,proc["peak"])
    require(proc["header"] == dict(n=k.N,tick=tick,seed=71) and last <= proc["start"] <= proc["ready"]
            and rows[-1]["captured"] <= proc["saving"] <= proc["finished"]
            and proc["bytes"] == (root/run["save"]).stat().st_size,"execution clock or size")
    core,ever,when = parent["core"],parent["ever"],proc["ready"]
    lab.actions(events,trial,task,lab.new_scene(trial),when,rows[0]["t"])
    events.event("handover",[trial,0,"observe" if gate else "own"],events.last+1_000_000,rows[0]["t"])
    require(rows[0]["image"] == rows[gate]["image"] == study["images"][str(task)],"blank input line")
    prev = []
    script = cue + ["backspace"]*len(cue)
    for i,r in enumerate(rows):
        own = i >= gate
        demo = [] if own else [script[i]]
        sent = r["net"]["keys"] if own else []
        require((r["i"],r["trial"],r["arm"],r["episode"],r["task"],r["slot"],r["gate"],r["cue"],
                 r["role"],r["external"],r["executed"],r["sent"]) ==
                (trial*10+i,trial,arm,part,task,i,gate,cue,"own" if own else "observe",demo,prev,sent),
                "who pressed the key or received the copy")
        require(when <= r["t"] <= r["decided"] <= r["released"] <=
                r["captured"]-(480000 if sent == ["ret"] else 200000), "window clock")
        if sent or demo:
            events.tap(sent or demo,r["decided"],r["released"],"demo" if demo else "neuronal")
        if i:
            require(rows[i-1]["after"] == r["image"],"unobserved screen transition")
        if not own:
            require(r["after"] != r["image"],"missing demonstration")
            if i >= len(cue):
                require(r["after"] == rows[gate-i-1]["image"], "incomplete erasure")
        net = r["net"]
        require(net["local"]["coupled"] and net["dendritic"]["n"] == 288 and
                all(net["local"][key] == 0 for key in ("up","down","formed","removed")),"plasticity")
        core,ever = route_audit.check_net(r,tick,core,ever,True,shape=lab.lab.build.SHAPE,relay=True)
        when,tick,prev = r["captured"],tick+32,sent
    end = order_audit.endpoint(root,run)
    require((end["weights"],end["core"],end["ever"],run["pending"]) ==
            (parent["weights"],core,ever,prev),"endpoint")
    return proc["finished"],max(peak,proc["peak"]),end


def screens(folder,rows,bands):
    counts = k.images(folder,rows,bands)
    require(counts["matching_task_band"] == len(rows),"task missing")
    pixels,surfaces = {},{}
    for r in rows:
        if not r["slot"]:
            history = []
        for field in ("image","after"):
            key = r[field]
            if key not in pixels:
                rgb = k.pixels(folder,key)
                pixels[key] = rgb[k.BAND],sha256(rgb[:k.BAND.start]+rgb[k.BAND.stop:]).digest()
            band,rest = pixels[key]
            require(band == bands[r["task"]] and surfaces.setdefault(tuple(history),rest) == rest,
                    "different background at same action history")
            if field == "image":
                history.extend(r["sent"] or r["external"])
    # The images for each distinct demonstrated prefix must actually be distinct.
    prefixes = {tuple(cue[:i]) for cue in lab.CUES for i in range(len(cue)+1)}
    require(len({surfaces[h] for h in prefixes}) == len(prefixes), "indistinct visible prefixes")
    return dict(counts,backgrounds=len(surfaces),prefixes=len(prefixes))


def paired(scores):
    index = {(s["arm"],tuple(s["cue"]),s["task"]):s for s in scores}
    require(len(scores) == len(index) == 44, "condition coverage")
    out = []
    for arm in lab.ARMS:
        for cue in lab.CUES:
            a,b = (index[arm,tuple(cue),task] for task in (78,79))
            out.append(dict(arm=arm,cue=cue,trials=[a["trial"],b["trial"]],copy=a["exact"],wait=b["silent"],
                            joint=a["passed"] and b["passed"],same=a["slots"] == b["slots"]))
    return out


def audit(root,setup):
    study = lab.verify(root)
    folder = root/"tests"
    prepared,bands = lab.setup(root)
    entries = prepared["entries"]
    prep = k.camera(root/"setup",prepared["clock"],entries[0]["end"],entries[-1]["end"])
    video(root/"setup",prep,bands,[(t["index"],t["end"],t["end"]+350000) for t in entries])
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],meta["iso"]) == ("H192","tests",study["iso"]) and meta["completed"]
            and prepared["completed"] <= meta["created"] and meta["lessons"] == study["training"]
            and meta["setup"] == study["setup"] and meta["study"] == journal.fingerprint(root/"study.json")
            and sorted(meta["devices"]) == k.DEVICES and meta["sources"] == study["sources"], "recording")
    require(meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
            ("guest.mp4","journal.jsonl","actions.jsonl","clock.jsonl")}, "files")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows) == 440, "extent")
    events = k.Events(folder,meta["clock"])
    last,peak,measured = meta["clock"],0,0
    endpoints,paths,scores,spans = {},{},[],[]
    for i,(run,c) in enumerate(zip(meta["runs"],lab.schedule(),strict=True)):
        seq = rows[10*i:10*i+10]
        last,peak,end = verify_run(root,study,run,c,i,seq,events,last,peak)
        receipt = k.read(setup/"receipts"/f"{i}.json")
        require(receipt["identity"] == path.identity(study,run,seq) and receipt["peak"] > 0
                and journal.fingerprint(root/run["old"]) == run["before"], "replay identity")
        measured = max(measured,receipt["peak"])
        endpoints[run["save"]] = end
        paths[run["save"]] = receipt["verified"]
        scores.append(score(i,c,seq))
        spans.append((c["task"],seq[0]["t"],seq[-1]["captured"]))
        print("checked",run["save"],scores[-1]["keys"],flush=True)
    events.finish()
    require(len(endpoints) == 44 and set(endpoints) ==
            {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "states")
    displays = screens(folder,rows,bands)
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    video(folder,camera,bands,spans)
    arms = {a:k.totals([r for r in rows if r["arm"] == a]) for a in lab.ARMS}
    pairs = paired(scores)
    for p in pairs:
        print(p,flush=True)
    report = dict(protocol="H192",role="tests",manifest_sha256=journal.fingerprint(folder/"meta.json"),
                  source=journal.fingerprint(Path(__file__)),path=journal.fingerprint(Path(path.__file__)),
                  arms=arms,peak_acquisition=peak,camera=camera,calibration=prep,screens=displays,windows=440,
                  trials=44,endpoints=endpoints,replayed=True,peak=measured,paths=paths,scores=scores,pairs=pairs)
    journal.store(folder/"audit.json",report)
    print("passed",flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("setup",type=Path)
    args = cli.parse_args()
    audit(args.archive.resolve(),args.setup.resolve())
