"""H149. Check screen continuity, teaching conditions, provenance, motions and neural receipts."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import struct

import numpy as np
from observatory import journal
from .audit import require
from .hundred import GIB
from .trace_audit import compare_prompt, score_trial
from . import context_study as lab, context_replay as replay, drive_audit
from . import long_audit as history, route_audit, terminal_audit as k


def endpoint(root,run):
    path = root/run["save"]
    with path.open("rb") as stream:
        magic,length = struct.unpack("<8sI",stream.read(12))
        require(magic.decode() == lab.build.MAGIC and length <= 32*2**20
                and path.stat().st_size == 20+length+44*k.N and journal.fingerprint(path) == run["after"],
                "state integrity")
        stream.seek(12+length)
        cells = np.frombuffer(stream.read(44*k.N),dtype="<u4").reshape(k.N,11)
    tick = run["tick"]+32*run["count"]
    core = [int(np.count_nonzero(c[:,4] == tick)) for c in np.split(cells,8)]
    return dict(sha256=run["after"],tick=tick,last_action=run["pending"],core=core,
                ever=int(np.count_nonzero(cells[:,5])),weights=sha256(cells[:,6:10].tobytes()).hexdigest())


def pictures(batch,train,again):
    drive_audit.continuity(batch)
    blank,shown,cleared = batch[:3]
    require(blank["image"] == shown["after"] == cleared["image"]
            and blank["sensor"] == cleared["sensor"] and not cleared["executed"]
            and (blank["image"] != shown["image"]) == bool(shown["cue"]), "failed removal")
    if train:
        require(batch[3]["image"] == (shown if again else blank)["image"]
                and all(r["after"] == blank["image"] for r in batch[3:]), "wrong lesson")


def verify_run(folder,run,rows,condition,study,parent,events,last,peak):
    phase,root = folder.name,folder.parent
    train = phase == "train"
    arm,part,seq = condition
    old,before,tick,prev,program = lab.origin(root,study,phase,arm)
    require((run["old"],run["before"],run["tick"],run["previous"],run["binary"]) ==
            (old,before,tick,prev,program) and (parent["sha256"],parent["tick"],parent["last_action"]) ==
            (before,tick,prev) and (run["arm"],run["part"],run["save"],run["count"]) ==
            (arm,part,f"{phase}/states/{arm}-{part}.nvm",lab.SLOTS*len(seq)), "branch history")
    guard,proc = run["budget"],run["info"]
    require(guard["previous_peak"] == peak and guard["raw_bytes"] == 46*k.N and
            guard["reserve"] == max(46*k.N+GIB,peak+256*2**20) and guard["disk"] >= 88*k.N+4*GIB and
            guard["available"] >= guard["reserve"]+6*GIB and 0 < proc["peak"] < guard["reserve"] and
            proc["bytes"] == (root/run["save"]).stat().st_size, "memory guard")
    require(proc["header"] == dict(n=k.N,tick=tick,seed=71) and last <= proc["start"] <= proc["ready"]
            and rows[-1]["captured"] <= proc["saving"] <= proc["finished"], "execution clock")
    core,ever,when = parent["core"],parent["ever"],proc["ready"]
    for j,(task,cue,again) in enumerate(seq):
        batch = rows[j*6:j*6+6]
        pictures(batch,train,again)
        trial = run["first"]//6+j
        events.event("restore",[trial,0,task],when,batch[0]["t"])
        events.event("handover",[trial,0,"observe"],events.last+550000,batch[0]["t"])
        for slot,r in enumerate(batch):
            own = not train and slot >= 2
            sent = r["net"]["keys"] if own else []
            demo = cue if slot == 0 or again and slot == 2 else (
                ["backspace"] if cue and (slot == 1 or again and slot == 3) else [])
            require((r["i"],r["arm"],r["trial"],r["episode"],r["task"],r["slot"],r["cue"],
                     r["role"],r["external"],r["sent"],r["executed"]) ==
                    (trial*6+slot,arm,trial,part+j,task,slot,cue,"own" if own else "observe",
                     demo,sent,prev), "lesson, timing, gate or feedback")
            require(when <= r["t"] <= r["decided"] <= r["released"] <=
                    r["captured"]-(480000 if sent == ["ret"] else 200000), "window clock")
            if sent or demo:
                events.tap(sent or demo,r["decided"],r["released"],"neuronal" if sent else "demo")
            prev,when = sent,r["captured"]
            net = r["net"]
            require(net["local"]["coupled"] and
                    all(net["local"][key] == 0 for key in ("up","down","formed","removed"))
                    and net["dendritic"]["n"] == (6*j+slot if train else 96), "plasticity")
            core,ever = route_audit.check_net(r,tick,core,ever,True,shape=lab.build.SHAPE,relay=True)
            tick += 32
    end = endpoint(root,run)
    require(run["pending"] == prev and end["weights"] == study["parent"]["weights"]
            and (end["core"],end["ever"]) == (core,ever), "checkpoint state")
    return proc["finished"],max(peak,proc["peak"]),end


def scores(folder,rows):
    pairs = []
    for i in range(0,len(rows),12):
        left,right = rows[i:i+6],rows[i+6:i+12]
        a,b = score_trial(left),score_trial(right)
        require(a["task"]+1 == b["task"] and a["task"] in (14,16,18) and a["arm"] == b["arm"], "pair")
        pixels = compare_prompt(folder,left,right)
        require(all(pixels["inside"]) and not any(pixels["outside"]), "changes outside instruction")
        pairs.append(dict(arm=a["arm"],cue=a["cue"],first=a["task"],a=a,b=b,pixels=pixels,
                          joint=a["once"] and b["silent"],reverse=b["once"] and a["silent"]))
    return pairs


def audit(root,setup,phase,quick):
    from . import context_prepare
    folder = root/phase
    study,meta = lab.build.verify(root),k.read(folder/"meta.json")
    iso,bands,_,_ = context_prepare.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"]) == ("H149",phase,iso)
            and meta["study"] == journal.fingerprint(root/"study.json") and sorted(meta["devices"]) == k.DEVICES
            and meta["setup"] == journal.fingerprint(root/"setup/meta.json"), "provenance")
    require(meta["sources"] == {p:journal.fingerprint(Path(__file__).parent/p) for p in lab.SOURCES}
            and meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
                                 ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")}, "sources")
    rows = history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    train = phase == "train"
    if not train:
        prior = k.read(root/"train/audit-quick.json")
        require(meta["lessons"] == prior["manifest_sha256"] == journal.fingerprint(root/"train/meta.json"),
                "lesson source")
    events = k.Events(folder,meta["clock"])
    last,peak,first = meta["clock"],0,0
    endpoints = {}
    for run,condition in zip(meta["runs"],lab.schedule(phase),strict=True):
        batch = rows[first:first+run["count"]]
        parent = study["parent"] if train else prior["endpoints"][run["old"]]
        require(run["first"] == first, "range")
        last,peak,end = verify_run(folder,run,batch,condition,study,parent,events,last,peak)
        first += len(batch)
        endpoints[run["save"]] = end
    events.finish()
    require(first == len(rows) == (576 if train else 720) and len(endpoints) == (6 if train else 120)
            and set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "extent")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"] == len(rows), "task visibility")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    pairs = [] if train else scores(folder,rows)
    arms = {a:k.totals([r for r in rows if r["arm"]==a]) for a in lab.ARMS}
    out = dict(protocol="H149",role=phase,manifest_sha256=journal.fingerprint(folder/"meta.json"),
               arms=arms,peak_acquisition=peak,camera=camera,screens=screens,windows=len(rows),
               endpoints=endpoints,trials=len(rows)//6,pairs=pairs,replayed=False)
    if not quick:
        require(out == k.read(folder/"audit-quick.json"), "quick audit changed")
        checks = {m:replay.receipts(setup/phase/m,meta["runs"],rows,m) for m in ("replay","independent")}
        out.update(replayed=True,independent=checks["independent"],peak=max(r["peak"] for r in checks["replay"]))
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)
    print(phase,first,len(endpoints),camera,peak)
    for a in lab.ARMS:
        print(a,arms[a]["taps"],[(p["first"],p["cue"],p["a"]["slots"],p["b"]["slots"])
                                for p in pairs if p["arm"] == a])
    print("passed",flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("receipts",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.receipts.resolve(),args.phase,args.quick)
