"""H166. Test six frozen histories on a factorial rearrangement of two clauses."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now
from .audit import require
from . import clause_desk as desk, duration_study as previous, order_study as lab, terminal_audit as k
from . import passive_network, passive_motor
from .duration_study import Case
from .hundred import budget, process, sizes

SOURCES = previous.SOURCES+("passive_motor.py","passive_network.py","clause_desk.py","clause_study.py","H166.md")
ARMS = tuple(f"{mode}-{group}" for mode in ("current","lag") for group in lab.ARMS)
TIMES = ((1,1),)
# Eight visually checked document rows. These identifying hashes stay outside the model.
BANDS = previous.BANDS[:4]+(
    "97ccf954de7f50df56adf508c6a6bf7b425a221d3c5b04dbb5299f036f0c4560",
    "beed66b8aa69350bf51c9310de5f73926a0f317bea0e6197edba6a7bfa56e7ac",
    "5d369b2db5fa8565e70123349a1f5bfaedda5436b6775a1233e1420bdbea4d76",
    "03282cc5fecef2575258fc843d0dcc6b22a96bbf4363362cf6f66e8339086d70",
)


def schedule():
    for a,arm in enumerate(ARMS):
        part = 0
        for i in desk.INDICES[::2]:
            for cue in "wx":
                reverse = (a+part//2)%2
                for offset in (reverse,1-reverse):
                    yield Case(arm,part,i+offset,cue,1,1)
                    part += 1


def setup(root):
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],sorted(meta["devices"]))==("H166","setup",k.DEVICES)
            and meta["completed"] and meta["source"]==journal.fingerprint(Path(desk.__file__))
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("actions.jsonl","clock.jsonl","guest.mp4")}, "task preparation")
    events = k.Events(folder,meta["clock"])
    bands = [None]*len(desk.TASKS)
    reference = k.read(root.parent/"H156/setup/meta.json")
    require(meta["iso"]==reference["iso"],"ISO")
    last,other = meta["clock"],None
    for j,(task,band,entry) in enumerate(zip(desk.INDICES,BANDS,meta["entries"],strict=True)):
        end = entry["end"]
        require((entry["index"],entry["task"])==(task,desk.TASKS[task]), "text setting")
        events.event("restore",[j,0,task],last,end)
        for keys,_ in desk.taps(task):
            events.tap(keys,last,end)
        raw = k.pixels(folder,entry["image"])
        outside = raw[:k.BAND.start]+raw[k.BAND.stop:]
        require((other is None or other==outside) and sha256(raw[k.BAND]).hexdigest()==band,
                "assignment display")
        if j<2:
            require(entry["image"]==reference["entries"][j]["image"],"H156 reference")
        require(entry["name"]==desk.name(task) and entry["stored"]>=end,"snapshot name")
        if j>=2:
            events.event("store",[entry["name"]],end,entry["stored"])
        last,other = entry["stored"],outside
        bands[task] = raw[k.BAND]
    events.finish()
    return meta,bands


def assets(root):
    # All six endpoints exist before the test. The changed training rule never runs here.
    src = root.parent/"H161"
    study = previous.verify(src)
    core = root.parent/"setup-H165/core"
    receipt = core/"summary.json"
    archived = core.parent/"summary.json"
    net,passive = k.read(receipt),k.read(archived)
    audit = k.read(src/"tests/audit.json")
    require(net["protocol"]==passive["protocol"]=="H165" and
            net["counts"]=={"H159":180,"H161":396} and
            net["source"]==journal.fingerprint(Path(passive_network.__file__)) and
            passive["source"]==journal.fingerprint(Path(passive_motor.__file__)) and
            net["reference"]==journal.fingerprint(archived) and
            net["training"]==passive["training"]==study["training"] and
            audit["replayed"] and audit["manifest_sha256"]==journal.fingerprint(src/"tests/meta.json")
            and net["held"]==study["artifacts"]["hold"],"unverified learning histories")
    files = {"hold":(src/"hold",net["held"])}
    for arm in ARMS:
        mode,group = arm.split("-")
        base = f"train/states/{group}-0.nvm"
        files[f"train/states/{arm}-0.nvm"] = ((src/base,study["artifacts"][base]) if mode=="current" else
            (core/(group+".nvm"),net["endpoints"][group]))
    require(all(journal.fingerprint(path)==digest for path,digest in files.values()),"changed origin")
    meta,_ = setup(root)
    require(meta["iso"]==study["iso"],"different guest")
    spec = dict(study="H166",parent=study["parent"],training=study["training"],dims=study["dims"],
                artifacts={p:v[1] for p,v in files.items()},source_study=journal.fingerprint(src/"study.json"),
                baseline=audit["manifest_sha256"],network=journal.fingerprint(receipt),passive=net["reference"],
                setup=journal.fingerprint(root/"setup/meta.json"),iso=meta["iso"],
                plan=journal.fingerprint(Path(__file__).with_name("H166.md")),builder=journal.fingerprint(Path(__file__)),
                cases=[asdict(c) for c in schedule()])
    return spec,files


def verify(root):
    study = k.read(root/"study.json")
    require(study==assets(root)[0] and all(journal.fingerprint(root/p)==h for p,h in study["artifacts"].items())
            and sizes(root/"hold")==study["dims"],"model, procedure or source changed")
    return study


def prepare(root):
    require(not any((root/k).exists() for k in ("study.json","hold","train","tests")),"new study directory")
    study,files = assets(root)
    (root/"train/states").mkdir(parents=True)
    for p,(source,_) in files.items():
        shutil.copy2(source,root/p)
    journal.store(root/"study.json",study)
    verify(root)


def origin(root,study,phase,arm):
    require(phase=="tests" and arm in ARMS,"frozen histories only")
    path = f"train/states/{arm}-0.nvm"
    return path,study["artifacts"][path],lab.AFTER,[],"hold"


def trial(streams,folder,study,c,index,first,peak,log):
    root = folder.parent
    device,_,take,tmp = streams
    old,before,tick,prev,binary = origin(root,study,"tests",c.arm)
    save = f"tests/states/{c.arm}-{c.part}.nvm"
    require(journal.fingerprint(root/old)==before and journal.fingerprint(root/binary)==study["artifacts"][binary],
            "origin changed")
    guard = budget(folder,k.N,sizes(root/binary),peak)
    entry = dict(arm=c.arm,part=c.part,first=first,previous=prev,tick=tick,binary=binary,
                 old=old,before=before,save=save,budget=guard)
    with process(root/binary,k.N,root/old,root/save,expected_tick=tick) as (info,query):
        sample = Resources(info["pid"])
        desk.arrange(device,c.task,index)
        device.log(dict(t=now(),origin="extern",type="handover",values=[index,0,"observe"]))
        for slot in range(c.count):
            obs = lab.turn(device,take,tmp,folder,query,prev,c.external(slot),slot>=c.gate,tick)
            r = dict(i=first+slot,arm=c.arm,trial=index,episode=c.part,task=c.task,slot=slot,
                     cue=[c.cue],preview=c.preview,visible=c.visible,**obs,system=sample.read())
            print(journal.compact(r),file=log,flush=True)
            prev = obs["sent"]
            tick += 32
    require(info["peak"]<guard["reserve"],"unexpected memory usage")
    entry.update(after=journal.fingerprint(root/save),info=info,count=c.count,pending=prev)
    return entry


def run(root,guest):
    study = verify(root)
    require((guest/"iso.sha256").read_text().split()[0]==study["iso"]
            and shutil.disk_usage(root).free>(16<<30),"guest or storage")
    folder = root/"tests"
    meta = dict(protocol="H166",role="tests",created=time.time(),runs=[],iso=study["iso"],
                setup=study["setup"],lessons=study["training"],study=journal.fingerprint(root/"study.json"),
                sources={p:journal.fingerprint(Path(__file__).parent/p) for p in SOURCES})
    peak = first = 0
    with bench.record(guest,folder,desk.BLANK) as streams,(folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        device,camera,_,_ = streams
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for i,c in enumerate(schedule()):
            entry = trial(streams,folder,study,c,i,first,peak,log)
            peak = max(peak,entry["info"]["peak"])
            first += entry["count"]
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
            print(c.arm,i,c.task,c.cue,c.preview,c.visible,first,flush=True)
    meta.update(completed=time.time(),hashes={p:journal.fingerprint(folder/p) for p in
                ("clock.jsonl","guest.mp4","actions.jsonl","journal.jsonl")})
    journal.store(folder/"meta.json",meta)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--guest",type=Path)
    args = cli.parse_args()
    if args.guest:
        run(args.archive.resolve(),args.guest.resolve())
    else:
        prepare(args.archive.resolve())
