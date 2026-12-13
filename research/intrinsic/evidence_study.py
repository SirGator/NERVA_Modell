"""H211. Repeat H209 in Debian with the verified H210 local plasticity gate."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from .audit import require
from . import evidence_build as build, evidence_replay as check, interference_study as control
from . import feedback_study as lab
from .feedback_desk import BLANK
from .hundred import budget, process, sizes
from .interference_study import TRAIN, TEST, schedule, episode_run
from .terminal_audit import N, read


def provenance(root):
    source = root.parent/"H210"
    old = root.parent/"H209"
    baseline = control.verify(old)
    study = build.verify(source)
    rehearsal = read(source/"train/replay.json")
    require(rehearsal["study"]==journal.fingerprint(source/"study.json") and
            rehearsal["source"]==journal.fingerprint(Path(check.__file__)) and
            rehearsal["audit"]==journal.fingerprint(old/"train/audit.json") and
            rehearsal["endpoints"]["train/states/erase-0.nvm"]["resumed_after"]>0 and
            study["parent"]==baseline["parent"] and study["reference"]==journal.fingerprint(old/"study.json")
            and all(rehearsal["endpoints"][f"train/states/clean-{j}.nvm"]["same"] for j in range(2)),
            "training rehearsal or common state")
    files = dict(study["artifacts"])
    # The unmodified H203 frozen program reads the same checkpoint layout.
    files["coupled/hold"] = baseline["artifacts"]["coupled/hold"]
    sources = {p:journal.fingerprint(Path(__file__).with_name(p)) for p in
               ("H211.md","evidence_study.py","interference_study.py","evidence_build.py","evidence_replay.py")}
    return dict(study="H211",iso=study["iso"],parent=study["parent"],dims=study["dims"],
                setup=study["setup"],reference=rehearsal["study"],control=study["reference"],
                training=journal.fingerprint(source/"train/replay.json"),native=study["native"],
                frozen=baseline["native"],sources=sources,artifacts=files)


def verify(root):
    study = read(root/"study.json")
    require(study==provenance(root) and all(journal.fingerprint(root/f)==digest for
            f,digest in study["artifacts"].items()) and all(sizes(root/f)==study["dims"]
            for f in control.prep.FILES[1:]),"H211 provenance")
    return study


def prepare(root):
    require(not (root/"study.json").exists() and not any((root/f).exists() for f in control.prep.FILES)
            and shutil.disk_usage(root).free > 16<<30,"fresh output and recording space")
    study = provenance(root)
    (root/"coupled").mkdir()
    for f in control.prep.FILES:
        shutil.copy2(root.parent/("H209" if f=="coupled/hold" else "H210")/f,root/f)
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",study["parent"]["sha256"],flush=True)


def run(guest,root,phase):
    test = phase=="tests"
    study = verify(root)
    folder = root/phase
    iso = (guest/"iso.sha256").read_text().split()[0]
    require(study["iso"]==iso and not folder.exists(),"guest or output")
    meta = dict(protocol="H211",role=phase,created=time.time(),runs=[],iso=iso,
                study=journal.fingerprint(root/"study.json"),setup=study["setup"],sources=study["sources"])
    peak = i = 0
    with bench.record(guest,folder,BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,group in schedule(test):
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
    cli.add_argument("phase",choices=("prepare","train","tests"))
    cli.add_argument("--guest",type=Path)
    args = cli.parse_args()
    if args.phase=="prepare":
        prepare(args.archive.resolve())
    else:
        require(args.guest is not None,"guest")
        run(args.guest.resolve(),args.archive.resolve(),args.phase)
