"""H197. Keep the final sensory consequence of an action across a lesson boundary."""
import argparse
import os
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now,snapshot
from .audit import require
from .feedback_desk import name,BLANK
from .feedback_prepare import verify
from .hundred import budget,process,sizes
from .local_study import BLOCK,capture_turn
from .terminal_audit import N,read


TRAIN = ("view","reset")
TEST = tuple(a+str(n) for a in TRAIN for n in (4,8))
TASKS = (8,9,12,13,14,15)
WINDOWS = 17


def schedule(test):
    for j,arm in enumerate(TEST if test else TRAIN):
        if test:
            for part,task in enumerate(TASKS):
                yield arm,part,[(len(TASKS)*j+part,part,task)]
        else:
            for part in range(2):
                yield arm,part,[(8*j+ep,ep,BLOCK[ep]) for ep in range(4*part,4*part+4)]


def phase_at(test,arm,slot):
    """Lab actions do not depend on observed decisions or the contents of the line."""
    require(0<=slot<WINDOWS and arm in (TEST if test else TRAIN),"unknown arm or slot")
    if test:
        return ("preview",True) if slot==0 else ("own",False)
    if slot<6:
        return "observe",slot==0
    if slot<16:
        return "own",slot==6
    return "feedback",arm=="reset"


def origin(root,arm,part,test,study,meta):
    if test:
        source = read(root/"train/meta.json")
        audit = read(root/"train/audit-quick.json")
        require(source["completed"] and source["study"]==meta["study"] and
                audit["manifest_sha256"]==journal.fingerprint(root/"train/meta.json"),"training")
        profile,old_part,binary = arm[:-1],int(arm[-1])//4-1,"coupled/hold"
    else:
        binary = "coupled/balanced"
        if part==0:
            s = study["parent"]
            return binary,"start.nvm",s["sha256"],s["last_action"],s["tick"]
        source,profile,old_part = meta,arm,0
    run, = (r for r in source["runs"] if (r["arm"],r["part"])==(profile,old_part))
    require(run["count"]==4*WINDOWS and run["pending"]==[],"incomplete training block")
    return binary,run["save"],run["after"],[],run["tick"]+32*run["count"]


def run(guest,root,phase):
    test = phase=="tests"
    study = verify(root)
    folder = root/phase
    iso = (guest/"iso.sha256").read_text().split()[0]
    require(study["iso"]==iso and not folder.exists(),"guest or output")
    meta = dict(protocol="H197",role=phase,created=time.time(),runs=[],iso=iso,
                study=journal.fingerprint(root/"study.json"),setup=study["setup"],sources=study["sources"])
    peak = i = 0
    with bench.record(guest,folder,BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,group in schedule(test):
            binary,old,before,previous,tick = origin(root,arm,part,test,study,meta)
            save = f"{phase}/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/old)==before,"invalid origin")
            guard = budget(folder,N,sizes(root/binary),peak)
            entry = dict(arm=arm,part=part,first=i,previous=previous,tick=tick,old=old,
                         save=save,before=before,binary=binary,budget=guard)
            with process(root/binary,N,root/old,root/save,expected_tick=tick) as (info,query):
                sample = Resources(info["pid"])
                for trial,episode,task in group:
                    for slot in range(WINDOWS):
                        role,restore = phase_at(test,arm,slot)
                        if restore:
                            device.log(dict(t=now(),origin="extern",type="restore",values=[trial,slot,task]))
                            snapshot(device.stream,name=name(task))
                            time.sleep(.55)
                        if restore or role=="feedback":
                            device.log(dict(t=now(),origin="extern",type="handover",values=[trial,slot,role]))
                        demo = task%2 if role=="observe" else -1
                        obs = capture_turn(device,take,tmp,folder,query,previous,role,demo,slot,tick)
                        row = dict(i=i,arm=arm,trial=trial,episode=episode,task=task,demo_task=demo,
                                   slot=slot,**obs,system=sample.read())
                        print(journal.compact(row),file=log,flush=True)
                        tick += 32
                        previous = row["sent"]
                        i += 1
                    require(test or not previous,"last own action still pending")
                    print(arm,episode,task,tick,i,flush=True)
            require(info["peak"]<guard["reserve"],"unexpected memory usage")
            peak = max(peak,info["peak"])
            entry.update(after=journal.fingerprint(root/save),info=info,count=i-entry["first"],pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
    meta.update(completed=time.time(),hashes={f:journal.fingerprint(folder/f)
                for f in ("actions.jsonl","journal.jsonl","clock.jsonl","guest.mp4")})
    journal.store(folder/"meta.json",meta)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    args = cli.parse_args()
    run(args.guest.resolve(),args.archive.resolve(),args.phase)
