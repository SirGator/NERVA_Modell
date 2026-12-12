"""H170. Follow the H169 prefix predictions through all four free turns in Debian."""
import argparse
from dataclasses import asdict
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now
from .audit import require
from . import clause_study as prior, clause_desk as desk, order_study as lab, terminal_audit as k
from . import repeat_probe as probe, repeat_lesson as course
from .duration_study import Case
from .hundred import budget, process, sizes

ARMS = course.MODES
TICK = probe.TICK
SOURCES = prior.SOURCES+("repeat_lesson.py","repeat_probe.py","repeat_guest.py","H170.md")


def schedule():
    for a,arm in enumerate(ARMS):
        for j,cue in enumerate("wxwx"):
            r = (a+j)%2
            for index,offset in enumerate((r,1-r)):
                yield Case(arm,2*j+index,34+2*(j//2)+offset,cue,1,1)


def assets(root):
    src = root.parent/"H166"
    series = root.parent/"setup-H169"
    record = k.read(src/"tests/audit.json")
    forecast = k.read(series/"probe/summary.json")
    receipt = k.read(series/"course.json")
    ref = prior.verify(src)
    require(forecast["protocol"]==receipt["protocol"]=="H169" and record["replayed"]
            and forecast["recording"]==record["manifest_sha256"]==journal.fingerprint(src/"tests/meta.json")
            and forecast["source"]==journal.fingerprint(Path(probe.__file__))
            and forecast["course"]==journal.fingerprint(series/"course.json")
            and receipt["training"]==ref["training"] and receipt["starts"]["lag-matched"]==
            ref["artifacts"]["train/states/lag-matched-0.nvm"] and
            receipt["source"]==journal.fingerprint(Path(course.__file__)) and
            receipt["programs"]["lag"]["frozen"]==ref["artifacts"]["hold"],"H169 identity")
    files = {"hold":(src/"hold",ref["artifacts"]["hold"])}
    for arm in ARMS:
        path = series/f"lag-matched-{arm}.nvm"
        files[f"train/states/{arm}-0.nvm"] = path,receipt["results"]["lag-matched"][arm]["endpoint"]
    require(all(journal.fingerprint(f)==d for f,d in files.values()),"changed origin")
    return dict(study="H170",setup=ref["setup"],training=ref["training"],dims=ref["dims"],iso=ref["iso"],
                reference=forecast["recording"],course=forecast["course"],
                forecast=journal.fingerprint(series/"probe/summary.json"),
                artifacts={p:v[1] for p,v in files.items()},cases=[asdict(c) for c in schedule()],
                plan=journal.fingerprint(Path(__file__).with_name("H170.md")),
                builder=journal.fingerprint(Path(__file__))),files


def prepare(root):
    study,files = assets(root)
    root.mkdir()
    (root/"train/states").mkdir(parents=True)
    for p,(src,digest) in files.items():
        shutil.copy2(src,root/p)
        require(journal.fingerprint(root/p)==digest,"copy")
    journal.store(root/"study.json",study)
    return study


def verify(root):
    study = k.read(root/"study.json")
    require(study==assets(root)[0] and all(journal.fingerprint(root/p)==v for p,v in study["artifacts"].items())
            and sizes(root/"hold")==study["dims"],"study identity")
    return study


def origin(root,study,phase,arm):
    require(phase=="tests" and arm in ARMS,"test only")
    path = f"train/states/{arm}-0.nvm"
    return path,study["artifacts"][path],TICK,[],"hold"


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
    study = prepare(root)
    require((guest/"iso.sha256").read_text().split()[0]==study["iso"]
            and shutil.disk_usage(root).free>(16<<30),"guest or storage")
    folder = root/"tests"
    meta = dict(protocol="H170",role="tests",created=time.time(),runs=[],iso=study["iso"],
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
    cli.add_argument("guest",type=Path)
    args = cli.parse_args()
    run(args.archive.resolve(),args.guest.resolve())
