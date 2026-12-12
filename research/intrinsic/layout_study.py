"""H152. Change only the displayed task layout with physical Mousepad keystrokes."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import context_study as old
from .context_desk import name, BLANK
from .hundred import budget, process, sizes
from .terminal_audit import N, read

LAYOUTS = {"base": (0,0), "right": (0,9), "small": (6,0), "both": (6,11)}
SOURCE = "train/states/matched-ABBA-0.nvm"
SOURCES = old.SOURCES + ("layout_study.py", "H152.md")


def schedule():
    for index,arm in enumerate(LAYOUTS):
        for part,(task,cue,_) in enumerate(t for t in old.tests() if t[1] in (["w"],["x"])):
            yield arm, part, 12*index+part, task, cue


def controls(arm):
    zoom,spaces = LAYOUTS[arm]
    yield ["alt","tab"], .6
    for _ in range(zoom):
        yield ["ctrl","minus"], .12
    yield ["ctrl","home"], .05
    for _ in range(spaces):
        yield ["spc"], .01
    yield ["ctrl","s"], .7
    yield ["alt","tab"], .7


def reference(root):
    src = root.parent/"H149"
    study = old.build.verify(src)
    lesson,tests = [read(src/p/"audit.json") for p in ("train","tests")]
    require(all(a["replayed"] and a["manifest_sha256"]==journal.fingerprint(src/a["role"]/"meta.json")
                for a in (lesson,tests)), "unsealed H149")
    state = lesson["endpoints"][SOURCE]
    require(state["tick"]==old.AFTER and state["last_action"]==[] and
            state["sha256"]==journal.fingerprint(src/SOURCE), "parent")
    return dict(study="H152",parent=state,reference=tests["manifest_sha256"],dims=study["dims"],
                training=lesson["manifest_sha256"],sources=study["sources"],
                artifacts={"start.nvm":state["sha256"],"hold":study["artifacts"]["hold"]},
                plan=journal.fingerprint(Path(__file__).with_name("H152.md")))


def verify(root):
    study = read(root/"study.json")
    require(study==reference(root) and all(journal.fingerprint(root/k)==v
            for k,v in study["artifacts"].items()), "changed experiment")
    return study


def prepare(root):
    require(not (root/"study.json").exists(), "preserve setup")
    study = reference(root)
    for old_path,new_path in ((SOURCE,"start.nvm"),("hold","hold")):
        require(not (root/new_path).exists(), "preserve model")
        shutil.copy2(root.parent/"H149"/old_path,root/new_path)
    journal.store(root/"study.json",study)
    return verify(root)


def present(streams,arm,trial,task):
    device,_,_,_ = streams
    device.log(dict(t=now(),origin="extern",type="restore",values=[trial,0,task]))
    snapshot(device.stream,name=name(task))
    time.sleep(.55)
    for keys,wait in controls(arm):
        device.tap(keys)
        time.sleep(wait)
    device.log(dict(t=now(),origin="extern",type="handover",values=[trial,0,"observe"]))


def case(streams,root,study,condition,peak,log):
    arm,part,trial,task,cue = condition
    device,_,take,tmp = streams
    folder = root/"tests"
    previous = []
    before = study["parent"]["sha256"]
    save = f"tests/states/{arm}-{part}.nvm"
    require(journal.fingerprint(root/"start.nvm")==before and
            journal.fingerprint(root/"hold")==study["artifacts"]["hold"], "model or parent")
    guard = budget(root,N,sizes(root/"hold"),peak)
    entry = dict(arm=arm,part=part,first=6*trial,previous=previous,tick=old.AFTER,binary="hold",
                 old="start.nvm",before=before,save=save,budget=guard)
    with process(root/"hold",N,root/"start.nvm",root/save,expected_tick=old.AFTER) as (info,query):
        sample = Resources(info["pid"])
        present(streams,arm,trial,task)
        for slot in range(6):
            obs = old.turn(device,take,tmp,folder,query,previous,old.teacher(cue,False,slot),
                           slot>=2,old.AFTER+slot*32)
            row = dict(i=trial*6+slot,arm=arm,trial=trial,episode=part,task=task,slot=slot,cue=cue,
                       **obs,system=sample.read())
            print(journal.compact(row),file=log,flush=True)
            previous = obs["sent"]
    require(info["peak"] < guard["reserve"], "unexpected memory usage")
    entry.update(after=journal.fingerprint(root/save),info=info,count=6,pending=previous)
    return entry


def run(guest,root):
    study = prepare(root)
    folder = root/"tests"
    iso = (guest/"iso.sha256").read_text().split()[0]
    setup = root.parent/"H149/setup/meta.json"
    initial = read(setup)
    require(initial["iso"]==iso and initial["completed"] and initial["protocol"]=="H149","guest")
    require(shutil.disk_usage(root).free > (12 << 30), "checkpoint and video storage")
    here = Path(__file__).parent
    meta = dict(protocol="H152",role="tests",created=time.time(),runs=[],iso=iso,
                study=journal.fingerprint(root/"study.json"),setup=journal.fingerprint(setup),
                sources={p:journal.fingerprint(here/p) for p in SOURCES})
    peak = 0
    with bench.record(guest,folder,BLANK) as streams,(folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        device,camera,_,_ = streams
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for condition in schedule():
            result = case(streams,root,study,condition,peak,log)
            peak = max(peak,result["info"]["peak"])
            meta["runs"].append(result)
            journal.store(folder/"meta.json",meta)
            print(*condition,flush=True)
    meta.update(completed=time.time(),hashes={f:journal.fingerprint(folder/f)
                for f in ("actions.jsonl","journal.jsonl","clock.jsonl","guest.mp4")})
    journal.store(folder/"meta.json",meta)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("archive",type=Path)
    args = cli.parse_args()
    run(args.guest.resolve(),args.archive.resolve())
