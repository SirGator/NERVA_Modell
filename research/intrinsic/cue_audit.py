"""H136. Validate physical inputs, actual screen effects, clocks and independently replayed cases."""
import argparse
from collections import defaultdict
import os
from pathlib import Path
import numpy as np

from observatory import journal
from .audit import require
from . import cue_build as build, cue_prepare, cue_replay, cue_sensors, cue_study as lab
from . import local_audit, route_audit, terminal_audit as k, long_audit as history
from .cue_score import score, trial as result
from .hundred import GIB
from .local_build import SHAPE
from .pool_audit import stats


def seen(root):
    folder = root.parent/"H135/train"
    data = k.read(folder/"audit.json")
    meta = k.read(folder/"meta.json")
    require(data["replayed"] and data["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "H135")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"],keep=lambda i:i<128)
    require(len(rows)==128 and all(r["arm"]=="coupled" for r in rows), "history missing")
    return {p for r in rows for p in r["executed"]}


def verify_trial(folder, entry, rows, info, task, cue, events, last, peak):
    arm, ep, trial = entry["arm"],entry["part"],entry["first"]//5
    start = info["parent"]
    guard, proc = entry["budget"],entry["info"]
    require(guard["previous_peak"]==peak and guard["raw_bytes"]==46*k.N and
            guard["reserve"]==max(46*k.N+GIB,peak+256*2**20) and guard["disk"]>=88*k.N+4*GIB and
            guard["available"]>=guard["reserve"]+6*GIB and 0<proc["peak"]<guard["reserve"] and
            proc["bytes"]==(folder.parent/entry["save"]).stat().st_size,"memory guard")
    require(proc["header"]==dict(n=k.N,tick=build.START,seed=71) and last<=proc["start"]<=proc["ready"]
            and rows[-1]["captured"]<=proc["saving"]<=proc["finished"], "execution clock")
    prev,core,ever,when = start["last_action"],start["core"],start["ever"],proc["ready"]
    require(prev==entry["previous"],"first feedback")
    events.event("restore",[trial,0,task],when,rows[0]["t"])
    events.event("handover",[trial,0,"observe"],events.last+550000,rows[0]["t"])
    for slot,r in enumerate(rows):
        role,ext,sent = ("own",[],r["net"]["keys"]) if slot else ("observe",cue,[])
        require((r["arm"],r["trial"],r["episode"],r["task"],r["slot"],r["cue"],r["role"],r["sent"],
                 r["external"],r["executed"])==(arm,trial,ep,task,slot,cue,role,sent,ext,prev), "gate or copy")
        require(when<=r["t"]<=r["decided"]<=r["released"]<=r["captured"]-(480000 if sent==["ret"] else 200000),
                "window clock")
        if sent or ext:
            events.tap(sent or ext,r["decided"],r["released"],"neuronal" if sent else "demo")
        prev,when = sent,r["captured"]
        require(r["net"]["local"]["coupled"] == (arm!="muted") and
                all(r["net"]["local"][key]==0 for key in ("up","down","formed","removed")),"plasticity")
        core,ever = route_audit.check_net(r,build.START+32*slot,core,ever,True,shape=SHAPE,relay=True)
    require(entry["pending"]==prev,"pending key")
    return proc["finished"],max(proc["peak"],peak),dict(core=core,ever=ever,last_action=prev)


def audit(root, setup, quick):
    folder = root/"tests"
    study,meta = build.verify(root),k.read(folder/"meta.json")
    iso,bands,_,camera_setup = cue_prepare.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H136","tests",iso)
            and meta["study"]==journal.fingerprint(root/"study.json") and sorted(meta["devices"])==k.DEVICES
            and meta["setup"]==journal.fingerprint(root/"setup/meta.json"), "provenance")
    require(meta["sources"]=={p:journal.fingerprint(Path(__file__).with_name("cue_study.py").parent/p)
                              for p in lab.SOURCES}
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                                 ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")}, "sources")
    rows = history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==540 and len(meta["runs"])==108, "trial count")
    events = k.Events(folder,meta["clock"])
    last,peak = meta["clock"],0
    known = seen(root)
    groups, expected, pairs = defaultdict(list),{},[]
    for entry,(arm,ep,trial,task,cue) in zip(meta["runs"],lab.schedule(),strict=True):
        require((entry["arm"],entry["part"]) == (arm,ep), "trial order")
        batch = rows[trial*5:trial*5+5]
        cue_replay.validate(study,entry,batch,trial)
        last,peak,end = verify_trial(folder,entry,batch,study,task,cue,events,last,peak)
        expected[entry["save"]] = end
        groups[arm].append(result(folder,batch,known))
        if trial>=27:
            first = rows[ep*5:ep*5+5]
            a,b = batch[:2]
            if arm!="quiet":
                require(first[0]["image"]==a["image"] and first[1]["image"]==b["image"], "unmatched stimulus")
            else:
                pairs.append(compare_prompt(folder,rows[(trial-27)*5:(trial-26)*5],batch))
    events.finish()
    require(set(expected)=={str(p.relative_to(root))for p in (folder/"states").iterdir()},"state files")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==540,"task visibility")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"]for r in rows))
    arms = {}
    for arm,group in groups.items():
        subset=[r for r in rows if r["arm"]==arm]
        arms[arm]=dict(trials=group,score=score(group),all_windows=stats(subset),
                       own=stats([r for r in subset if r["role"]=="own"]))
        print(arm,arms[arm]["score"]["letters"],flush=True)
    out = dict(protocol="H136",role="tests",manifest_sha256=journal.fingerprint(folder/"meta.json"),
               arms=arms,known=sorted(known),peak_acquisition=peak,camera=camera,setup_camera=camera_setup,
               screens=screens,windows=len(rows),trials=len(meta["runs"]),pairs=pairs,replayed=False)
    if not quick:
        require(out==k.read(folder/"audit-quick.json"),"quick audit changed")
        out["peak"] = cue_replay.receipts(setup/"receipts",meta["runs"],rows)
        sensors = cue_sensors.receipts(setup/"sensors",meta["runs"],rows)
        endpoints = {}
        for run in meta["runs"]:
            path=run["save"]
            end=local_audit.state(root,path,run["after"],"coupled",build.START+160,run["pending"])
            require(all(end[k]==v for k,v in expected[path].items()) and end["weights"]==study["parent"]["weights"],"core end")
            endpoints[path]=end
        out.update(replayed=True,endpoints=endpoints,suppressed=[r["blocked"]for r in sensors])
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)


def compare_prompt(folder, a, b):
    require(len(a)==len(b)==5 and a[0]["cue"]==b[0]["cue"],"pair")
    first = next((i for i in range(1,5) if a[i]["sent"]!=b[i]["sent"]),None)
    inside,outside=[],[]
    for x,y in zip(a,b,strict=True):
        require(x["executed"]==y["executed"], "unequal history")
        diff = (np.frombuffer(k.pixels(folder,x["sensor"]),np.uint8)!=
                np.frombuffer(k.pixels(folder,y["sensor"]),np.uint8)).reshape(800,1280,3).any(axis=2)
        n=int(np.count_nonzero(diff[80:135]))
        inside.append(n)
        outside.append(int(np.count_nonzero(diff))-n)
        if x["slot"]==first:
            break
    return dict(cue=a[0]["cue"],first=first,inside=inside,outside=outside)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("checks",type=Path)
    cli.add_argument("--quick",action="store_true")
    args=cli.parse_args()
    audit(args.archive.resolve(),args.checks.resolve(),args.quick)
