"""H220. Measure learned inhibitory input to the unmodified H217 motor decoder."""
import argparse
from collections import Counter
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import anticipation_study as old, quiet_build as build, terminal_audit as k
from .hundred import budget, process
from .hundred_audit import exact
from .local_study import capture_turn
from .local_pattern import patterns
from .provisional_audit import state

TEST = ("open","shifted","local")
START, END, TASKS = old.START,old.END,old.TASKS
FILES = ("H220.md","quiet_build.py","quiet_study.py","sensory_quiet.py",*old.FILES)


def sources():
    return {f:journal.fingerprint(Path(__file__).with_name(f)) for f in FILES}


def schedule():
    for j,arm in enumerate(TEST):
        for part,task in enumerate(TASKS):
            yield arm, part, 8*j+part, task


def respond(familiar,excite,arm,changes):
    require(arm in (*TEST,"teach") and len(excite)==2 and
            all(0<=v<=familiar for v in excite),"quiet inputs")
    fired = [v>0 and v==familiar for v in excite]
    connected = (arm=="local" and fired[0]) or (arm=="shifted" and fired[1])
    return dict(excite=excite,fired=fired,changes=changes,connected=connected)


def check_quiet(root,records):
    """Count all qualifying pairs independently. No feedback from test episodes."""
    _,_,batch = old.frozen_course(root)
    counts = [Counter(),Counter()]
    for j,(g,r) in enumerate(zip(batch,records,strict=True)):
        codes = g["pooled"]
        excite = [sum(c[x]>=2 for x in codes) for c in counts]
        changes = [0]*4
        if j and not patterns(batch[j-1]["gray"],g["gray"]):
            for lag,c in enumerate(counts,1):
                if j>=lag:
                    for x in batch[j-lag]["pooled"]:
                        if c[x]<2:
                            c[x]+=1
                            changes[2*(lag-1)]+=1
                            changes[2*(lag-1)+1]+=int(c[x]==2)
        require(r["quiet"]==respond(r["prediction"]["familiar"],excite,"teach",changes),
                f"teaching event {j}")
    head = old.header(root/"course.nvm")["prediction"]
    for field,c in zip(("quiet","shifted"),counts,strict=True):
        require(head[field]=={str(x):n for (_,x),n in c.items()},"stored counters")
    for field,index in (("prior",-1),("older",-2)):
        require(head[field]==[x for _,x in batch[index]["pooled"]],"stored visual trace")
    return counts


def verify_against_original(root,records):
    """Replay with inhibition off during teaching and compare every older field."""
    previous = root.parent/"H217"
    reference = old.course(previous)
    require(reference["start"]["sha256"]==journal.fingerprint(root/"start.nvm"),"changed origin")
    baseline = k.h.lines(previous/"course.jsonl")
    for r,b in zip(records,baseline,strict=True):
        legacy = {key:v for key,v in r.items() if key!="quiet"}
        legacy["bins"] = [{key:v for key,v in other.items() if key!="inhibition"} for other in r["bins"]]
        require(all(other["inhibition"]==0 for other in r["bins"]) and
                exact(legacy,b["net"]),"H217 dynamics changed")
    h = old.header(root/"course.nvm")
    for field in ("older","quiet","shifted"):
        h["prediction"].pop(field)
    require(h==old.header(previous/"course.nvm"),"changed preexisting state")
    with (root/"course.nvm").open("rb") as a,(previous/"course.nvm").open("rb") as b:
        for stream in (a,b):
            stream.seek(8)
            stream.seek(12+int.from_bytes(stream.read(4),"little"))
        require(a.read(44*k.N)==b.read(44*k.N),"different core bytes")
    return reference


def train(root):
    study = build.verify(root)
    origin,rows = old.teaching(root)
    dest = root/"course.nvm"
    require(not any((root/name).exists() for name in ("course.nvm","course.json","course.jsonl")),
            "preserve course")
    peak = 0
    with TemporaryDirectory(dir=root) as work:
        frame = Path(work)/"input.ppm"
        def execute(binary,old,new,start,end):
            nonlocal peak
            guard = budget(root,k.N,study["dims"],peak)
            trace = []
            with process(binary,k.N,old,new,expected_tick=START+32*start) as (info,query):
                for r in rows[start:end]:
                    journal.restore_frame(origin,r["sensor"],frame)
                    trace.append(query(frame,[]))
            require(info["peak"]<guard["reserve"],"unexpected course memory")
            peak=max(peak,info["peak"])
            return trace
        parent = root/"start.nvm"
        direct = execute(root/"teach",parent,dest,0,48)
        layer = old.validate_course(root,direct)
        counts = check_quiet(root,direct)
        mid,restored = Path(work)/"half",Path(work)/"joined"
        repeated = execute(root/"teach",parent,mid,0,24)+execute(root/"teach",mid,restored,24,48)
        require(all(exact(a,b) for a,b in zip(repeated,direct,strict=True)) and
                journal.fingerprint(dest)==journal.fingerprint(restored),"restart")
        ref = verify_against_original(root,direct)
        checkpoint = state(root,"course.nvm",journal.fingerprint(dest),END,[])
        before = state(root,"start.nvm",journal.fingerprint(parent),START,[])
        require(before==ref["start"] and
                all(checkpoint[f]==ref["endpoint"][f] for f in ("core","ever","weights")),"core activity")
        with (root/"course.jsonl").open("x") as f:
            for r,net in zip(rows,direct,strict=True):
                print(journal.compact(dict(i=r["i"],sensor=r["sensor"],net=net)),file=f)
        record=dict(protocol="H220",study=journal.fingerprint(root/"study.json"),sources=sources(),
                    start=before,endpoint=checkpoint,peak=peak,trace=journal.fingerprint(root/"course.jsonl"),
                    afferents=len(layer.seen),contacts=sum(len(v) for v in layer.coactive),
                    confirmed=sum(sum(n==2 for n in v.values()) for v in layer.coactive),
                    reference=ref["endpoint"]["sha256"],completed=time.time(),
                    quiet_contacts=[len(c) for c in counts],
                    quiet_confirmed=[sum(v==2 for v in c.values()) for c in counts])
        journal.store(root/"course.json",record)
        print("verified continuation",record["endpoint"]["sha256"],peak,flush=True)


def course(root):
    saved = k.read(root/"course.json")
    require(saved["protocol"]=="H220" and saved["sources"]==sources()
            and saved["study"]==journal.fingerprint(root/"study.json")
            and saved["trace"]==journal.fingerprint(root/"course.jsonl")
            and saved["endpoint"]["sha256"]==journal.fingerprint(root/"course.nvm")
            and saved["endpoint"]["tick"]==END and not saved["endpoint"]["last_action"],
            "unverified passive replay")
    return saved


def run(root,guest):
    study = build.verify(root)
    from .anticipation_setup import setup
    iso,_,_,_ = setup(root.parent/'H217')
    learned = course(root)
    folder = root/"tests"
    require(iso==study["iso"]==(guest/"iso.sha256").read_text().split()[0] and not folder.exists(),
            "guest or output")
    meta=dict(protocol="H220",role="tests",created=time.time(),runs=[],iso=iso,
              study=journal.fingerprint(root/"study.json"),setup=journal.fingerprint(root.parent/"H217/setup/meta.json"),
              sources=sources(),course=journal.fingerprint(root/"course.json"))
    peak = 0
    with bench.record(guest,folder,old.desk.BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,trial,task in schedule():
            before = learned["endpoint"]["sha256"]
            source,save = "course.nvm",f"tests/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/source)==before and
                    journal.fingerprint(root/arm)==study["artifacts"][arm],"invalid origin")
            guard = budget(folder,k.N,study["dims"],peak)
            previous = []
            entry=dict(arm=arm,part=part,first=trial*9,previous=[],tick=END,save=save,old=source,
                       before=before,binary=arm,budget=guard,count=9)
            with process(root/arm,k.N,root/source,root/save,expected_tick=END) as (info,query):
                sample = Resources(info["pid"])
                device.log(dict(t=now(),origin="extern",type="restore",values=[trial,0,task]))
                snapshot(device.stream,name=old.desk.name(task))
                time.sleep(.55)
                device.log(dict(t=now(),origin="extern",type="handover",values=[trial,0,"preview"]))
                for slot in range(9):
                    role = "own" if slot else "preview"
                    obs = capture_turn(device,take,tmp,folder,query,previous,role,-1,slot,END+slot*32)
                    row = dict(i=trial*9+slot,arm=arm,trial=trial,episode=part,task=task,demo_task=-1,
                               slot=slot,perturb=[],**obs,system=sample.read())
                    print(journal.compact(row),file=log,flush=True)
                    previous = row["sent"]
            require(info["peak"]<guard["reserve"],"unexpected peak")
            peak = max(peak,info["peak"])
            entry.update(after=journal.fingerprint(root/save),info=info,pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
            print(arm,part,task,info["peak"],flush=True)
    names = ("actions.jsonl","clock.jsonl","journal.jsonl","guest.mp4")
    meta.update(completed=time.time(),hashes={p:journal.fingerprint(folder/p) for p in names})
    journal.store(folder/"meta.json",meta)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("course","tests"))
    cli.add_argument("--guest",type=Path)
    args=cli.parse_args()
    if args.phase=="course":
        train(args.archive.resolve())
    else:
        require(args.guest is not None,"guest")
        run(args.archive.resolve(),args.guest.resolve())
