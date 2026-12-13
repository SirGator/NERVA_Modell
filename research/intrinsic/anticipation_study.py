"""H217. Continue the whole H211 clean model during sensory replay, then use the real desktop.

The sealed course sees only the original guest sensor rasters. During tests
capture_turn routes single decoded keys without inspecting the task or scores.
"""
import argparse
import json
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import anticipation_desk as desk, anticipation_build as build, anticipate
from . import terminal_audit as k, live_contacts
from .hundred import budget, process
from .hundred_audit import exact
from .local_study import capture_turn
from .sequence_origin import archive, raster
from .provisional_audit import state

TEST = ("silent","exact","tolerant")
TASKS = (8,9,12,13,14,15,16,17)
START, END = 29232, 30768
FILES = ("H217.md","anticipation_desk.py","anticipation_build.py","anticipation_study.py",
         "anticipate.py","effect_range.py","local_study.py","exposure.py","hundred.py")


def sources():
    return {f:journal.fingerprint(Path(__file__).with_name(f)) for f in FILES}


def schedule():
    for j,arm in enumerate(TEST):
        for part,task in enumerate(TASKS):
            yield arm, part, 8*j+part, task


def teaching(root):
    """Select only the archived public demonstration period, without passing trial boundaries."""
    old = root.parent/"H211"
    _,audit,train = archive(old,"train")
    rows = [r for r in train if r["arm"]=="clean" and r["role"]=="observe"]
    require(len(rows)==48 and all(r["i"]==17*(j//6)+j%6 and not r["sent"] and
            not r["executed"] for j,r in enumerate(rows)), "passive observations")
    require(audit["endpoints"]["train/states/clean-1.nvm"]["sha256"] ==
            journal.fingerprint(root/"start.nvm"), "unverified transfer")
    return old/"train",rows


def header(path):
    with path.open("rb") as stream:
        magic,n = struct.unpack("<8sI",stream.read(12))
        require(magic==b"NV203P01" and 0<n<=32*2**20,"checkpoint format")
        return json.loads(stream.read(n))


def predict(layer, inputs, arm, usual):
    value = layer.discharge(inputs)
    if arm=="tolerant":
        value["fired"] = [p for p,v in enumerate(value["excite"]) if v and value["familiar"]-v<=8]
    value["relay"] = sorted(set(usual).union(value["fired"] if arm in ("exact","tolerant") else []))
    return value


def check_header(path,layer):
    saved = header(path)["prediction"]
    def compare(observed, expected):
        require({int(c):n for c,n in observed.items()}=={c:n for (_,c),n in expected.items()},
                "prediction counter mismatch")
    compare(saved["seen"],layer.seen)
    for a,b in zip(saved["coactive"],layer.coactive,strict=True):
        compare(a,b)


def frozen_course(root):
    origin,rows = teaching(root)
    m,_,_ = live_contacts.history(root/"start.nvm",START)
    grids = {}
    batch = []
    for r in rows:
        key = r["sensor"]
        if key not in grids:
            g = raster(origin,r)
            grids[key] = dict(gray=g,pooled=anticipate.features(g,"pooled"))
        batch.append(grids[key])
    layer,steps = anticipate.lesson(m.on,batch,"pooled","dual",1)
    return layer,steps,batch


def validate_course(root,records):
    """Check every counter change against H216 starting at the same empty layer."""
    layer,steps,batch = frozen_course(root)
    replay = anticipate.Anticipation()
    for j,(step,grid,net) in enumerate(zip(steps,batch,records,strict=True)):
        predicted = predict(replay,grid["pooled"],"teach",net["local"]["fired"])
        if j:
            replay.learn(batch[j-1]["pooled"],step["fired"])
        predicted.update(optical=step["fired"], changes=step["changes"])
        actual = net["prediction"]
        require(all(actual.get(key)==v for key,v in predicted.items()),f"prediction at {j}")
    check_header(root/"course.nvm",layer)
    return layer


def train(root):
    study = build.verify(root)
    origin,rows = teaching(root)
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
        old = root/"start.nvm"
        direct = execute(root/"teach",old,dest,0,48)
        layer = validate_course(root,direct)
        mid,restored = Path(work)/"half",Path(work)/"joined"
        repeated = execute(root/"teach",old,mid,0,24)+execute(root/"teach",mid,restored,24,48)
        require(all(exact(a,b) for a,b in zip(repeated,direct,strict=True)) and
                journal.fingerprint(dest)==journal.fingerprint(restored),"restart")
        prior = root.parent/"H211/coupled/hold"
        require(journal.fingerprint(prior)==k.read(root.parent/"H211/study.json")["artifacts"]["coupled/hold"],
                "H211 reference")
        ref = Path(work)/"reference"
        previous = execute(prior,old,ref,0,48)
        require(all(exact({k:v for k,v in a.items() if k!="prediction"},b)
                for a,b in zip(direct,previous,strict=True)),"old network changed")
        h = header(dest)
        h.pop("prediction")
        require(h==header(ref),"different original state")
        checkpoint = state(root,"course.nvm",journal.fingerprint(dest),END,[])
        before = state(root,"start.nvm",journal.fingerprint(old),START,[])
        baseline = state(Path(work),"reference",journal.fingerprint(ref),END,[])
        require(checkpoint["weights"]==before["weights"] and all(checkpoint[f]==baseline[f]
                for f in ("core","ever","weights")),"core activity")
        with dest.open("rb") as a,ref.open("rb") as b:
            for stream in (a,b):
                stream.seek(8)
                stream.seek(12+int.from_bytes(stream.read(4),"little"))
            require(a.read(44*k.N)==b.read(44*k.N),"different core bytes")
        with (root/"course.jsonl").open("x") as f:
            for r,net in zip(rows,direct,strict=True):
                print(journal.compact(dict(i=r["i"],sensor=r["sensor"],net=net)),file=f)
        record=dict(protocol="H217",study=journal.fingerprint(root/"study.json"),sources=sources(),
                    start=before,endpoint=checkpoint,peak=peak,trace=journal.fingerprint(root/"course.jsonl"),
                    afferents=len(layer.seen),contacts=sum(len(v) for v in layer.coactive),
                    confirmed=sum(sum(n==2 for n in v.values()) for v in layer.coactive),
                    reference=journal.fingerprint(ref),completed=time.time())
        journal.store(root/"course.json",record)
        print("verified continuation",record["endpoint"]["sha256"],peak,flush=True)


def course(root):
    saved = k.read(root/"course.json")
    require(saved["protocol"]=="H217" and saved["sources"]==sources()
            and saved["study"]==journal.fingerprint(root/"study.json")
            and saved["trace"]==journal.fingerprint(root/"course.jsonl")
            and saved["endpoint"]["sha256"]==journal.fingerprint(root/"course.nvm")
            and saved["endpoint"]["tick"]==END and not saved["endpoint"]["last_action"],
            "unverified passive replay")
    return saved


def run(root,guest):
    study = build.verify(root)
    from .anticipation_setup import setup
    iso,_,_,_ = setup(root)
    learned = course(root)
    folder = root/"tests"
    require(iso==study["iso"]==(guest/"iso.sha256").read_text().split()[0] and not folder.exists(),
            "guest or output")
    meta=dict(protocol="H217",role="tests",created=time.time(),runs=[],iso=iso,
              study=journal.fingerprint(root/"study.json"),setup=journal.fingerprint(root/"setup/meta.json"),
              sources=sources(),course=journal.fingerprint(root/"course.json"))
    peak = 0
    with bench.record(guest,folder,desk.BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,trial,task in schedule():
            before = learned["endpoint"]["sha256"]
            old,save = "course.nvm",f"tests/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/old)==before and
                    journal.fingerprint(root/arm)==study["artifacts"][arm],"invalid origin")
            guard = budget(folder,k.N,study["dims"],peak)
            previous = []
            entry=dict(arm=arm,part=part,first=trial*9,previous=[],tick=END,save=save,old=old,
                       before=before,binary=arm,budget=guard,count=9)
            with process(root/arm,k.N,root/old,root/save,expected_tick=END) as (info,query):
                sample = Resources(info["pid"])
                device.log(dict(t=now(),origin="extern",type="restore",values=[trial,0,task]))
                snapshot(device.stream,name=desk.name(task))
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
