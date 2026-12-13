"""H232. Remove only the additional inhibition, with temporal excitation intact."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from observatory import journal
from . import successor_build as build, terminal_audit as k
from .audit import require
from .hundred import budget, process
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_build import hashes
from .sequence_origin import archive


def contrast(original,probe,common):
    """Check all ordinary effects until the first distinct current, inclusive."""
    a,b = original,probe
    if not common:
        return
    require(all(a[key]==b[key] for key in ("local","prediction","successor","trace","visual_trace")),
            "change upstream of inhibition")
    require(b["quiet"]==dict(a["quiet"],connected=a["quiet"]["fired"][0]), "unexpected quiet switch")
    for x,y in zip(a["bins"],b["bins"],strict=True):
        require(all(x[key]==y[key] for key in ("relay","motor_arrivals","traffic","core","copy","signature")),
                "earlier state or drive differs")
        require(y["inhibition"]==int(b["quiet"]["connected"]), "remaining current")
    if a["quiet"]["connected"]==b["quiet"]["connected"]:
        require(exact(a,b),"divergence before current")


def measure(root,out,work):
    study = build.verify(root)
    _,audit,rows = archive(root,"tests")
    files,ref = build.source(root)
    require(audit["windows"]==len(rows)==136 and study["native"]==ref["native"], "origin")
    # Keep the new connections and their state. The original quiet path still
    # inhibits; the common trace reads the resulting previous inhibition.
    files["successor.rs"] = change(files["successor.rs"],"inhibition |= u32::from(pause);","let _ = pause;")
    build.compile_all(work,files)
    binary = work/"successor"
    require(journal.fingerprint(binary)!=study["artifacts"]["successor"], "unchanged program")
    frame = work/"input.ppm"
    peak = 0
    cases = []
    for trial in range(8):
        batch = rows[trial*17:(trial+1)*17]
        guard = budget(work,k.N,study["dims"],peak)
        current,choice = None,None
        events = []
        with process(binary,k.N,root/"course.nvm",expected_tick=build.END) as (info,query):
            for slot,r in enumerate(batch):
                require((r["trial"],r["slot"])==(trial,slot) and
                        r["executed"]==(batch[slot-1]["sent"] if slot else []), "copy")
                journal.restore_frame(root/"tests",r["sensor"],frame)
                a,b = r["net"],query(frame,r["executed"])
                contrast(a,b,current is None)
                if current is None and a["quiet"]["connected"]!=b["quiet"]["connected"]:
                    current = slot
                sent = b["keys"] if slot else []
                events.append(dict(slot=slot,factual=r["sent"],probe=sent,
                        regular=sum(a["motor"]),without=sum(b["motor"]),
                        image=a["quiet"]["fired"][0],fresh=a["successor"]["quiet"],
                        held=a["successor"]["held"],actual_inhibition=a["quiet"]["connected"],
                        probe_inhibition=b["quiet"]["connected"]))
                if r["sent"]!=sent:
                    require(current is not None, "change without intervention")
                    choice = slot
                    break
        require(info["peak"]<guard["reserve"],"peak")
        peak=max(peak,info["peak"])
        cases.append(dict(task=batch[9]["task"],trial=trial,current=current,choice=choice,events=events))
        print(trial,current,choice,events[-1],flush=True)
    stats = [{"total":len(g),"overlap":sum(n["quiet"]["fired"][0] and
               (n["successor"]["quiet"] or n["successor"]["held"]) for n in g),
              "additional":sum(n["quiet"]["connected"] and not n["quiet"]["fired"][0] for n in g)}
             for g in ([r["net"] for r in rows if r["stage"]==stage] for stage in ("first","second"))]
    shutil.copy2(binary,out/"without_temporal_inhibition")
    return dict(protocol="H232",source=journal.fingerprint(Path(__file__)),native=hashes(files),
                plan=journal.fingerprint(Path(__file__).with_name("H232.md")),
                binary=journal.fingerprint(binary),reference=journal.fingerprint(root/"tests/audit.json"),
                peak=peak,cases=cases,factual=stats)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    root,path=args.archive.resolve(),args.output.resolve()
    require(root.name=="H231" and path==root.parent/"setup-H232/rest.json" and not args.output.is_symlink()
            and not path.exists() and not (path.parent/"without_temporal_inhibition").exists(),"preserve data")
    memory_limit(100_000_000)
    path.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        result=measure(root,path.parent,Path(tmp))
    with path.open("x") as f:
        f.write(journal.compact(result))
    print(result["factual"],journal.fingerprint(path),flush=True)
