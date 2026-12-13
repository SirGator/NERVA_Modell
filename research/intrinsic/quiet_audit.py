"""H220. Verify inhibition, matched histories, decoder, guest actions and native restart."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import quiet_study as lab, quiet_build as build, anticipation_audit as ref
from . import anticipation_setup as prep, terminal_audit as k, long_audit as history
from . import anticipate, live_contacts
import subprocess
import numpy as np
from .cue_prepare import luma
from . import clause_audit as previous
from .regulate_audit import trace
from .provisional_audit import state, check_field
from .sequence_origin import raster, archive
from .hundred_audit import exact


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
    require(len(values) == len(bands) == 18,"distinct lines")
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


def verify_quiet(net,inputs,arm,seen,counts):
    familiar = [v for v in inputs if seen[v]>=2]
    excite = [sum(c[x]>=2 for x in familiar) for c in counts]
    expected = lab.respond(len(familiar),excite,arm,[0]*4)
    require(expected==net["quiet"] and all(b["inhibition"]==int(expected["connected"])
            for b in net["bins"]), "inhibition or learning in test")


def compare(before,after):
    """Stop at a different input or at the first differing *sent* key.

    Only a common observation and action history supports a causal comparison.
    The two motor states themselves can diverge from the preview onward.
    """
    first = None
    require(len(before)==len(after)==9,"incomplete comparison")
    for j,(a,b) in enumerate(zip(before,after,strict=True)):
        require(a["task"]==b["task"] and a["slot"]==b["slot"]==j,"unpaired trials")
        if any(a[f]!=b[f] for f in ("sensor","image","executed")):
            return dict(reason="input",slot=j,first_inhibition=first)
        x,y = a["net"],b["net"]
        require(x["prediction"]==y["prediction"] and x["local"]==y["local"] and
                x["quiet"]==dict(y["quiet"],connected=False),"different upstream prediction")
        for u,v in zip(x["bins"],y["bins"],strict=True):
            require(all(u[f]==v[f] for f in ("relay","core","traffic","motor_arrivals","copy")),
                    "different upstream inputs")
        if y["quiet"]["connected"] and first is None:
            first = j
        if first is None:
            require(exact(x,y),"different motor output before inhibition")
        if a["sent"]!=b["sent"]:
            return dict(reason="choice",slot=j,first_inhibition=first,reference=a["sent"],actual=b["sent"],
                        impulses=[sum(n["motor"]) for n in (x,y)])
    return dict(reason="same",slot=None,first_inhibition=first)


def historical(rows,baseline):
    checked = 0
    for a,b in zip(rows[:72],baseline[-72:],strict=True):
        require((a["arm"],b["arm"])==("open","tolerant") and all(a[f]==b[f] for f in
                ("image","sensor","after","executed","sent","slot","task")),"unmatched H217 control")
        net = {k:v for k,v in a["net"].items() if k!="quiet"}
        net["bins"] = [{k:v for k,v in bin.items() if k!="inhibition"} for bin in net["bins"]]
        require(exact(net,b["net"]),"different H217 dynamics with disconnected pathway")
        checked+=1
    return checked


def report(folder,rows,refs,masks,base):
    out = ref.report(folder,rows,refs,masks)
    out["known_now"] = out.pop("transfer")  # H217 already exposed both new endings.
    own = [r for r in rows if r["role"]=="own"]
    out["inhibited"] = sum(r["net"]["quiet"]["connected"] for r in own)
    out["inhibited_pauses"] = sum(r["net"]["quiet"]["connected"] and not r["sent"] for r in own)
    out["comparisons"] = [compare(base[i:i+9],rows[i:i+9]) for i in range(0,len(rows),9)]
    return out


def audit(root,quick):
    folder = root/"tests"
    study = build.verify(root)
    learned = lab.course(root)
    meta = k.read(folder/"meta.json")
    iso,bands,masks,setup = prep.setup(root.parent/"H217")
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H220","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==journal.fingerprint(root.parent/"H217/setup/meta.json")
            and iso==study["iso"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==lab.sources() and meta["course"]==journal.fingerprint(root/"course.json")
            and learned["completed"]<=meta["created"] and k.read(root.parent/"H217/setup/meta.json")["completed"]<=meta["created"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==216 and len(meta["runs"])==24,"coverage")
    old = root.parent/"H211/train/audit.json"
    require(journal.fingerprint(old)==study["training"],"changed demonstration references")
    refs = [set(line) for line in k.read(old)["demo_line_hashes"]]
    layer = ref.course_state(root,learned)
    training = [r["net"] for r in k.h.lines(root/"course.jsonl")]
    lab.verify_against_original(root,training)
    counts = lab.check_quiet(root,training)
    require([len(c) for c in counts]==learned["quiet_contacts"] and
            [sum(n==2 for n in c.values()) for c in counts]==learned["quiet_confirmed"],"contacts")
    model,_,_ = live_contacts.history(root/"course.nvm",lab.END)
    saved = lab.old.header(root/"course.nvm")["prediction"]
    start = learned["endpoint"]
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents = {},{}
    for spec,run in zip(lab.schedule(),meta["runs"],strict=True):
        arm,part,j,task = spec
        save = f"tests/states/{arm}-{part}.nvm"
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (j*9,arm,part,arm,9,"course.nvm",start["sha256"],save,lab.END,[]),"checkpoint history")
        end = state(root,save,run["after"],lab.END+32*9,run["pending"])
        batch = rows[j*9:(j+1)*9]
        last,peak = ref.verify_run(folder,run,start,end,batch,events,last,peak)
        check_field(root,run,batch,True)
        require(lab.old.header(root/save)["prediction"]==saved,"prediction learned during test")
        previous,inputs = None,None
        for r in batch:
            if r["sensor"]!=previous:
                inputs = anticipate.features(raster(folder,r),"pooled")
                previous = r["sensor"]
            ref.check_prediction(r["net"],inputs,"tolerant",layer,model.on,learned)
            verify_quiet(r["net"],inputs,arm,layer.seen,counts)
        currents[save] = trace(root,run,start,end,batch,True)
        endpoints[save] = end
        print("checked",j,task,flush=True)
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+8]["captured"]) for g in rows[::9]])
    _,_,previous = archive(root.parent/"H217","tests")
    matched = historical(rows,previous)
    groups = {arm:report(folder,[r for r in rows if r["arm"]==arm],refs,masks,rows[:72]) for arm in lab.TEST}
    out = dict(protocol="H220",matched_h217=matched,currents=currents,role="tests",manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),endpoints=endpoints,peak_acquisition=peak,camera=camera,
               historical_setup=setup,screens=screens,arms=groups,demo_line_hashes=[sorted(v) for v in refs],
               windows=len(rows),trials=len(rows)//9,primary=sum(v["primary"] for v in groups.values()),replayed=False)
    if not quick:
        out["peak"] = k.replay(root,"tests",study,meta,rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)
    print("verified",len(rows),out["primary"],"/",out["trials"],flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.quick)
