"""H192. Ask two terminal questions and test individual and paired keystrokes in Debian."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now
from .audit import require
from . import sequence_course as course, sequence_desk as desk, order_audit, order_study as lab
from . import spacing_study as prior, terminal_audit as k
from .hundred import budget, process, sizes


ARMS = ("C","M")
CUES = ("l","s","p","z","ls","sl","ll","ss","pz","zp")
END = course.END
SLOTS = 10
PANELS = prior.PANELS
SOURCES = prior.SOURCES + ("H192.md","sequence_course.py","sequence_desk.py","sequence_study.py")
TEXTS = ("4edbca4e1345a0c470c623c74f0553265dac5200cd2364d0f434e7fa0fd2a399",
         "3637de38daad10c67b16846d22fefa8c8c31295aeeedb451d474a79d45e3f13d",
         prior.TEXTS[8],prior.TEXTS[9])


def schedule():
    # Unassisted requests precede all demonstrations. Reverse pair order across histories.
    for arm in ARMS:
        for i in range(2):
            yield dict(arm=arm,part=i,task=86+i,cue=[],gate=0)
    for i,cue in enumerate(CUES):
        for j,arm in enumerate(ARMS):
            for h in range(2):
                yield dict(arm=arm,part=2+2*i+h,task=78+(i+j+h)%2,cue=list(cue),gate=2*len(cue))


def demonstration(cue,slot):
    if slot < len(cue):
        return [cue[slot]]
    return ["backspace"] if slot < 2*len(cue) else []


def new_scene(trial):
    return trial < 4 or trial%4 == 0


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
    require((meta["protocol"],meta["role"],sorted(meta["devices"])) == ("H192","setup",k.DEVICES)
            and meta["completed"] and meta["source"] == journal.fingerprint(Path(desk.__file__))
            and meta["plan"] == journal.fingerprint(Path(__file__).with_name("H192.md"))
            and meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
                    ("actions.jsonl","clock.jsonl","guest.mp4")}, "task preparation")
    events = k.Events(folder,meta["clock"])
    bands = [None]*len(desk.TASKS)
    last = meta["clock"]
    for j,(task,entry) in enumerate(zip(desk.INDICES,meta["entries"],strict=True)):
        end = entry["end"]
        fresh = j == 0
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
    meta,_ = setup(root)
    old = root.parent/"H186"
    original = k.read(old/"study.json")
    audit = k.read(old/"train/audit.json")
    training = k.read(root/"training.json")
    artifacts = training["artifacts"]
    require(training["protocol"] == "H192" and training["end"] == END and
            training["source"] == journal.fingerprint(Path(course.__file__)) and
            training["plan"] == meta["plan"] and training["reference"] == journal.fingerprint(old/"study.json")
            and meta["iso"] == original["iso"] and audit["replayed"]
            and audit["manifest_sha256"] == journal.fingerprint(old/"train/meta.json")
            and artifacts["C.nvm"] == audit["endpoints"][course.ORIGINAL]["sha256"]
            and artifacts["M.nvm"] == training["results"]["parts"][-1]["after"]
            and artifacts["signed"] == original["artifacts"]["signed"]
            and training["results"]["origin"] == course.start(root.parent)
            and all(sizes(root/f) == original["dims"] for f in ("majority","signed"))
            and all(journal.fingerprint(root/f) == digest for f,digest in artifacts.items()), "origins")
    parents = {f:order_audit.endpoint(root,dict(save=f,after=artifacts[f],tick=END,count=0,pending=[]))
               for f in ("C.nvm","M.nvm")}
    require(parents["C.nvm"] == audit["endpoints"][course.ORIGINAL],"control endpoint")
    return dict(study="H192",iso=meta["iso"],training=journal.fingerprint(root/"training.json"),
                setup=journal.fingerprint(root/"setup/meta.json"),parents=parents,dims=original["dims"],
                sources={p:journal.fingerprint(Path(__file__).parent/p) for p in SOURCES},
                images={str(e["index"]):e["image"] for e in meta["entries"]},artifacts=artifacts,
                cases=list(schedule()))


def verify(root):
    study = k.read(root/"study.json")
    require(study == assets(root), "study identity")
    return study


def origin(study,arm):
    require(arm in ARMS, "condition")
    old = arm+".nvm"
    return old,study["artifacts"][old],END,"signed"


def ready(device,take,tmp,study,folder,task,trial):
    phase = folder.name
    # Check the blank display before the student sees anything. No proposed choice is inspected.
    desk.arrange(device,task,trial,new_scene(trial))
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
    arm,part = condition["arm"],condition["part"]
    old,before,tick,binary = origin(study,arm)
    save = f"{phase}/states/{arm}-{part}.nvm"
    require(journal.fingerprint(root/old) == before and
            journal.fingerprint(root/binary) == study["artifacts"][binary], "changed origin")
    guard = budget(folder,k.N,sizes(root/binary),peak)
    entry = dict(arm=arm,part=part,first=first,previous=[],tick=tick,binary=binary,
                 old=old,before=before,save=save,budget=guard)
    prev = []
    with process(root/binary,k.N,root/old,root/save,expected_tick=tick) as (info,query):
        sample = Resources(info["pid"])
        task,cue,gate = condition["task"],condition["cue"],condition["gate"]
        trial = first//SLOTS
        ready(device,take,tmp,study,folder,task,trial)
        device.log(dict(t=now(),origin="extern",type="handover",values=[trial,0,"observe" if gate else "own"]))
        for slot in range(SLOTS):
            own = slot >= gate
            obs = lab.turn(device,take,tmp,folder,query,prev,demonstration(cue,slot),own,tick)
            row = dict(i=first+slot,arm=arm,trial=trial,episode=part,task=task,slot=slot,
                       cue=cue,gate=gate,**obs,system=sample.read())
            print(journal.compact(row),file=log,flush=True)
            prev = obs["sent"]
            tick += 32
        print(phase,arm,trial,task,cue,tick,flush=True)
    require(info["peak"] < guard["reserve"], "unexpected memory usage")
    entry.update(after=journal.fingerprint(root/save),info=info,count=SLOTS,pending=prev)
    return entry


def run(root,guest,phase):
    study = verify(root)
    require((guest/"iso.sha256").read_text().split()[0] == study["iso"]
            and shutil.disk_usage(root).free > (16<<30), "guest or storage")
    folder = root/phase
    require(phase == "tests","test role")
    meta = dict(protocol="H192",role=phase,created=time.time(),runs=[],iso=study["iso"],
                setup=study["setup"],lessons=study["training"],study=journal.fingerprint(root/"study.json"),
                sources=study["sources"])
    peak = first = 0
    with bench.record(guest,folder,desk.BLANK) as streams, (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        device,camera,_,_ = streams
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for condition in schedule():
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
        require(not (root/"study.json").exists(), "preserve study")
        journal.store(root/"study.json",assets(root))
        verify(root)
        print(journal.fingerprint(root/"study.json"))
    else:
        run(root,args.guest.resolve(),args.phase)
