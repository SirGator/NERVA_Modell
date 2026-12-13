"""H203. Verify the GUI timeline, persisted switches and common history with H199."""
import argparse
from hashlib import sha256
import struct
import numpy as np
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import live_provisional as build, feedback_audit as ref, feedback_study as lab
from . import feedback_prepare as prep, terminal_audit as k
from . import live_contacts as optical
from .sequence_origin import raster
from .long_audit import checked_lines


def state(root, path, digest, tick, pending):
    file = root/path
    with file.open("rb") as stream:
        magic, size = struct.unpack("<8sI", stream.read(12))
        require(magic.decode() == build.MAGIC and size <= 32*2**20 and
                file.stat().st_size == 20+size+44*k.N and journal.fingerprint(file) == digest, "state integrity")
        stream.seek(12+size)
        cells = np.frombuffer(stream.read(44*k.N), dtype="<u4").reshape(k.N, 11)
    core = [int(np.count_nonzero(c[:, 4] == tick)) for c in np.split(cells, 8)]
    return dict(sha256=digest, tick=tick, last_action=pending, core=core,
                ever=int(np.count_nonzero(cells[:, 5])), weights=sha256(cells[:, 6:10].tobytes()).hexdigest())


def check_field(root,run,batch,test):
    """Regenerate the changes from actual screen pixels and replay the H201 switches."""
    path = optical.LivePathway()
    path.model,path.last,path.spikes = optical.history(root/run["old"],run["tick"])
    folder = root/("tests" if test else "train")
    for r in batch:
        expected = path.sample(raster(folder,r),r["executed"],learn=not test)
        require(r["net"]["local"]==dict(expected,coupled=True),"local field at "+str(r["i"]))
    optical.check_state(root/run["save"],run["tick"]+32*len(batch),path)


def first_change(rows,control):
    """Only compare through the first different action at the same input."""
    first = {}
    for i,(r,c) in enumerate(zip(rows,control,strict=True)):
        require(all(r[f]==c[f] for f in ("image","sensor","executed","external","role","task")),"unmatched history")
        old,net = c["net"],r["net"]
        a,b = old["local"],net["local"]
        require(all(a[key]==b[key] for key in ("active","up","down","coupled")),"different input or learning")
        for key in ("contacts","drive","fired"):
            if a[key]!=b[key] and key not in first:
                first[key] = dict(index=i,base=a[key],live=b[key])
        if "fired" not in first:
            require(ref.exact(dict(net,local=a),old),"motor difference without local spike change")
        for key,prior,current in (("proposal",old["keys"],net["keys"]),("sent",c["sent"],r["sent"])):
            if prior!=current and key not in first:
                first[key] = dict(index=i,base=prior,live=current)
        if "sent" in first:
            break
    return first


def audit(root,phase,quick):
    folder,prior = root/phase,root.parent/"H199"
    test = phase=="tests"
    study = build.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,masks,setup = prep.setup(root.parent/"H197")
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H203",phase,iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==study["setup"]
            and meta["study"]==journal.fingerprint(root/"study.json") and meta["sources"]==study["sources"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==(408 if test else 272),"coverage")
    start = study["parent"]
    require(ref.local_audit.state(root,"start.nvm",start["sha256"],"poisson",prep.build.START,
                                  start["last_action"])==start,"start state")
    states = {"start.nvm":start}
    first = {}
    if test:
        source = k.read(root/"train/audit-quick.json")
        require(source["manifest_sha256"]==journal.fingerprint(root/"train/meta.json") and
                k.read(root/"train/meta.json")["completed"]<=meta["created"],"training chronology")
        states.update(source["endpoints"])
        refs = [set(line) for line in source["demo_line_hashes"]]
    else:
        ref.common_start(rows)
        orig = k.read(prior/"train/meta.json")
        sealed = k.read(prior/"train/audit.json")
        require(sealed["replayed"] and orig["study"]==study["reference"] and
                sealed["manifest_sha256"]==journal.fingerprint(prior/"train/meta.json"),"H199 rehearsal")
        control = checked_lines(prior/"train/journal.jsonl",orig["hashes"]["journal.jsonl"])
        for j,arm in enumerate(lab.TRAIN):
            first[arm] = first_change(rows[136*j:136*j+136],control[136*j:136*j+136])
        refs = k.demos(folder,[dict(r,task=r["demo_task"]) for r in rows if r["role"]=="observe"])
        require([sorted(line) for line in refs]==sealed["demo_line_hashes"],"different terminal reference")
    arms = lab.TEST if test else lab.TRAIN
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents = {},{}
    groups = list(lab.schedule(test))
    for run,(arm,part,episodes) in zip(meta["runs"],groups,strict=True):
        count = len(episodes)*17
        at = episodes[0][0]*17
        binary = "coupled/hold" if test else "coupled/balanced"
        old = f"train/states/{arm[:-1]}-{int(arm[-1])//4-1}.nvm" if test else (
              "start.nvm" if part==0 else f"train/states/{arm}-0.nvm")
        save = f"{phase}/states/{arm}-{part}.nvm"
        start = states[old]
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (at,arm,part,binary,count,old,start["sha256"],save,start["tick"],start["last_action"]),
                "checkpoint history")
        end = state(root,save,run["after"],run["tick"]+32*count,run["pending"])
        batch = rows[at:at+count]
        last,peak = ref.verify_run(folder,run,start,end,batch,events,last,peak)
        check_field(root,run,batch,test)
        currents[save] = ref.trace(root,run,start,end,batch,test)
        states[save] = endpoints[save] = end
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    ref.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+16]["captured"]) for g in rows[::17]])
    scores = {a:ref.report(folder,[r for r in rows if r["arm"]==a],refs,masks) for a in arms}
    out = dict(protocol="H203",currents=currents,role=phase,manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),optics=journal.fingerprint(Path(optical.__file__)),
               baseline=journal.fingerprint(Path(ref.__file__)),
               endpoints=endpoints,peak_acquisition=peak,camera=camera,first_change=first,
               historical_setup=setup,screens=screens,arms=scores,demo_line_hashes=[sorted(v) for v in refs],
               windows=len(rows),trials=len(rows)//17,primary=sum(v["primary"] for v in scores.values()),replayed=False)
    if not quick:
        out["peak"] = k.replay(root,phase,study,meta,rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)
    print("verified",phase,len(rows),out["primary"],"/",out["trials"],flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.phase,args.quick)
