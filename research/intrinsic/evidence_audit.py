"""H211. Check the original H209 schedule and the scope of the H210 prediction."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import evidence_study as lab, feedback_audit as ref, feedback_prepare as prep
from . import interference_audit as protocol, live_contacts as optical, terminal_audit as k
from .evidence_replay import field
from .interference_audit import verify_run, common, report
from .long_audit import checked_lines
from .provisional_audit import state
from .sequence_origin import archive, raster


def check_field(root,run,batch,test):
    path = field(root/run["old"],run["tick"])
    folder = root/("tests" if test else "train")
    for row in batch:
        expected = path.sample(raster(folder,row),row["executed"],learn=not test)
        require(row["net"]["local"]==dict(expected,coupled=True),"field at "+str(row["i"]))
    optical.check_state(root/run["save"],run["tick"]+32*len(batch),path)


def predicted(original,observed,replay):
    """Stop at a changed input, or at the first free decision that changes history."""
    answers = dict(inputs=0,proposals=0,matches=0,changed=None,first_unmatched=None)
    for a,b,v in zip(original,observed,replay,strict=True):
        require(a["i"]==b["i"]==v["i"] and a["net"]["keys"]==v["actual"] and
                v["free"]==(a["role"]=="own")== (b["role"]=="own"),"rehearsal identity")
        if any(a[f]!=b[f] for f in ("image","sensor","executed")):
            answers["first_unmatched"] = b["i"]
            break
        answers["inputs"] += 1
        require(b["net"]["keys"]==v["alternate"] and b["net"]["local"]["fired"]==v["new_fired"],
                "unreproduced prediction at "+str(b["i"]))
        answers["proposals"] += 1
        if a["sent"]!=b["sent"]:
            answers["changed"] = dict(i=a["i"],old=a["sent"],new=b["sent"])
            break
        answers["matches"] += 1
    return answers


def compare(root,phase,rows,ends):
    train = phase=="train"
    reference = root.parent/"H209"
    prior = root.parent/"H210"/phase/"replay.json"
    runs,_,original = archive(reference,phase)
    record = k.read(prior)
    require(record["study"]==journal.fingerprint(prior.parent.parent/"study.json") and
            record["audit"]==journal.fingerprint(reference/phase/"audit.json") and
            record["source"]==journal.fingerprint(Path(lab.check.__file__)) and
            len(rows)==len(original)==len(record["records"]),"H210 replay")
    result = {}
    if train:
        for i,arm in enumerate(lab.TRAIN):
            span = slice(i*136,(i+1)*136)
            result[arm] = predicted(original[span],rows[span],record["records"][span])
    for run in runs:
        key = run["save"]
        certificate = record["endpoints"][key]
        if not certificate["comparable"]:
            continue
        if not train and not k.read(root/"train/audit-quick.json")["endpoints"][run["old"]]["sha256"]==run["before"]:
            continue
        span = slice(run["first"],run["first"]+run["count"])
        value = result[run["arm"]] if train else predicted(original[span],rows[span],record["records"][span])
        if not train:
            result[key] = value
        limit = (run["part"]+1)*68 if train else 17
        if value["matches"]>=limit:
            require(ends[key]["sha256"]==certificate["sha256"],"unexpected endpoint at "+key)
    return dict(results=result,source=journal.fingerprint(prior))


def audit(root,phase,quick):
    folder,prior = root/phase,root.parent/"H209"
    test = phase=="tests"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,masks,setup = prep.setup(root.parent/"H197")
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H211",phase,iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==study["setup"]
            and meta["study"]==journal.fingerprint(root/"study.json") and meta["sources"]==study["sources"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==(408 if test else 272),"coverage")
    start = study["parent"]
    require(state(root,"start.nvm",start["sha256"],start["tick"],
                                  start["last_action"])==start,"start state")
    states = {"start.nvm":start}
    interruptions = []
    first = {}
    if test:
        source = k.read(root/"train/audit-quick.json")
        require(source["manifest_sha256"]==journal.fingerprint(root/"train/meta.json") and
                k.read(root/"train/meta.json")["completed"]<=meta["created"],"training chronology")
        states.update(source["endpoints"])
        refs = [set(line) for line in source["demo_line_hashes"]]
    else:
        first = common(rows)
        orig = k.read(prior/"train/meta.json")
        sealed = k.read(prior/"train/audit.json")
        require(sealed["replayed"] and orig["study"]==study["control"] and
                sealed["manifest_sha256"]==journal.fingerprint(prior/"train/meta.json"),"H209 rehearsal")
        refs = k.demos(folder,[dict(r,task=r["demo_task"]) for r in rows if r["role"]=="observe"])
        require([sorted(line) for line in refs]==sealed["demo_line_hashes"],"different terminal reference")
    arms = lab.TEST if test else lab.TRAIN
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents = {},{}
    groups = list(lab.schedule(test))
    for run,(arm,part,episodes) in zip(meta["runs"],groups,strict=True):
        count = len(episodes)*17
        at = episodes[0][0]*17
        binary = "coupled/hold" if test else "coupled/balanced"
        old = f"train/states/{arm[:-1]}-{int(arm[-1])//4-1}.nvm" if test else (
              "start.nvm" if part==0 else f"train/states/{arm}-0.nvm")
        save = f"{phase}/states/{arm}-{part}.nvm"
        start = states[old]
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (at,arm,part,binary,count,old,start["sha256"],save,start["tick"],start["last_action"]),
                "checkpoint history")
        end = state(root,save,run["after"],run["tick"]+32*count,run["pending"])
        batch = rows[at:at+count]
        last,peak = verify_run(folder,run,start,end,batch,events,last,peak,interruptions)
        check_field(root,run,batch,test)
        currents[save] = ref.trace(root,run,start,end,batch,test)
        states[save] = endpoints[save] = end
    events.finish()
    require(len(interruptions)==(0 if test else 32),"treatment count")
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    ref.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+16]["captured"]) for g in rows[::17]])
    scores = {a:report(folder,[r for r in rows if r["arm"]==a],refs,masks) for a in arms}
    out = dict(protocol="H211",currents=currents,role=phase,manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),optics=journal.fingerprint(Path(optical.__file__)),
               baseline=journal.fingerprint(Path(protocol.__file__)),prediction=compare(root,phase,rows,endpoints),
               endpoints=endpoints,peak_acquisition=peak,camera=camera,first_change=first,interference=interruptions,
               historical_setup=setup,screens=screens,arms=scores,demo_line_hashes=[sorted(v) for v in refs],
               windows=len(rows),trials=len(rows)//17,primary=sum(v["primary"] for v in scores.values()),replayed=False)
    if not quick:
        out["peak"] = k.replay(root,phase,study,meta,rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)
    print("verified",phase,len(rows),out["primary"],"/",out["trials"],flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.phase,args.quick)
