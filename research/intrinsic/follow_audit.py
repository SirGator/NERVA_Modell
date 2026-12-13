"""H223. Audit the external handover and two guest responses per neural continuation."""
import argparse
import os
from pathlib import Path
import subprocess

import numpy as np
from observatory import journal
from .audit import require
from . import follow_study as lab, follow_lines, terminal_audit as k, long_audit as history
from . import anticipation_audit as ref, quiet_audit as quiet, route_audit
from . import anticipate, live_contacts, clause_audit as previous
from .cue_prepare import luma
from .hundred_audit import exact
from .pool_audit import stats
from .regulate_audit import trace
from .scale_audit import recorded_budget
from .provisional_audit import state, check_field
from .sequence_origin import raster, archive


def video(folder,camera,bands,spans,*,task_count=26):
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
    require(len(values) == len(bands) == task_count,"distinct lines")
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


def verify_run(folder,run,start,end,rows,events,last,peak,spec,*,typing=lab.typing):
    arm,part,trial,first,second = spec
    info = run["info"]
    recorded_budget(run["budget"],k.N,peak,info["peak"])
    require(info["bytes"]==(folder.parent/run["save"]).stat().st_size and
            info["header"]==dict(n=k.N,tick=start["tick"],seed=71) and last<=info["start"]<=info["ready"]
            and rows[-1]["captured"]<=info["saving"]<=info["finished"],"model timing or checkpoint size")
    prev,core,ever,when = start["last_action"],start["core"],start["ever"],info["ready"]
    for slot,r in enumerate(rows):
        i = run["first"]+slot
        role = "own" if slot else "preview"
        task,stage = (first,"first") if slot<9 else (second,"second")
        require((r["i"],r["trial"],r["episode"],r["task"],r["slot"],r["arm"],r["role"],r["demo_task"],r["stage"])
                ==(i,trial,part,task,slot,arm,role,-1,stage),"trial order")
        require(when<=r["t"]<=r["decided"]<=r["released"]<=r["captured"],"frame order")
        if not slot:
            events.event("restore",[trial,0,first],when,r["t"])
            events.event("handover",[trial,0,role],events.last+550000,r["t"])
        elif slot==9:
            events.event("document",[trial,9,second],when,r["t"])
            if arm=="reset":
                events.event("desktop",[trial,9,first],events.last,r["t"])
            typing(events,second,events.last,r["t"])
            events.event("handover",[trial,9,role],events.last+1_000_000,r["t"])
        else:
            require(r["image"]==rows[slot-1]["after"],"unobserved transition")
        require(r["executed"]==prev and r["external"]==r["perturb"]==[] and
                r["sent"]==(r["net"]["keys"] if slot else []),"motor copy or gate")
        core,ever = route_audit.check_net(r,run["tick"]+32*slot,core,ever,True,
                                         shape=(1_012_375,52_044_805),relay=True)
        if r["sent"]:
            events.tap(r["sent"],r["decided"],r["released"],"neuronal")
        require(r["captured"]-r["released"]>=(480000 if r["sent"]==["ret"] else 200000),"settling interval")
        prev,when = r["sent"],r["captured"]
    require((prev,core,ever)==(end["last_action"],end["core"],end["ever"]) and
            start["weights"]==end["weights"],"endpoint")
    return info["finished"],max(peak,info["peak"])


def differences(folder,a,b):
    def contrast(field):
        x,y = (np.frombuffer(k.pixels(folder,r[field]),np.uint8).reshape(800,1280,3) for r in (a,b))
        d = np.any(x!=y,axis=2)
        task = int(d[80:135].sum())
        panel = int(d[:27].sum())
        terminal = int(d[264:321,230:1032].sum())
        return dict(task=task,panel=panel,terminal=terminal,other=int(d.sum())-task-panel-terminal)
    return dict(rgb=contrast("image"),sensor=contrast("sensor"))


def matched(folder,rows,origin):
    """Compare past *states* via deterministic replay on identical observations."""
    old = {(r["task"],r["slot"]):r for r in origin if r["arm"]=="local"}
    count = 0
    for v in rows:
        if v["slot"]<9:
            a = old[v["task"],v["slot"]]
            require(all(a[k]==v[k] for k in ("sent","executed","sensor","image","after")) and
                    exact(a["net"],v["net"]),"different initial task or starting history")
            count+=1
    pairs = []
    for part in range(8):
        x,y = (rows[17*(part+offset)+9] for offset in (0,8))
        require(x["task"]==y["task"] and x["executed"]==y["executed"],"mismatched second task")
        delta = differences(folder,x,y)
        require(not delta["rgb"]["task"] and not delta["sensor"]["task"],"different second text")
        pairs.append(dict(task=x["task"],delta=delta))
    return count,pairs


def report(folder,rows,refs,arm):
    trials = []
    own = []
    for i in range(0,len(rows),17):
        sequence = rows[i:i+17]
        first = ref.outcome(sequence[1:9],folder,refs)
        turns = sequence[9:]
        own.extend(turns)
        s = follow_lines.score(turns,folder,refs,arm,first)
        s.update(previous=first,both=first["primary"] and s["primary"],
                 repeated=first["task"]%2==s["task"]%2,
                 changed=differences(folder,sequence[8],turns[0]),
                 quiet=[r["net"]["quiet"]["connected"] for r in turns],
                 predictions=[[k.PORTS[p] for p in r["net"]["prediction"]["fired"]] for r in turns],
                 motor=[sum(r["net"]["motor"]) for r in turns])
        trials.append(s)
    return dict(trials=trials,all_windows=stats(rows),own=stats(own),
                previous=sum(t["previous"]["primary"] for t in trials),
                inhibited=sum(sum(t["quiet"]) for t in trials),
                relay=sum(sum(b["relay"]) for r in own for b in r["net"]["bins"]),
                **{f:sum(t[f] for t in trials) for f in ("primary","both","first","first_free","exact",
                   "wrong_command","intermediate","backspaces","enters","pauses")})


def audit(root,quick):
    folder,prior = root/"tests",root.parent/"H220"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,setup = lab.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H223","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==study["setup"]
            and iso==study["iso"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==lab.sources() and meta["course"]==study["course"]
            and k.read(root/"setup/meta.json")["completed"]<=meta["created"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==272 and len(meta["runs"])==16,"coverage")
    _,baseline,origin = archive(prior,"tests")
    refs = [set(line) for line in baseline["demo_line_hashes"]]
    learned = lab.old.course(prior)
    layer = ref.course_state(prior,learned)
    counts = lab.old.check_quiet(prior,[r["net"] for r in k.h.lines(prior/"course.jsonl")])
    model,_,_ = live_contacts.history(root/"course.nvm",lab.START)
    saved = lab.old.old.header(root/"course.nvm")["prediction"]
    start = study["parent"]
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents = {},{}
    for spec,run in zip(lab.schedule(),meta["runs"],strict=True):
        arm,part,j,first,second = spec
        save = f"tests/states/{arm}-{part}.nvm"
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (j*17,arm,part,"local",17,"course.nvm",start["sha256"],save,lab.START,[]),"checkpoint history")
        end = state(root,save,run["after"],lab.START+32*17,run["pending"])
        batch = rows[j*17:(j+1)*17]
        last,peak = verify_run(folder,run,start,end,batch,events,last,peak,spec)
        check_field(root,run,batch,True)
        require(lab.old.old.header(root/save)["prediction"]==saved,"prediction learned during test")
        seen,inputs = None,None
        for r in batch:
            if r["sensor"]!=seen:
                inputs = anticipate.features(raster(folder,r),"pooled")
                seen = r["sensor"]
            ref.check_prediction(r["net"],inputs,"tolerant",layer,model.on,learned)
            quiet.verify_quiet(r["net"],inputs,"local",layer.seen,counts)
        currents[save] = trace(root,run,start,end,batch,True)
        endpoints[save] = end
        print("checked",j,first,second,flush=True)
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                               for g in rows if g["slot"] in (0,9)])
    common,pairs = matched(folder,rows,origin)
    groups = {arm:report(folder,[r for r in rows if r["arm"]==arm],refs,arm) for arm in lab.TEST}
    out = dict(protocol="H223",matched_h220=common,pairs=pairs,currents=currents,role="tests",
               manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),line_check=journal.fingerprint(Path(follow_lines.__file__)),
               endpoints=endpoints,peak_acquisition=peak,camera=camera,historical_setup=setup,screens=screens,
               arms=groups,demo_line_hashes=[sorted(v) for v in refs],windows=len(rows),trials=16,
               primary=sum(v["primary"] for v in groups.values()),both=sum(v["both"] for v in groups.values()),
               replayed=False)
    if not quick:
        out["peak"] = k.replay(root,"tests",study,meta,rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)
    print("verified",len(rows),out["both"],"/",out["trials"],flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.quick)
