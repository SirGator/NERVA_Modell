"""H174. Present corrective demonstrations on the same Debian desktop, then test transfer."""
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
from . import correction_desk as desk, variety_study as prior, order_study as lab
from . import correction_build as build, terminal_audit as k
from .duration_study import Case
from .hundred import budget, process, sizes

ARMS = ("frozen", "correct", "reverse", "linear")
TRAIN = ARMS[:3]
SOURCES = prior.SOURCES + ("correction_desk.py","correction_build.py","correction_study.py","H174.md")
START = prior.END
END = START + 48*32
BANDS = prior.BANDS[2:] + (
    "df16936c38665636650358036a86f3048a1056b0eea6d1e2aaa6d5aefd87392a",
    "57280d0d643f90069e51c799ea9fca34631dd04a5ed68df43502a5f67ae3bf60",
    "bab401ebbbf5f7ac1af6e60eeee8fba13e493d1cf9b4f1fcc2e7ef592ba70d6f",
    "50d30b7535f2e18d440110dd16001ecc8d8ba4f2f385e8a850577fea453e9ec9",
)


def lessons(arm):
    require(arm in TRAIN, "unknown history")
    for task,cue,again in list(prior.lessons("varied"))[:8]:
        yield (task+4) ^ int(arm == "reverse"), cue, again


def schedule():
    for a, arm in enumerate(ARMS):
        part = 0
        for base in range(34,46,2):
            for cue in "pz":
                first = (a+part//2)%2
                for off in (first,1-first):
                    yield Case(arm,part,base+off,cue,1,1)
                    part += 1


def runs(phase):
    require(phase in ("train","tests"), "phase")
    if phase == "train":
        for arm in TRAIN:
            yield arm, 0, list(lessons(arm))
    else:
        for c in schedule():
            yield c.arm, c.part, [(c.task,[c.cue],False)]


def setup(root):
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],sorted(meta["devices"])) == ("H174","setup",k.DEVICES)
            and meta["completed"] and meta["source"] == journal.fingerprint(Path(desk.__file__))
            and meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
                    ("actions.jsonl","clock.jsonl","guest.mp4")}, "task preparation")
    events = k.Events(folder,meta["clock"])
    bands = [None]*len(desk.TASKS)
    last, other = meta["clock"], None
    for j,(task,band,entry) in enumerate(zip(desk.INDICES,BANDS,meta["entries"],strict=True)):
        end = entry["end"]
        require((entry["index"],entry["task"]) == (task,desk.TASKS[task]), "text setting")
        events.event("restore",[j,0,task],last,end)
        for keys,_ in desk.taps(task):
            events.tap(keys,last,end)
        raw = k.pixels(folder,entry["image"])
        outside = raw[:k.BAND.start]+raw[k.BAND.stop:]
        require((other is None or other == outside) and sha256(raw[k.BAND]).hexdigest() == band,
                "assignment display")
        last,other = end,outside
        bands[task] = raw[k.BAND]
    events.finish()
    return meta,bands


def assets(root):
    source = root.parent/"H171"
    original = prior.verify(source)
    meta,_ = setup(root)
    train = k.read(source/"train/audit.json")
    record = k.read(source/"tests/audit.json")
    require(meta["iso"] == original["iso"] and train["replayed"] and record["replayed"]
            and train["manifest_sha256"] == journal.fingerprint(source/"train/meta.json")
            and record["manifest_sha256"] == journal.fingerprint(source/"tests/meta.json"), "H171 receipts")
    start = "train/states/varied-0.nvm"
    parent = train["endpoints"][start]
    require(parent["tick"] == START and not parent["last_action"]
            and parent["sha256"] == journal.fingerprint(source/start), "continuation")
    reader = journal.fingerprint(root/"signed")
    require(k.read(root/"build.json") == dict(source=journal.fingerprint(Path(build.__file__)),
            files=build.long_build.hashes(build.generate(root.parent)),signed=reader)
            and sizes(root/"signed") == original["dims"], "changed signed reader")
    files = {"start.nvm":source/start,"balanced":source/"balanced","hold":source/"hold"}
    spec = dict(study="H174",iso=meta["iso"],training=train["manifest_sha256"],dims=original["dims"],
                setup=journal.fingerprint(root/"setup/meta.json"),parent=parent,
                history=journal.fingerprint(source/"train/audit.json"),
                build=journal.fingerprint(root/"build.json"),reference=record["manifest_sha256"],
                artifacts=dict({p:journal.fingerprint(f) for p,f in files.items()},signed=reader),
                lessons={a:list(lessons(a)) for a in TRAIN},cases=[asdict(c) for c in schedule()],
                sources={p:journal.fingerprint(Path(__file__).parent/p) for p in SOURCES})
    return spec,files


def prepare(root):
    study,files = assets(root)
    require(not (root/"study.json").exists(), "study already sealed")
    for p,src in files.items():
        shutil.copy2(src,root/p)
    journal.store(root/"study.json",study)


def verify(root):
    study = k.read(root/"study.json")
    spec,_ = assets(root)
    require(journal.compact(study) == journal.compact(spec)
            and all(journal.fingerprint(root/p) == v for p,v in study["artifacts"].items())
            and sizes(root/"hold") == sizes(root/"balanced") == study["dims"], "study identity")
    return study


def origin(root,study,phase,arm):
    require(arm in ARMS and phase in ("train","tests"), "branch")
    if phase == "train":
        require(arm in TRAIN, "no separate linear course")
        binary = "hold" if arm == "frozen" else "balanced"
        return "start.nvm", study["artifacts"]["start.nvm"], START, binary
    prior_run = k.read(root/"train/meta.json")
    binary = "hold" if arm == "linear" else "signed"
    arm = "correct" if arm == "linear" else arm
    saved = prior_run["runs"][TRAIN.index(arm)]
    require(prior_run["completed"] and prior_run["study"] == journal.fingerprint(root/"study.json")
            and saved["arm"] == arm and saved["count"] == 48 and not saved["pending"]
            and saved["save"] == f"train/states/{arm}-0.nvm", "wrong lesson")
    return saved["save"], saved["after"], END, binary


def case(streams,folder,study,condition,first,peak,log):
    device,_,take,tmp = streams
    root,phase = folder.parent,folder.name
    arm,part,sequence = condition
    old,before,tick,binary = origin(root,study,phase,arm)
    save = f"{phase}/states/{arm}-{part}.nvm"
    require(journal.fingerprint(root/old) == before and
            journal.fingerprint(root/binary) == study["artifacts"][binary], "changed origin")
    guard = budget(folder,k.N,sizes(root/binary),peak)
    entry = dict(arm=arm,part=part,first=first,previous=[],tick=tick,binary=binary,
                 old=old,before=before,save=save,budget=guard)
    prev = []
    with process(root/binary,k.N,root/old,root/save,expected_tick=tick) as (info,query):
        sample = Resources(info["pid"])
        for j,(task,cue,again) in enumerate(sequence):
            trial = first//6+j
            desk.arrange(device,task,trial)
            device.log(dict(t=now(),origin="extern",type="handover",values=[trial,0,"observe"]))
            for slot in range(6):
                demo = lab.teacher(cue,again,slot)
                own = phase == "tests" and slot >= 2
                obs = lab.turn(device,take,tmp,folder,query,prev,demo,own,tick)
                row = dict(i=trial*6+slot,arm=arm,trial=trial,episode=part+j,task=task,slot=slot,
                           cue=cue,preview=1,visible=1,**obs,system=sample.read())
                print(journal.compact(row),file=log,flush=True)
                prev = obs["sent"]
                tick += 32
            print(phase,arm,trial,task,cue,tick,flush=True)
    require(info["peak"] < guard["reserve"], "unexpected memory usage")
    entry.update(after=journal.fingerprint(root/save),info=info,count=6*len(sequence),pending=prev)
    return entry


def run(root,guest,phase):
    study = verify(root)
    require((guest/"iso.sha256").read_text().split()[0] == study["iso"]
            and shutil.disk_usage(root).free > (16<<30), "guest or storage")
    folder = root/phase
    lessons_id = study["training"] if phase == "train" else journal.fingerprint(root/"train/meta.json")
    meta = dict(protocol="H174",role=phase,created=time.time(),runs=[],iso=study["iso"],
                setup=study["setup"],lessons=lessons_id,study=journal.fingerprint(root/"study.json"),
                sources=study["sources"])
    peak = first = 0
    with bench.record(guest,folder,desk.BLANK) as streams, (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        device,camera,_,_ = streams
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for condition in runs(phase):
            entry = case(streams,folder,study,condition,first,peak,log)
            peak = max(peak,entry["info"]["peak"])
            first += entry["count"]
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
    meta.update(completed=time.time(),hashes={p:journal.fingerprint(folder/p) for p in
                ("clock.jsonl","guest.mp4","actions.jsonl","journal.jsonl")})
    journal.store(folder/"meta.json",meta)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("guest",type=Path)
    cli.add_argument("phase",choices=("prepare","train","tests"))
    args = cli.parse_args()
    if args.phase == "prepare":
        prepare(args.archive.resolve())
        verify(args.archive.resolve())
    else:
        run(args.archive.resolve(),args.guest.resolve(),args.phase)
