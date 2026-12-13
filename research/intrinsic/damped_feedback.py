"""H199. Use the existing H136 self-inhibition during the complete H197 protocol."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now,snapshot
from .audit import require
from . import cue_build as cue, feedback_prepare as prep, feedback_study as lab
from .feedback_desk import name,BLANK
from .hundred import budget,process,sizes
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .local_study import capture_turn
from .long_audit import checked_lines
from .terminal_audit import N,read


def source(root):
    h197 = root.parent/"H197"
    baseline = prep.verify(h197)
    origin = root.parent/"H136"
    original = cue.verify(origin)
    files = cue.generate(origin,"damped")
    require(cue.hashes(files)==original["records"]["damped"]["sources"],"H136 program")
    sources = {p:journal.fingerprint(Path(__file__).with_name(p)) for p in
               ("H199.md","damped_feedback.py","cue_build.py","feedback_study.py","local_study.py")}
    record = dict(study="H199",iso=baseline["iso"],parent=baseline["parent"],dims=baseline["dims"],
                  setup=baseline["setup"],reference=journal.fingerprint(h197/"study.json"),
                  h136=journal.fingerprint(origin/"study.json"),native=cue.hashes(files),sources=sources)
    return files,record


def verify(root):
    _,expected = source(root)
    study = read(root/"study.json")
    require(all(study[k]==v for k,v in expected.items()) and
            set(study["artifacts"])==set(prep.FILES) and
            all(journal.fingerprint(root/k)==v for k,v in study["artifacts"].items()) and
            study["artifacts"]["start.nvm"]==study["parent"]["sha256"] and
            all(sizes(root/k)==study["dims"] for k in prep.FILES[1:]),"H199 provenance")
    return study


def check(tmp,prior,program,rows):
    """Match the previous build exactly until the expected local inhibition intervenes."""
    first = prior/"start.nvm"
    tick = prep.build.START
    path = tmp/"screen.ppm"
    peak = 0

    def execute(binary,start,dest,a,b):
        nonlocal peak
        guard = budget(tmp,N,sizes(binary),peak)
        trace = []
        with process(binary,N,start,dest,expected_tick=tick+32*a) as (info,query):
            for r in rows[a:b]:
                journal.restore_frame(prior/"train",r["sensor"],path)
                trace.append(query(path,r["executed"]))
        require(info["peak"]<guard["reserve"],"peak")
        peak = max(peak,info["peak"])
        return trace

    end,mid,resumed = [tmp/n for n in ("end","mid","resumed")]
    direct = execute(tmp/program,first,end,0,16)
    split = execute(tmp/program,first,mid,0,9)+execute(tmp/program,mid,resumed,9,16)
    digest = journal.fingerprint(end)
    require(digest==journal.fingerprint(resumed) and all(exact(a,b) for a,b in zip(direct,split,strict=True)),
            "restart or measurement")
    ref = tmp/"reference"
    reference = execute(prior/"coupled"/program,first,ref,0,16)
    first_change = None
    for i,(net,old,r) in enumerate(zip(direct,reference,rows,strict=True)):
        if program=="balanced":
            require(exact(old,r["net"]),"H197 source")
        before = old["local"]
        drive = [v-128*int(c) for v,c in zip(before["drive"],old["bins"][0]["copy"],strict=True)]
        fired = [p for p,v in enumerate(drive) if v>=8]
        require(net["local"]==dict(before,drive=drive,fired=fired) and
                net["visual_trace"]==old["visual_trace"],"local effect")
        if first_change is None and fired!=before["fired"]:
            first_change = i
        if first_change is None:
            require(exact(dict(net,local=before),old),"unrelated change")
    require(prep.build.comparable(end)[1]==prep.build.comparable(ref)[1],"changed core")
    for p in (end,mid,resumed,ref):
        p.unlink()
    return dict(end=digest,first=first_change,peak=peak)


def build(root):
    memory_limit(100_000_000)
    require(not (root/"study.json").exists() and not any((root/p).exists() for p in prep.FILES),"preserve study")
    files,study = source(root)
    prior = root.parent/"H197"
    meta = read(prior/"train/meta.json")
    require(meta["completed"] and read(prior/"train/audit-quick.json")["manifest_sha256"]==
            journal.fingerprint(prior/"train/meta.json"),"H197 training")
    rows = checked_lines(prior/"train/journal.jsonl",meta["hashes"]["journal.jsonl"],lambda i:i<16)
    require(len(rows)==16 and rows[0]["executed"]==study["parent"]["last_action"],"reference")
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        cue.compile_models(tmp,files)
        study["checks"] = {p:check(tmp,prior,p,rows) for p in ("balanced","hold")}
        (root/"coupled").mkdir()
        for p in ("balanced","hold"):
            shutil.copy2(tmp/p,root/"coupled"/p)
    shutil.copyfile(prior/"start.nvm",root/"start.nvm")
    study["artifacts"] = {p:journal.fingerprint(root/p) for p in prep.FILES}
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",study["checks"],flush=True)


def episode_run(device,take,tmp,folder,query,sample,log,arm,test,i,tick,previous,trial,episode,task):
    for slot in range(lab.WINDOWS):
        role,restore = lab.phase_at(test,arm,slot)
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
    return i,tick,previous


def run(guest,root,phase):
    test = phase=="tests"
    study = verify(root)
    folder = root/phase
    iso = (guest/"iso.sha256").read_text().split()[0]
    require(study["iso"]==iso and not folder.exists(),"guest or output")
    meta = dict(protocol="H199",role=phase,created=time.time(),runs=[],iso=iso,
                study=journal.fingerprint(root/"study.json"),setup=study["setup"],sources=study["sources"])
    peak = i = 0
    with bench.record(guest,folder,BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,group in lab.schedule(test):
            binary,old,before,previous,tick = lab.origin(root,arm,part,test,study,meta)
            save = f"{phase}/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/old)==before,"invalid origin")
            guard = budget(folder,N,sizes(root/binary),peak)
            entry = dict(arm=arm,part=part,first=i,previous=previous,tick=tick,old=old,
                         save=save,before=before,binary=binary,budget=guard)
            with process(root/binary,N,root/old,root/save,expected_tick=tick) as (info,query):
                sample = Resources(info["pid"])
                for trial,episode,task in group:
                    i,tick,previous = episode_run(device,take,tmp,folder,query,sample,log,
                                                       arm,test,i,tick,previous,trial,episode,task)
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
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("build","train","tests"))
    cli.add_argument("--guest",type=Path)
    args = cli.parse_args()
    if args.phase=="build":
        build(args.archive.resolve())
    else:
        require(args.guest is not None,"guest")
        run(args.guest.resolve(),args.archive.resolve(),args.phase)
