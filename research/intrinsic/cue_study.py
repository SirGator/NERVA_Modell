"""H136. Live cue presentation. Only sensor pixels and prior own taps reach the network."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from .cue_desk import name, BLANK
from .cue_build import START, ARMS, program, verify
from .exposure import filter_frame
from .hundred import budget, process, sizes
from .local_build import SHAPE
from .terminal_audit import N, PORTS, read

CUES = tuple([k] for k in PORTS[:26]) + ([],)
SOURCES = ("cue_study.py", "cue_build.py", "cue_desk.py", "cue_prepare.py", "H136.md",
           "exposure.py", "hundred.py", "local_build.py", "../examples/hundred/reentry.rs")


def schedule():
    for index,arm in enumerate(ARMS):
        for ep,cue in enumerate(CUES):
            yield arm, ep, index*len(CUES)+ep, 14+int(arm=="quiet"), cue


def turn(device, take, tmp, folder, model, previous, cue, slot, tick):
    raw, filtered = tmp/"screen.ppm", tmp/"sensor.ppm"
    start = take(raw)
    filter_frame(raw,filtered)
    net = model(filtered, previous)
    decided = now()
    keys = net["keys"]
    require(len(keys) <= 1 and set(keys) <= set(PORTS) and (net["neurons"],net["synapses"]) == SHAPE
            and len(net["bins"]) == len(net["visual_trace"]) == 32 and
            net["start"]==tick*10000+1 and net["end"]==(tick+32)*10000, "invalid response")
    sent, external = (keys,[]) if slot else ([],cue)
    if sent:
        device.tap(sent,"neuronal",.045)
    if external:
        device.tap(external,"demo",.055)
    released = now()
    image = journal.save_frame(folder,raw)
    sensor = journal.save_frame(folder,filtered)
    time.sleep(.48 if "ret" in sent else .20)
    captured = take(raw)
    return dict(role="own" if slot else "observe",t=start,decided=decided,released=released,
                executed=previous,sent=sent,external=external,net=net,image=image,sensor=sensor,
                after=journal.save_frame(folder,raw),captured=captured)


def run(guest,root):
    study = verify(root)
    folder = root/"tests"
    iso = (guest/"iso.sha256").read_text().split()[0]
    setup = read(root/"setup/meta.json")
    require(setup["iso"]==iso and setup["completed"] and setup["protocol"]=="H136", "guest")
    require(shutil.disk_usage(root).free > (16 << 30), "checkpoint and video storage")
    here = Path(__file__).parent
    meta = dict(protocol="H136",role="tests",created=time.time(),runs=[],iso=iso,
                study=journal.fingerprint(root/"study.json"),setup=journal.fingerprint(root/"setup/meta.json"),
                sources={p:journal.fingerprint(here/p)for p in SOURCES})
    peak = i = 0
    with bench.record(guest,folder,BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,ep,trial,task,cue in schedule():
            binary,old = program(arm),"start.nvm"
            previous = study["parent"]["last_action"]
            tick = START
            save = f"tests/states/{arm}-{ep}.nvm"
            before = journal.fingerprint(root/old)
            require(before==study["parent"]["sha256"] and journal.fingerprint(root/binary)==study["artifacts"][binary],
                    "changed origin")
            guard = budget(folder,N,sizes(root/binary),peak)
            entry = dict(arm=arm,part=ep,first=i,previous=previous,tick=tick,binary=binary,old=old,before=before,
                         save=save,budget=guard)
            with process(root/binary,N,root/old,root/save,expected_tick=START) as (info,query):
                sample = Resources(info["pid"])
                device.log(dict(t=now(),origin="extern",type="restore",values=[trial,0,task]))
                snapshot(device.stream,name=name(task))
                time.sleep(.55)
                device.log(dict(t=now(),origin="extern",type="handover",values=[trial,0,"observe"]))
                for slot in range(5):
                    obs = turn(device,take,tmp,folder,query,previous,cue,slot,tick)
                    row = dict(i=i,arm=arm,trial=trial,episode=ep,task=task,slot=slot,cue=cue,**obs,system=sample.read())
                    print(journal.compact(row),file=log,flush=True)
                    tick += 32
                    previous = row["sent"]
                    i += 1
            require(info["peak"] < guard["reserve"], "unexpected memory usage")
            peak = max(peak,info["peak"])
            entry.update(after=journal.fingerprint(root/save),info=info,count=5,pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
            print(arm,ep,task,tick,i,flush=True)
    meta.update(completed=time.time(),hashes={f:journal.fingerprint(folder/f)
                for f in ("actions.jsonl","journal.jsonl","clock.jsonl","guest.mp4")})
    journal.store(folder/"meta.json",meta)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("archive",type=Path)
    args=cli.parse_args()
    run(args.guest.resolve(),args.archive.resolve())
