"""H161. Unchanged H159 model on new text and matched changes in presentation time."""
import argparse
from dataclasses import asdict, dataclass
from hashlib import sha256
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now
from .audit import require
from . import duration_desk as desk, lag_study, order_study as lab, terminal_audit as k
from .hundred import budget, process, sizes

SOURCES = lag_study.SOURCES+("duration_desk.py","duration_study.py","H161.md")
TIMES = ((1,1),(2,1),(1,2))
# Desktop inspection only. These six hashes are never sent to the model.
BANDS = (
    "eeb12f948f5d9d913e7c5339f7e951615026a246a1f7eb9e5ef1ae43d7267619",
    "73af2929739368dbece299245c065c9d1e87a995515c317edf335b4b5390c9ce",
    "4cdc07ae0414d0189d90cbe53b8665fce8b0f247e9c4f7ce957b0ab1267562f6",
    "46eec0972dd8b3c0c6ba13ff20c25fd9f18a2d4eabebb8039cf2c31de41c7c70",
    "62ded09daaad78122a858e14a729b4ab81f4d9e29861deb2d5138029c87addde",
    "c0d523886559246cdf8cf5e7c675eddf0151f9fd4f4e43cf13774d0b5d5d21d3",
)


@dataclass(frozen=True)
class Case:
    arm: str
    part: int
    task: int
    cue: str
    preview: int
    visible: int

    @property
    def gate(self):
        return self.preview+self.visible

    @property
    def count(self):
        return self.gate+4

    def external(self,slot):
        if slot==self.preview-1:
            return [self.cue]
        if slot==self.gate-1:
            return ["backspace"]
        return []


def schedule():
    for a,arm in enumerate(lab.ARMS):
        part = 0
        for i in desk.INDICES[::2]:
            for preview,visible in TIMES:
                for cue in "wx":
                    reverse = (a+part//2)%2
                    for offset in (reverse,1-reverse):
                        yield Case(arm,part,i+offset,cue,preview,visible)
                        part += 1


def setup(root):
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],sorted(meta["devices"]))==("H161","setup",k.DEVICES)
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
        last,other = end,outside
        bands[task] = raw[k.BAND]
    events.finish()
    return meta,bands


def spec(root):
    src = root.parent/"H159"
    base = lag_study.verify(src)
    record = k.read(src/"tests/audit.json")
    require(record["replayed"] and record["manifest_sha256"]==journal.fingerprint(src/"tests/meta.json"),
            "unverified baseline")
    meta,_ = setup(root)
    return dict(base,study="H161",source_study=journal.fingerprint(src/"study.json"),
                baseline=record["manifest_sha256"],setup=journal.fingerprint(root/"setup/meta.json"),
                iso=meta["iso"],plan=journal.fingerprint(Path(__file__).with_name("H161.md")),
                builder=journal.fingerprint(Path(__file__)),cases=[asdict(c) for c in schedule()])


def verify(root):
    study = k.read(root/"study.json")
    require(study==spec(root) and all(journal.fingerprint(root/p)==h for p,h in study["artifacts"].items())
            and sizes(root/"hold")==study["dims"],"model, procedure or source changed")
    origin = k.read(root.parent/"H159/train/meta.json")
    require(k.read(root/"train/meta.json")==dict(origin,study=journal.fingerprint(root/"study.json")),
            "training reference")
    return study


def prepare(root):
    src = root.parent/"H159"
    require(not any((root/k).exists() for k in ("study.json","hold","train","tests")),"new study directory")
    study = spec(root)
    (root/"train/states").mkdir(parents=True)
    for p in study["artifacts"]:
        shutil.copy2(src/p,root/p)
    journal.store(root/"study.json",study)
    origin = k.read(src/"train/meta.json")
    journal.store(root/"train/meta.json",dict(origin,study=journal.fingerprint(root/"study.json")))
    verify(root)


def trial(streams,folder,study,c,index,first,peak,log):
    root = folder.parent
    device,_,take,tmp = streams
    old,before,tick,prev,binary = lab.origin(root,study,"tests",c.arm)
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
    meta = dict(protocol="H161",role="tests",created=time.time(),runs=[],iso=study["iso"],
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
