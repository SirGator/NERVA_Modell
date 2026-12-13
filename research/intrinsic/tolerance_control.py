"""Follow each tolerance profile to the first different physical output, using H274 as a cross-check."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from observatory import journal
from .audit import require
from .anticipation_study import header
from . import margin_control as replay, regional_choice as motor, tolerance_build as build
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import archive
from .terminal_audit import PORTS, read

SHA=journal.fingerprint


def filter_prediction(net,limits,mode):
    """Remove a prediction before the union, even if another pathway transmits the same port."""
    pred=net["prediction"]
    raw=dict(pred,fired=net["tolerance"]["raw"] if "tolerance" in net else pred["fired"])
    passed,record=build.local.restrict(raw,limits,mode)
    keys=[PORTS[k] for k in net["binding"]["fired"]]+(["quiet"] if net["binding"]["quiet"] else [])
    drive=motor.drive(dict(net,prediction=dict(pred,fired=passed)),keys,False)
    require(drive[1]==net["quiet"]["connected"],"unexpected change in inhibitory feedback")
    return drive,record,passed


def record(trace,batch,mode,limits):
    events=[]
    for net,r in zip(trace,batch):
        (ports,quiet),evidence,allowed=filter_prediction(r["net"],limits,mode)
        require(net["tolerance"]==evidence and net["prediction"]["fired"]==allowed
                and tuple(net["prediction"]["relay"])==ports and net["quiet"]["connected"]==quiet,
                "different activation")
        step,channels=motor.shift.routed(net,r["executed"])
        step.update(ticks={k:c["spikes"] for k,c in channels.items() if c["spikes"]},
                    sent=net["keys"] if r["slot"] else [],blocked=evidence["blocked"])
        events.append(step)
    return events


def reference(root,study,tmp):
    old=root.parent/"H273"
    states,audit,rows=archive(old,"tests")
    limits=read(root/"limits.json")["limits"]
    require(len(states)==16 and len(rows)==audit["windows"]==272 and
            SHA(old/"course.nvm")==SHA(root/"course.nvm"),"guest or checkpoint")
    peaks=dict.fromkeys(build.MODES,0)
    trials=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i,state in enumerate(states):
            batch=rows[17*i:17*i+17]
            replay.capacity(tmp,study["dims"],max(peaks.values()))
            futures={k:pool.submit(replay.run,k,(root/k,study,root/"course.nvm"),batch,tmp,
                                   old/"tests",False,peaks[k]) for k in build.MODES}
            paths={}
            for mode,(k,future) in enumerate(futures.items()):
                trace,end,_,peak=future.result()
                peaks[k]=max(peaks[k],peak)
                if k=="bypass":
                    require(len(trace)==17 and end==state["after"]==SHA(old/state["save"]),"old state")
                    for net,r in zip(trace,batch,strict=True):
                        require(exact({k:v for k,v in net.items() if k!="tolerance"},r["net"]),"old network")
                paths[k]=record(trace,batch,mode,limits)
            trials.append(dict(trial=i,paths=paths))
            print(i,[(k,len(v),v[-1]["sent"]) for k,v in paths.items()],flush=True)
    return dict(reference=SHA(old/"tests/audit.json"),study=SHA(root/"study.json"),peaks=peaks,
                source=SHA(Path(__file__)),trials=trials)


def event_end(trace,batch):
    i=len(trace)-1
    changed=trace[-1]["sent"]!=batch[i]["sent"]
    require(changed or i==len(batch)-1,"incomplete prefix")
    return i if changed else None


def compare(root,guest):
    prior=root.parent/"H274"
    exe=prior/"retinal_motor"
    check=read(prior/"choices.json")
    require(check["program"]==SHA(exe) and check["native"]==SHA(motor.SRC)
            and check["source"]==SHA(Path(motor.__file__)),"isolated motors")
    controls=read(root/"control.json")
    require(controls["study"]==SHA(root/"study.json") and controls["source"]==SHA(Path(__file__)),
            "changed native comparison")
    limits=read(root/"limits.json")["limits"]
    saved=header(root/"course.nvm")
    start={k:saved[k] for k in ("tick","motor")}
    cases=[]
    with motor.engine(exe) as proc:
        for tag in ("H273",guest):
            source=root.parent/tag
            states,audit,rows=archive(source,"tests")
            require(len(states)==16 and len(rows)==272 and SHA(root/"course.nvm")==SHA(source/"course.nvm"),
                    "different comparison input")
            for i in range(16):
                batch=rows[17*i:17*i+17]
                trial=motor.Trial(proc,start,batch)
                paths={}
                for mode,k in enumerate(build.MODES):
                    specs=[filter_prediction(r["net"],limits,mode) for r in batch]
                    trace=trial.compute(tuple(s[0] for s in specs))
                    end=event_end(trace,batch)
                    if tag=="H273":
                        motor.validate(trace,controls["trials"][i]["paths"][k])
                    elif k=="joined":
                        expected=record([r["net"] for r in batch],batch,mode,limits)
                        motor.validate(trace,expected)
                        require(end is None,"changed guest choice")
                    paths[k]=dict(end=end,windows=len(trace),steps=trace,
                                  blocked=[s[1]["blocked"] for s in specs[:len(trace)]])
                if tag==guest:
                    target=audit["arms"]["joined"]["trials"][i]["expected"]
                    cases.append(dict(trial=i,task=batch[9]["task"],target=target,paths=paths))
    return dict(guest=guest,archive=SHA(root.parent/guest/"tests/audit.json"),source=SHA(Path(__file__)),
                motor=SHA(exe),control=SHA(root/"control.json"),trials=cases)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--guest",choices=("H276","H277"))
    memory_limit(100_000_000)
    args=cli.parse_args()
    root=args.archive.resolve()
    study=build.verify(root)
    out=root/((args.guest or "control")+".json")
    require(not out.exists() and not out.is_symlink(),"preserve prior comparison")
    with TemporaryDirectory(dir=root.parent) as tmp:
        result=compare(root,args.guest) if args.guest else reference(root,study,Path(tmp))
    with out.open("x") as stream:
        stream.write(journal.compact(result))
    print(SHA(out))
