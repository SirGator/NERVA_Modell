"""H183. Test two frozen students on screen-only transfer to two new wordings."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import os
from pathlib import Path
import shutil
import time

import numpy as np
from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now
from .audit import require
from . import majority_course as course, majority_desk as desk, order_audit, order_study as lab
from . import order_replay, panel_study as prior, repeat_lesson, terminal_audit as k
from .duration_study import Case
from .hundred import budget, process, sizes
from .learning_lag import coefficient

ARMS = ("AA", "MM")
BASES = (62, 66)
PANELS = prior.PANELS
END = course.END
SOURCES = prior.SOURCES + ("H183.md", "majority_course.py", "majority_desk.py", "majority_study.py")
TEXTS = (
    "f8e6301b73c8b08d05403673ff42dab973d68127da9978578d35a3b7a11102de",
    "abd90b5a1e8a94ff33bc343dc3232e0105981f107c4da151bc5bd79340845af1",
    "796486e2b902c66a51ccaa1e09a691a091ce2a7f047786b0dc9128333e79428e",
    "d447ca7d3234214a6a31afdddaf05b668f947a2ea4d17c96bb7a61bff8374445",
    "5d2717907043c47563ce40079394afcd366a33b3fbefed1c0e1b30588bb41fd0",
    "15251e3717367e3f247fca9e93d18eedfa8d6c93105bf34a598250eacf9bedee",
    "d2a534ae9d07139718a4d39df78541bc71e46ace9533fe98d7a3e097acc65464",
    "9d2fc8e53486bc44b9bb22a632ca144352d2d88b31d71ef36612babcaa8cd8cc",
)


def schedule():
    for w, base in enumerate(BASES):
        for arm in (ARMS if w == 0 else ARMS[::-1]):
            part = 8*w
            for pair in (base, base+2):
                for cue in "pz":
                    first = (ARMS.index(arm)+w+part//2) % 2
                    for offset in (first, 1-first):
                        yield Case(arm, part, pair+offset, cue, 1, 1)
                        part += 1


def runs(phase):
    require(phase == "tests", "tests only")
    for c in schedule():
        yield c.arm, c.part, [(c.task, [c.cue], False)]


def new_scene(phase, trial):
    require(phase == "tests" and 0 <= trial < 32, "test index")
    return trial % 4 == 0


def actions(events, trial, task, fresh, start, end):
    events.event("restore", [trial,0,task], start, end)
    delay = 1_000_000 if fresh else 0
    for keys, pause in desk.plan(task, fresh):
        events.tap(keys, events.last+delay, end)
        delay = round(pause*1_000_000)
    require(events.last+delay <= end, "preparation delay")


def setup(root):
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],sorted(meta["devices"])) == ("H183","setup",k.DEVICES)
            and meta["completed"] and meta["source"] == journal.fingerprint(Path(desk.__file__))
            and meta["plan"] == journal.fingerprint(Path(__file__).with_name("H183.md"))
            and meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
                    ("actions.jsonl","clock.jsonl","guest.mp4")}, "task preparation")
    events = k.Events(folder,meta["clock"])
    bands = [None]*len(desk.TASKS)
    last = meta["clock"]
    for j,(task,entry) in enumerate(zip(desk.INDICES,meta["entries"],strict=True)):
        end = entry["end"]
        fresh = new_scene("tests",j)
        require((entry["index"],entry["task"],entry["scene"],entry["fresh"]) ==
                (task,desk.TASKS[task],"A",fresh), "text setting")
        actions(events,j,task,fresh,last,end)
        raw = k.pixels(folder,entry["image"])
        outside = raw[:k.BAND.start]+raw[k.BAND.stop:]
        require(sha256(outside).hexdigest() == "aebed661c5a025ff5ff3d7cdb3565acb9f47de686f4e6a42eadd53968f742136"
                and sha256(raw[k.BAND]).hexdigest() == TEXTS[j]
                and sha256(raw[:desk.TOP*1280*3]).hexdigest() == PANELS["A"], "display")
        last = end
        bands[task] = raw[k.BAND]
    events.finish()
    return meta,bands


def assets(root):
    base = root.parent/"H176"
    original = k.read(base/"study.json")
    training = k.read(root/"training.json")
    sources = {p:journal.fingerprint(Path(__file__).parent/p) for p in SOURCES}
    artifacts = dict(training["artifacts"])
    require(training["source"] == sources["majority_course.py"] and training["plan"] == sources["H183.md"]
            and training["protocol"] == "H183" and training["reference"] == journal.fingerprint(base/"study.json")
            and training["start"] == journal.fingerprint(root.parent/"H156/start.nvm")
            and training["end"] == END == prior.END and set(training["results"]) == set(ARMS)
            and artifacts["signed"] == original["artifacts"]["signed"]
            and artifacts["balanced"] == original["artifacts"]["balanced"]
            and all(sizes(root/b) == original["dims"] for b in artifacts), "training or test program")
    meta,_ = setup(root)
    require(meta["iso"] == original["iso"], "guest")
    images = {str(e["index"]):e["image"] for e in meta["entries"]}
    previews = {}
    for task, key in images.items():
        raw = k.pixels(root/"setup",key).translate(k.ATTENUATE)
        grid = np.frombuffer(raw,np.uint8).reshape(800,1280,3).sum(2,dtype=np.int16)
        previews[task] = repeat_lesson.image(grid)
    parents, predictions = {}, {}
    for arm in ARMS:
        record = training["results"][arm]
        old = arm+".nvm"
        require(journal.fingerprint(root/(arm+".json.gz")) == record["trace"]
                and (arm != "AA" or record["after"] == journal.fingerprint(base/"train/states/AA-0.nvm")),
                "course trace or original")
        n = 0
        for (name,branch,count), part in zip(course.LESSONS,record["parts"],strict=True):
            n += count
            require((part["archive"],part["arm"],part["n"]) == (name,branch,n) and
                    part["manifest"] == journal.fingerprint(root.parent/name/"train/meta.json"), "lesson source")
        artifacts[old] = record["after"]
        parents[old] = order_audit.endpoint(root,dict(save=old,after=record["after"],tick=END,count=0,pending=[]))
        d = order_replay.memory(root/old)
        require(d.n == n == 288, "history length")
        course.panel_memory.advance(d, previews["62"], np.zeros(29,dtype=np.int64), False)
        c = coefficient(d)
        predictions[arm] = {t:(c@np.sign(n*q-d.sx)).tolist() for t,q in previews.items()}
    require(all(journal.fingerprint(root/p) == v for p,v in artifacts.items()), "study artifacts")
    return dict(study="H183",iso=meta["iso"],dims=original["dims"],training=journal.fingerprint(root/"training.json"),
                setup=journal.fingerprint(root/"setup/meta.json"),parents=parents,artifacts=artifacts,
                sources=sources,images=images,predictions=predictions,cases=[asdict(c) for c in schedule()])


def verify(root):
    study = k.read(root/"study.json")
    require(journal.compact(study) == journal.compact(assets(root)), "study identity")
    return study


def origin(root,study,phase,arm):
    require(phase == "tests" and arm in ARMS, "frozen comparison")
    old = arm+".nvm"
    return old, study["parents"][old]["sha256"], END, "signed"


def ready(device,take,tmp,study,folder,task,trial):
    phase = folder.name
    # Check the blank display before the student sees anything. No proposed choice is inspected.
    desk.arrange(device,task,trial,new_scene(phase,trial))
    path = tmp/"ready.ppm"
    for _ in range(12):
        take(path)
        raw = path.read_bytes()
        if sha256(b"1280,800:"+raw.split(b"\n",3)[3]).hexdigest() == study["images"][str(task)]:
            return
        time.sleep(.2)
    shutil.copy2(path,folder/f"failed-{phase}-{trial}.ppm")
    raise ValueError(f"unmatched desktop before handover {trial}")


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
            ready(device,take,tmp,study,folder,task,trial)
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
    lessons_id = study["training"]
    meta = dict(protocol="H183",role=phase,created=time.time(),runs=[],iso=study["iso"],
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
    cli.add_argument("phase",choices=("prepare","tests"))
    args = cli.parse_args()
    root = args.archive.resolve()
    if args.phase == "prepare":
        require(not (root/"study.json").exists(), "preserve predictions")
        journal.store(root/"study.json",assets(root))
        verify(root)
        print(journal.fingerprint(root/"study.json"))
    else:
        run(root,args.guest.resolve(),args.phase)
