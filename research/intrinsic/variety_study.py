"""H171. Resume one H165 network in four equal-duration live Debian lessons."""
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
from . import variety_desk as desk, clause_study as prior, order_study as lab
from . import repeat_lesson as course, terminal_audit as k
from .duration_study import Case
from .hundred import budget, process, sizes

ARMS = ("repeat", "varied", "crossed", "frozen")
SOURCES = prior.SOURCES + ("repeat_lesson.py","variety_desk.py","variety_study.py","H171.md")
START = course.AFTER
END = START + 96*32
BANDS = prior.BANDS[:2] + prior.BANDS[4:] + (
    "f2b7e748f7a467331f43d3b9a281a6eff1c8c7d984611afe805846187a489eb2",
    "04d3a37c0cb553e9004001e831e35742fa910a2b959cfed07b6f94832690ccde",
    "ae7ed52de93c720ebdbfa3deaba1f991010423dbd923718c80cd26d93ef56311",
    "21ca27971f653ea62d30994b261b7700cc7e67b23356581652b1c9053aa1a1f6",
)


def lessons(arm):
    require(arm in ARMS, "unknown history")
    if arm == "repeat":
        yield from lab.lessons("matched")
        return
    for i, cue in enumerate("bnkq"):
        tasks = (36,37,35,34) if i%2 else (34,35,37,36)
        for j, task in enumerate(tasks):
            yield task ^ int(arm == "crossed"), [cue], j in (0,3)


def schedule():
    for a, arm in enumerate(ARMS):
        part = 0
        for base in range(34,42,2):
            for cue in "wx":
                first = (a+part//2)%2
                for off in (first,1-first):
                    yield Case(arm,part,base+off,cue,1,1)
                    part += 1


def runs(phase):
    require(phase in ("train","tests"), "phase")
    if phase == "train":
        for arm in ARMS:
            yield arm, 0, list(lessons(arm))
    else:
        for c in schedule():
            yield c.arm, c.part, [(c.task,[c.cue],False)]


def setup(root):
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],sorted(meta["devices"])) == ("H171","setup",k.DEVICES)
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
    starts, programs, receipt = course.sources(root.parent)
    meta,_ = setup(root)
    original = k.read(root.parent/"H156/study.json")
    require(meta["iso"] == k.read(root.parent/"H156/setup/meta.json")["iso"], "ISO identity")
    files = {"start.nvm":starts["lag-matched"], "balanced":programs["lag"]["learn"],
             "hold":programs["lag"]["frozen"]}
    spec = dict(study="H171", iso=meta["iso"], training=receipt["training"], dims=original["dims"],
                setup=journal.fingerprint(root/"setup/meta.json"),
                history=journal.fingerprint(root.parent/"setup-H165/core/summary.json"),
                artifacts={p:journal.fingerprint(f) for p,f in files.items()},
                lessons={a:list(lessons(a)) for a in ARMS}, cases=[asdict(c) for c in schedule()],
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
        binary = "hold" if arm == "frozen" else "balanced"
        return "start.nvm", study["artifacts"]["start.nvm"], START, binary
    prior_run = k.read(root/"train/meta.json")
    saved = prior_run["runs"][ARMS.index(arm)]
    require(prior_run["completed"] and prior_run["study"] == journal.fingerprint(root/"study.json")
            and saved["arm"] == arm and saved["count"] == 96 and not saved["pending"]
            and saved["save"] == f"train/states/{arm}-0.nvm", "wrong lesson")
    return saved["save"], saved["after"], END, "hold"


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
    meta = dict(protocol="H171",role=phase,created=time.time(),runs=[],iso=study["iso"],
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
