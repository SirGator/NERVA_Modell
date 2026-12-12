"""H152. Check complete screen, physical setup, original baseline and paired response."""
import argparse
from hashlib import sha256
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from .hundred import GIB
from .hundred_audit import exact
from .long_audit import checked_lines
from . import context_audit as prior, layout_study as lab, layout_replay as replay
from . import route_audit, terminal_audit as k
from .letter_optics import sensor
from .pattern_counts import counts


def check_run(folder,run,rows,condition,study,events,last,peak):
    arm,part,trial,task,cue = condition
    start = study["parent"]
    tick = start["tick"]
    path = f"tests/states/{arm}-{part}.nvm"
    require((run["old"],run["before"],run["tick"],run["previous"],run["binary"]) ==
            ("start.nvm",start["sha256"],tick,[],"hold") and
            (run["arm"],run["part"],run["save"],run["count"],run["first"]) ==
            (arm,part,path,6,6*trial), "history")
    guard,proc = run["budget"],run["info"]
    require(guard["previous_peak"]==peak and guard["raw_bytes"]==46*k.N and
            guard["reserve"]==max(46*k.N+GIB,peak+256*2**20) and guard["disk"]>=88*k.N+4*GIB and
            guard["available"]>=guard["reserve"]+6*GIB and 0<proc["peak"]<guard["reserve"] and
            proc["bytes"]==(folder.parent/path).stat().st_size, "memory guard")
    require(proc["header"]==dict(n=k.N,tick=tick,seed=71) and last<=proc["start"]<=proc["ready"] and
            rows[-1]["captured"]<=proc["saving"]<=proc["finished"], "clock")
    prior.pictures(rows,False,False)
    events.event("restore",[trial,0,task],proc["ready"],rows[0]["t"])
    wait = 550000
    for keys,pause in lab.controls(arm):
        events.tap(keys,events.last+wait,rows[0]["t"])
        wait = round(pause*1e6)
    events.event("handover",[trial,0,"observe"],events.last+wait,rows[0]["t"])
    core,ever,prev,when = start["core"],start["ever"],[],events.last
    for slot,r in enumerate(rows):
        own = slot>=2
        sent = r["net"]["keys"] if own else []
        demo = [] if own else ["backspace"] if slot else cue
        require((r["i"],r["arm"],r["trial"],r["episode"],r["task"],r["slot"],r["cue"],
                 r["role"],r["external"],r["sent"],r["executed"]) ==
                (6*trial+slot,arm,trial,part,task,slot,cue,"own" if own else "observe",
                 demo,sent,prev), "gate or feedback")
        require(when<=r["t"]<=r["decided"]<=r["released"]<=r["captured"]-
                (480000 if sent==["ret"] else 200000), "key timing")
        if sent or demo:
            events.tap(sent or demo,r["decided"],r["released"],"neuronal" if sent else "demo")
        prev,when = sent,r["captured"]
        require(r["net"]["dendritic"]["n"]==96, "learning in test")
        core,ever = route_audit.check_net(r,tick,core,ever,True,shape=lab.old.build.SHAPE,relay=True)
        tick += 32
    end = prior.endpoint(folder.parent,run)
    require(run["pending"]==prev and end["weights"]==start["weights"] and
            (end["core"],end["ever"])==(core,ever), "checkpoint state")
    return proc["finished"],max(peak,proc["peak"]),end


def baseline(root,study,runs,rows):
    folder = root.parent/"H149/tests"
    require(journal.fingerprint(folder/"meta.json")==study["reference"], "H149 tests changed")
    meta = k.read(folder/"meta.json")
    old = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"],keep=lambda i:i<120)
    saved = {(r["task"],r["cue"][0]):r["trial"] for r in old if r["slot"]==0 and r["cue"]}
    for i in range(12):
        batch = rows[6*i:6*i+6]
        j = saved[batch[0]["task"],batch[0]["cue"][0]]
        for x,y in zip(batch,old[6*j:6*j+6],strict=True):
            require(all(x[k]==y[k] for k in ("image","sensor","after","executed","sent","external")) and
                    exact(x["net"],y["net"]), "baseline changed")
        require(runs[i]["after"]==meta["runs"][j]["after"], "baseline endpoint")


# All 6 images of trial 33 have a different Mousepad button in the Xfce panel.
# Bind this post hoc finding to the inspected full top strips, before AND after
# attenuation. Other pixels outside the task must still match exactly.
PANEL = 33
STRIPS = {
    "image": ("c4d0ef6cf3f3be425007e5ee9e2a04137f4e0a136996ba7ecf2c74a554af3f2b",
              "575b2a1c2744f5014c95738872aac2616c0c8af208c6ac3ffb7aa41b16d4b1fb",269),
    "sensor": ("39adce5ec722b4e509f47389be947fc6f63d23fb19802ec25264bedda2782096",
               "f22cbfbc85fd18c3d0354ec26659ba681125246157d592789f552af8dda2f90d",262),
}


def panel_check(folder,rows):
    for j in range(6):
        base,actual = (rows[6*i+j] for i in (PANEL%12,PANEL))
        for key,(a,b,n) in STRIPS.items():
            x,y = (np.frombuffer(k.pixels(folder,r[key]),np.uint8).reshape(800,1280,3)
                   for r in (base,actual))
            mask = (x!=y).any(axis=2)
            mask[80:135] = False
            require(sha256(x[:80]).hexdigest()==a and sha256(y[:80]).hexdigest()==b and
                    mask.sum()==mask[1:27,101:305].sum()==n, "unreviewed panel change")
    return dict(trial=PANEL,windows=6,raw=STRIPS["image"][2],sensor=STRIPS["sensor"][2])


def paired(folder,rows):
    pairs = []
    for i in range(0,48,2):
        left,right = rows[6*i:6*i+6],rows[6*i+6:6*i+12]
        a,b = prior.score_trial(left),prior.score_trial(right)
        require(a["task"]+1==b["task"] and a["task"] in (14,16,18) and a["arm"]==b["arm"], "pair")
        pixels = prior.compare_prompt(folder,left,right)
        affected = i+1==PANEL
        outside = [STRIPS["sensor"][2]]*6 if affected else [0]*len(pixels["inside"])
        require(all(pixels["inside"]) and pixels["outside"]==outside,"unmatched pixels")
        pairs.append(dict(arm=a["arm"],cue=a["cue"],first=a["task"],a=a,b=b,pixels=pixels,
                          panel=affected,joint=a["once"] and b["silent"],reverse=b["once"] and a["silent"]))
    return pairs


def screens(folder,rows,bands):
    panel = panel_check(folder,rows)
    expected = []
    normalized = []
    for r in rows:
        digest = bands[r["arm"]][r["task"]]
        band = k.pixels(folder,r["image"])[k.BAND]
        require(sha256(band).hexdigest()==digest, "unknown document")
        if band not in expected:
            expected.append(band)
        normalized.append(dict(r,task=expected.index(band)))
    require(len(expected)==24,"indistinct prompts")
    audit = k.images(folder,normalized,expected)
    require(audit["matching_task_band"]==len(rows),"visibility")
    changes = []
    for trial in range(12,48):
        part = trial%12
        changed = []
        for slot in range(3):
            a,b = (sensor(folder,rows[6*j+slot]) for j in (part,trial))
            require((trial==PANEL or np.array_equal(a[:80],b[:80])) and np.array_equal(a[135:],b[135:]) and
                    not np.array_equal(a[80:135],b[80:135]), "unmatched screen")
            changed.append(int(np.count_nonzero(np.any(a!=b,axis=2))))
        changes.append(changed)
    translations = []
    for offset in (0,24):
        for j in range(12):
            a,b = (sensor(folder,rows[6*(j+offset+t)]) for t in (0,12))
            x,y = (im[80:135,2:-2] for im in (a,b))
            d = int(np.count_nonzero(np.any(np.roll(x,198,axis=1)!=y,axis=2)))
            h = [counts(frame.sum(2,dtype=np.int16)) for frame in (a,b)]
            translations.append(dict(trial=j+offset,pixels=d,codes=int(np.count_nonzero(h[0]!=h[1]))))
    return dict(**audit,panel=panel,changes=changes,translations=translations)


def audit(root,dest):
    from .layout_bands import BANDS
    folder = root/"tests"
    study,meta = lab.verify(root),k.read(folder/"meta.json")
    setup = root.parent/"H149/setup/meta.json"
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==
            ("H152","tests",k.read(setup)["iso"]) and sorted(meta["devices"])==k.DEVICES and
            meta["study"]==journal.fingerprint(root/"study.json") and
            meta["setup"]==journal.fingerprint(setup), "manifest")
    require(meta["sources"]=={p:journal.fingerprint(Path(__file__).parent/p) for p in lab.SOURCES}
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")}, "sources")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==288 and len(meta["runs"])==48,"extent")
    events = k.Events(folder,meta["clock"])
    last,peak = meta["clock"],0
    endpoints,reports = {},[]
    for run,c in zip(meta["runs"],lab.schedule(),strict=True):
        i = c[2]
        batch = rows[i*6:i*6+6]
        last,peak,end = check_run(folder,run,batch,c,study,events,last,peak)
        endpoints[run["save"]] = end
        report = k.read(dest/f"{i}.json")
        require(report.pop("identity")==replay.identity(run,batch),"replay receipt")
        reports.append(report)
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "endpoints")
    baseline(root,study,meta["runs"],rows)
    screen = screens(folder,rows,BANDS)
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    pairs = paired(folder,rows)
    arms = {a:k.totals([r for r in rows if r["arm"]==a]) for a in lab.LAYOUTS}
    out = dict(protocol="H152",role="tests",manifest_sha256=journal.fingerprint(folder/"meta.json"),
               arms=arms,peak_acquisition=peak,camera=camera,screens=screen,windows=len(rows),
               endpoints=endpoints,trials=len(meta["runs"]),pairs=pairs,replayed=True,
               independent=reports,peak=max(r["peak"] for r in reports))
    journal.store(folder/"audit.json",out)
    print(camera,peak)
    for a in lab.LAYOUTS:
        print(a,[(r["first"],r["cue"],r["a"]["slots"],r["b"]["slots"]) for r in pairs if r["arm"]==a])
    print("passed",flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("receipts",type=Path)
    args = cli.parse_args()
    audit(args.archive.resolve(),args.receipts.resolve())
