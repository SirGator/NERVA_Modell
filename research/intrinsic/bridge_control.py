"""H272 and H273. Follow actual retinal spikes up to the first changed physical choice."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from observatory import journal
from .audit import require
from . import bridge_gate, bridge_build, bridge_check as check, margin_control as replay
from . import wording_study as lab, wording_audit as audit
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster
from .terminal_audit import PORTS

SHA=journal.fingerprint
MODES=check.bridge.MODES


def describe(batch,trace,folder,optics,outputs):
    records=[]
    for r,net in zip(batch,trace):
        plain=r["net"]["displacement"]
        d=net["displacement"]
        if optics is None:
            require(d==plain,"changed reference")
        else:
            require(d==optics.read(raster(folder,r),plain),"different spikes, contacts or offsets")
        matches=d["matches"]
        active={c for match in matches for c in outputs[match["unit"]]}
        bind=net["binding"]
        require(bind["hits"]==len(matches) and bind["quiet"]==("quiet" in active)
                and bind["fired"]==[j for j,k in enumerate(PORTS) if k in active],"contact mismatch")
        event,channels=replay.CONTROL.routed(net,r["executed"])
        records.append(dict(event,matches=matches,regional=d.get("regional"),
                       ticks={k:c["spikes"] for k,c in channels.items() if c["spikes"]},
                       counts=net["motor"],sent=net["keys"] if r["slot"] else []))
    return records


def measure(root,program,tmp):
    require(root.name in {"H272","H273"},"invalid intervention")
    recording=root.parent/"H271"
    reference=lab.verify(recording)
    meta=(bridge_gate if root.name=="H273" else bridge_build).verify(root,program)
    states,report,rows=archive(recording,"tests")
    course=meta["artifacts"]["course.nvm"]
    require(report["windows"]==len(rows)==272 and report["trials"]==len(states)==16
            and reference["artifacts"]["course.nvm"]==course,"incompatible history")
    folder=recording/"tests"
    learned,tables=check.signals(program,root,folder,rows,MODES)
    optics={k:check.Optics(root,learned,table,k) for k,table in tables.items()}
    models={k:(root/k,meta,root/"course.nvm") for k in MODES}
    models["baseline"]=(recording/"joined",reference,recording/"course.nvm")
    outputs=replay.prior.edge.contacts(replay.header(root/"course.nvm")["binding"])
    peaks=dict.fromkeys(models,0)
    trials=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i,state in enumerate(states):
            batch=rows[17*i:17*i+17]
            pair,q=audit.PLAN[i]
            require(state["before"]==course and state["after"]==SHA(recording/state["save"])
                    and state["after"]==report["endpoints"][state["save"]]["sha256"]
                    and all((r["trial"],r["slot"],r["task"])==(i,j,8 if j<9 else q)
                            for j,r in enumerate(batch)),"recording order or state")
            replay.capacity(tmp,meta["dims"],max(peaks.values()))
            jobs={k:pool.submit(replay.run,k,model,batch,tmp,folder,k=="baseline",peaks[k])
                  for k,model in models.items()}
            paths,traces,ends={},{},{}
            for k,job in jobs.items():
                trace,end,_,peak=job.result()
                traces[k]=trace
                ends[k]=end
                peaks[k]=max(peaks[k],peak)
                paths[k]=describe(batch,trace,folder,optics.get(k),outputs)
            require(len(traces["baseline"])==17 and ends["baseline"]==state["after"],"baseline state")
            comparisons={a+"_"+b:replay.prior.contrast(traces[a],traces[b],paths[a],paths[b])
                         for a,b in (("baseline",k) for k in MODES)}
            for b in MODES[1:]:
                comparisons["joined_"+b]=replay.prior.contrast(traces["joined"],traces[b],
                                                               paths["joined"],paths[b])
            trials.append(dict(trial=i,group=audit.GROUPS[i//4],task=q,pair=pair,
                               expected=report["arms"]["joined"]["trials"][i]["expected"],
                               paths=paths,ends=ends,comparisons=comparisons))
            print(i,[(k,c["first"]["proposal"],c["first"]["choice"]) for k,c in comparisons.items()],
                  flush=True)
    return dict(study=root.name,history=SHA(folder/"audit.json"),course=course,
                build=SHA(root/("gate.json" if root.name=="H273" else "study.json")),
                binaries={k:SHA(v[0]) for k,v in models.items()},peaks=peaks,
                windows={k:sum(len(t["paths"][k]) for t in trials) for k in models},
                sources=[SHA(Path(m.__file__)) for m in (check,check.bridge,replay,replay.prior,replay.CONTROL)],
                source=SHA(Path(__file__)),trials=trials)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("program",type=Path)
    memory_limit(100_000_000)
    args=cli.parse_args()
    root=args.archive.resolve()
    out=root/"control.json"
    require(not out.exists() and not out.is_symlink(),"preserve prior control")
    with TemporaryDirectory(dir=root.parent) as tmp:
        result=measure(root,args.program.resolve(),Path(tmp))
    with out.open("x") as stream:
        stream.write(journal.compact(result))
    print(result["windows"],SHA(out))
