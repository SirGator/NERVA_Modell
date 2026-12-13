"""H186. Cross presentation spacing with test spacing and reverse visible demonstrations."""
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
from . import spacing_prefix as prefix, spacing_desk as desk, order_audit, order_study as lab
from . import majority_study as prior, terminal_audit as k
from .duration_study import Case
from .hundred import budget, process, sizes


ARMS = TRAIN = ("NN", "WW", "RR")
BASES = (78, 82)
START = prefix.START
END = prior.END
PANELS = prior.PANELS
SOURCES = prior.SOURCES + ("H186.md", "spacing_prefix.py", "spacing_desk.py", "spacing_study.py")
TEXTS = (
    "6dc76c93d05e0ad5e1492fe445542ed0cb7faf96e4d85d0f021ee9d5dfb99548",
    "3f12cc04fcf3e6bfe0de08b48ba5ec3587a2563f38f1fa82372f70c456bdc8c9",
    "9b1b5cb74af3d41817b1a46d38aede33970364983010617842eb63c617979c00",
    "be55cfd744543e081236745fcc477d58c4c09bdd62d3820fefbc2edf15b4bff6",
    "79b51e7523be61ef762cb3f45b1dec10505691acfa5c77e7c90c7ad82255ac63",
    "442cce708200c5fac960a9972c5ccbd66c971057e8a563c2e2cc59dd9aa14ffc",
    "d64b20900eef1d1f311eb03a53ab497a2d6b84458c0a3a825bbea1d6f217f1df",
    "b10d223a73715b8b3cee383df2cd79cddd136df74a9cbb4339a2f85a02e0d835",
    "69fbe1f0374c9a011888d3f6c0ad09d2e57a10d03f539ee1f869e7ff42176322",
    "42c68d35a8513859ddfc062aecf1e9604d881a54f339e1eeaddfc98776bc66c8",
    "ece8fa218db704d7e71f63f17322dc8a3e4566d0c4e64b969bcb30c61b4a0b7d",
    "05978b7ecd8f3370051b62efc386ce12a13113f7eab59c455f4083f85f5d2843",
    "f9219056f78afa7e67f45fb296963a8acbbb5cc51e0287850d474b629c0af019",
    "4cabd9737643c8c3aeb9fb81fd2daa8fa6ebc5856edad52b79eba68b91d0a8e3",
    "4edd5319c6ddc2740a5fc2b93a12cf2055ff7d0a49d623ca9035a11d9cced444",
    "8d45ffa30acd5127caec87d77980eef468e8f4780aeff514f8bd9457fe6d6ecb",
)


def lessons(arm):
    require(arm in TRAIN, "lesson")
    base = 74 if arm == "WW" else 70
    for i,offset in enumerate((0,1,3,2,2,3,1,0)):
        yield base+offset, ["bn"[i//4]], (offset%2 == 0) != (arm == "RR")


def schedule():
    for a,arm in enumerate(ARMS):
        part = 0
        for base in BASES:
            for pair in (base,base+2):
                for cue in "pz":
                    first = (a+part//2+part//8) % 2
                    for offset in (first,1-first):
                        yield Case(arm,part,pair+offset,cue,1,1)
                        part += 1


def runs(phase):
    require(phase in ("train","tests"), "phase")
    if phase == "train":
        for arm in TRAIN:
            yield arm,0,list(lessons(arm))
    else:
        for c in schedule():
            yield c.arm,c.part,[(c.task,[c.cue],False)]


def new_scene(phase, trial):
    require(phase in ("train","tests") and 0 <= trial < (24 if phase == "train" else 48), "trial index")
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
    require((meta["protocol"],meta["role"],sorted(meta["devices"])) == ("H186","setup",k.DEVICES)
            and meta["completed"] and meta["source"] == journal.fingerprint(Path(desk.__file__))
            and meta["plan"] == journal.fingerprint(Path(__file__).with_name("H186.md"))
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
    meta,_ = setup(root)
    old = root.parent/"H183"
    original = k.read(old/"study.json")
    record = k.read(root/"prefix.json")
    artifacts = record["artifacts"]
    require(record["protocol"] == "H186" and record["observations"] == 240
            and record["source"] == journal.fingerprint(Path(prefix.__file__))
            and record["reference"] == journal.fingerprint(old/"study.json")
            and record["end"] == original["artifacts"]["MM.nvm"] == journal.fingerprint(old/"MM.nvm")
            and meta["iso"] == original["iso"] and record["tick"] == START and START+48*32 == END
            and all(artifacts[p] == original["artifacts"][p] and sizes(root/p) == original["dims"]
                    for p in ("majority","signed"))
            and all(journal.fingerprint(root/p) == v for p,v in artifacts.items()), "shared MM origin")
    parent = order_audit.endpoint(root,dict(save="start.nvm",after=artifacts["start.nvm"],
                                           tick=START,count=0,pending=[]))
    return dict(study="H186",iso=meta["iso"],training=journal.fingerprint(root/"prefix.json"),
                setup=journal.fingerprint(root/"setup/meta.json"),parent=parent,dims=original["dims"],
                sources={p:journal.fingerprint(Path(__file__).parent/p) for p in SOURCES},
                images={str(e["index"]):e["image"] for e in meta["entries"]},artifacts=artifacts,
                lessons={a:list(lessons(a)) for a in TRAIN},cases=[asdict(c) for c in schedule()])


def verify(root):
    study = k.read(root/"study.json")
    require(journal.compact(study) == journal.compact(assets(root)), "study identity")
    return study


def origin(root,study,phase,arm):
    require(phase in ("train","tests") and arm in ARMS, "condition")
    if phase == "train":
        return "start.nvm",study["parent"]["sha256"],START,"majority"
    meta = k.read(root/"train/meta.json")
    run = meta["runs"][TRAIN.index(arm)]
    require(meta["completed"] and meta["study"] == journal.fingerprint(root/"study.json")
            and run["arm"] == arm and run["count"] == 48 and not run["pending"]
            and run["save"] == f"train/states/{arm}-0.nvm" and run["tick"] == START
            and run["before"] == study["parent"]["sha256"], "lesson endpoint")
    return run["save"],run["after"],END,"signed"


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
    meta = dict(protocol="H186",role=phase,created=time.time(),runs=[],iso=study["iso"],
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
    root = args.archive.resolve()
    if args.phase == "prepare":
        require(not (root/"study.json").exists(), "preserve study")
        journal.store(root/"study.json",assets(root))
        verify(root)
        print(journal.fingerprint(root/"study.json"))
    else:
        run(root,args.guest.resolve(),args.phase)
