"""H176. Cross the menu layouts in two consecutive courses at fixed total exposure."""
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
from . import panel_desk as desk, panel_build as build, correction_study as prior
from . import order_study as lab, terminal_audit as k
from .duration_study import Case
from .hundred import budget, process, sizes

ARMS = ("AA","AB","BB","BA")
TRAIN = ("A","B",*ARMS)
START = prior.START
BLOCK = 48*32
END = START+2*BLOCK
BASES = (50,54,58)
SOURCES = prior.SOURCES+("panel_study.py","panel_build.py","panel_desk.py","H176.md")
# Visual calibration receipts. The student never receives these or a condition label.
PANELS = {
    "A":"1ec9db18f3d7c8670c35b533218ae7db99af5ba3d0c3da0f4406462870d41b48",
    "B":"86823f66f088152ec87a35b1ababbfe239886548250595f4eb3005dcdfd9a7a1",
    "C":"1abce11e6da3756ee5e293cb5fabd2236502b54617a5d82716a74d678a84ae5c",
}
TEXTS = (
    "f2b7e748f7a467331f43d3b9a281a6eff1c8c7d984611afe805846187a489eb2",
    "04d3a37c0cb553e9004001e831e35742fa910a2b959cfed07b6f94832690ccde",
    "ae7ed52de93c720ebdbfa3deaba1f991010423dbd923718c80cd26d93ef56311",
    "21ca27971f653ea62d30994b261b7700cc7e67b23356581652b1c9053aa1a1f6",
    "c7466c3b7b38ccc5f23159a3fa521b531f9001d03eb5c02d2d2bb1c704d1641e",
    "a8cf1cad7bee823d4f5c246ae8e807718f9dac3b4b246ea54984ca9389852849",
    "ed04a172ecebcb8ba2eab5b9217a9d8761fe16a394e01292a52c66d5c31acd01",
    "77a397495d59a68b50ccaa49570c406cd842db174b655302dd3676f410b66997",
)


def lessons(arm):
    require(arm in TRAIN,"course")
    for task,cue,again in prior.lessons("correct"):
        yield task+(8 if arm[-1]=="B" else 0),cue,again


def schedule():
    for a,arm in enumerate(ARMS):
        part = 0
        for base in range(50,62,2):
            for cue in "pz":
                first = (a+part//2)%2
                for off in (first,1-first):
                    yield Case(arm,part,base+off,cue,1,1)
                    part += 1


def runs(phase):
    require(phase in ("train","tests"),"phase")
    if phase == "train":
        for arm in TRAIN:
            yield arm,0,list(lessons(arm))
    else:
        for c in schedule():
            yield c.arm,c.part,[(c.task,[c.cue],False)]


def new_scene(phase,trial):
    assignments = [t for _,_,seq in runs(phase) for t,_,_ in seq]
    require(0 <= trial < len(assignments),"sequence bound")
    # The panel shadow can disappear after prolonged use. Match the four-trial
    # calibration intervals and refresh only the external desktop, never the network.
    return trial%4 == 0 or desk.layout(assignments[trial]) != desk.layout(assignments[trial-1])


def actions(events,trial,task,fresh,start,end):
    events.event("restore",[trial,0,task],start,end)
    delay = 1_000_000 if fresh else 0
    for kind,values,pause in desk.plan(task,fresh):
        earliest = events.last+delay
        if kind=="keys":
            events.tap(values,earliest,end)
        elif kind=="click":
            events.event("button",[values[0],True],earliest,end)
            events.event("button",[values[0],False],events.last,end)
        else:
            require(kind=="abs","unexpected device")
            events.event(kind,values,earliest,end)
        delay = round(pause*1_000_000)
    require(events.last+delay<=end,"preparation delay")


def setup(root):
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],sorted(meta["devices"])) == ("H176","setup",k.DEVICES)
            and meta["completed"] and meta["source"] == journal.fingerprint(Path(desk.__file__))
            and meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
                    ("actions.jsonl","clock.jsonl","guest.mp4")}, "task preparation")
    events = k.Events(folder,meta["clock"])
    bands = [None]*len(desk.TASKS)
    last,other,scene = meta["clock"],None,None
    for j,(task,entry) in enumerate(zip(desk.INDICES,meta["entries"],strict=True)):
        end = entry["end"]
        fresh = scene != desk.layout(task)
        scene = desk.layout(task)
        require((entry["index"],entry["task"],entry["scene"],entry["fresh"]) ==
                (task,desk.TASKS[task],scene,fresh), "text setting")
        actions(events,j,task,fresh,last,end)
        raw = k.pixels(folder,entry["image"])
        outside = raw[desk.TOP*1280*3:k.BAND.start]+raw[k.BAND.stop:]
        require((other is None or other == outside) and
                sha256(raw[k.BAND]).hexdigest() == TEXTS[(0 if task<50 else 4)+(task-38)%4]
                and sha256(raw[:desk.TOP*1280*3]).hexdigest() == PANELS[scene],"display")
        last,other = end,outside
        bands[task] = raw[k.BAND]
    events.finish()
    return meta,bands


def assets(root):
    previous = root.parent/"H174"
    base = prior.verify(previous)
    meta,_ = setup(root)
    receipt = k.read(root/"build.json")
    results = receipt["replays"]
    require(receipt == dict(build.spec(root),replays=results) and set(results)==set(build.NAMES)
            and meta["iso"] == base["iso"],"equipment or reader")
    for name,r in results.items():
        require(r["save"].split("/")[0] in ("train","tests") and
                journal.fingerprint(previous/r["save"]) == r["after"], "old assay")
    start = previous/"start.nvm"
    parent = base["parent"]
    require(parent["tick"] == START and not parent["last_action"]
            and parent["sha256"] == journal.fingerprint(start),"continuation")
    return dict(study="H176",iso=base["iso"],training=base["training"],dims=base["dims"],
                setup=journal.fingerprint(root/"setup/meta.json"),parent=parent,history=base["history"],
                build=journal.fingerprint(root/"build.json"),reference=journal.fingerprint(previous/"study.json"),
                artifacts={"start.nvm":parent["sha256"],**{p:receipt[p] for p in build.NAMES}},
                images={str(e["index"]):e["image"] for e in meta["entries"]},
                lessons={a:list(lessons(a)) for a in TRAIN},cases=[asdict(c) for c in schedule()],
                sources={p:journal.fingerprint(Path(__file__).parent/p) for p in SOURCES}),start


def prepare(root):
    study,start = assets(root)
    require(not (root/"study.json").exists() and not (root/"start.nvm").exists(),"preserve study")
    shutil.copy2(start,root/"start.nvm")
    journal.store(root/"study.json",study)


def verify(root):
    study = k.read(root/"study.json")
    spec,_ = assets(root)
    require(journal.compact(study) == journal.compact(spec)
            and all(journal.fingerprint(root/p) == v for p,v in study["artifacts"].items())
            and all(sizes(root/p) == study["dims"] for p in build.NAMES),"study identity")
    return study


def origin(root,study,phase,arm):
    train = phase=="train"
    require(phase in ("train","tests") and arm in (TRAIN if train else ARMS),"condition")
    if train and len(arm)==1:
        return "start.nvm",study["artifacts"]["start.nvm"],START,"balanced"
    prefix = arm[:1] if train else arm
    course = k.read(root/"train/meta.json")
    run = course["runs"][TRAIN.index(prefix)]
    require((train or course.get("completed")) and course["study"] == journal.fingerprint(root/"study.json")
            and run["arm"] == prefix and run["count"] == 48 and not run["pending"]
            and run["save"] == f"train/states/{prefix}-0.nvm" and
            run["tick"] == START+(len(prefix)-1)*BLOCK,"course origin")
    return run["save"],run["after"],run["tick"]+BLOCK,"balanced" if train else "signed"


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
    lessons_id = study["training"] if phase == "train" else journal.fingerprint(root/"train/meta.json")
    meta = dict(protocol="H176",role=phase,created=time.time(),runs=[],iso=study["iso"],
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
