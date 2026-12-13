"""H234. Paired new requests after both first results on the continuous Debian screen."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import transfer_study as lab, successor_audit as ref, follow_audit as old
from . import located_trace as spatial, terminal_audit as k
from .field_audit import Persistent
from .hundred_audit import exact
from .sequence_origin import raster, archive


def check_sequence(folder,start,batch,baseline,layer,model,learned,counts,saved,end,links,weights):
    """Match only the first task to H231. Reconstruct the entire observation stream."""
    local = Persistent(start)
    sustained = False
    for j,r in enumerate(batch):
        net = r["net"]
        if j<9:
            b = baseline[j]
            require(all(r[f]==b[f] for f in ("slot","task","image","sensor","executed","sent"))
                    and exact(net,b["net"]),"first history differs from H231")
        grid = spatial.fields(raster(folder,r))
        projected,step = local.advance(grid,bool(net["local"]["active"]),bool(r["executed"]))
        require(step==net["trace"],"trace mismatch at "+str(r["i"]))
        sustained = ref.read(net,spatial.pool(projected),layer,model,learned,counts,weights,
                             sustained,bool(r["executed"]))
        local.trace.quiet = net["quiet"]["connected"]
    require(end["prediction"]==saved and end["traces"]==local.snapshot()
            and end["successor"]==dict(links,sustained=sustained),"stored projection")


def crossed(arms):
    """Count cases both ways. A row is one preceding output and one sentence pair."""
    grid = {}
    for arm,part,j,first,second in lab.schedule():
        t = arms[arm]["trials"][part]
        require((t["trial"],t["previous"]["task"],t["task"],t["repeated"])==
                (j,first,second,second%2==first%2),"unpaired trial")
        grid[first,second] = t
    require(len(grid)==16,"missing cell")
    def count(cells):
        return sum(t["both"] for t in cells)
    texts = [count((grid[8,i],grid[9,i])) for i in lab.desk.SECOND]
    pairs = [count((grid[j,i],grid[j,i+1])) for j in (8,9) for i in lab.desk.SECOND[::2]]
    total = count(grid.values())
    for axis in (texts,pairs):
        require(sum(axis)==total and total+axis.count(0)==8+axis.count(2),"imbalanced pairs")
    return dict(by_text=texts,by_history_pair=pairs,
                by_pair=[x+y for x,y in zip(pairs[:4],pairs[4:],strict=True)],
                both=total,repeat=count(t for t in grid.values() if t["repeated"]),
                switch=count(t for t in grid.values() if not t["repeated"]),
                first_free=sum(t["first_free"] for t in grid.values()))


def contrasts(folder,rows):
    """Same sentence after distinct histories and different requests after the same history."""
    first = [r for r in rows if r["slot"]==9]
    require(len(first)==16,"new looks")
    def pair(i,j):
        a,b = first[i],first[j]
        difference = old.differences(folder,a,b)
        return dict(trials=[i,j],tasks=[a["task"],b["task"]],**difference,
                    choices=[a["sent"],b["sent"]])
    return dict(histories=[pair(i,8+i) for i in range(8)],
                requests=[pair(i,i+1) for i in range(0,16,2)])


def audit(root,quick):
    folder,prior,origin = root/"tests",root.parent/"H220",root.parent/"H231"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,setup = lab.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H234","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==study["setup"]
            and iso==study["iso"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==lab.sources() and meta["course"]==study["course"]
            and k.read(origin/"tests/meta.json")["completed"]<=meta["created"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = old.history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==272 and len(meta["runs"])==16,"coverage")
    _,baseline,original = archive(origin,"tests")
    require(baseline["windows"]==136 and k.read(origin/"study.json")["parent"]==study["parent"],"origin")
    refs = [set(line) for line in baseline["demo_line_hashes"]]
    learned = lab.lab.old.course(prior)
    layer = old.ref.course_state(prior,learned)
    counts = lab.lab.old.check_quiet(prior,[r["net"] for r in k.h.lines(prior/"course.jsonl")])
    model,gray,_ = old.live_contacts.history(root/"course.nvm",lab.START)
    grid = spatial.fields(gray)
    header = lab.lab.old.old.header
    saved = header(root/"course.nvm")["prediction"]
    links,weights = ref.check_lesson(origin,prior)
    start = study["parent"]
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents = {},{}
    for spec,run in zip(lab.schedule(),meta["runs"],strict=True):
        arm,part,j,first,second = spec
        save = f"tests/states/{arm}-{part}.nvm"
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (j*17,arm,part,"successor",17,"course.nvm",start["sha256"],save,lab.START,[]),"checkpoint history")
        end = old.state(root,save,run["after"],lab.START+32*17,run["pending"])
        batch = rows[j*17:(j+1)*17]
        last,peak = old.verify_run(folder,run,start,end,batch,events,last,peak,spec,typing=lab.typing)
        old.check_field(root,run,batch,True)
        source = next(r["i"] for r in original if r["slot"]==0 and r["task"]==first)
        check_sequence(folder,grid,batch,original[source:source+9],layer,model,
                       learned,counts,saved,header(root/save),links,weights)
        currents[save] = old.trace(root,run,start,end,batch,True)
        endpoints[save] = end
        print("checked",j,first,second,flush=True)
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                                  for g in rows if g["slot"] in (0,9)],task_count=34)
    groups = {arm:old.report(folder,[r for r in rows if r["arm"]==arm],refs,"keep") for arm in lab.TEST}
    paired = crossed(groups)
    out = dict(protocol="H234",matched_h231=9*16,paired=paired,contrasts=contrasts(folder,rows),
               currents=currents,role="tests",temporal=ref.evidence(rows),
               manifest_sha256=journal.fingerprint(folder/"meta.json"),source=journal.fingerprint(Path(__file__)),
               checks={m.__name__:journal.fingerprint(Path(m.__file__)) for m in (old,ref,old.follow_lines)},
               line_check=journal.fingerprint(Path(old.follow_lines.__file__)),reference=journal.fingerprint(origin/"tests/audit.json"),
               endpoints=endpoints,peak_acquisition=peak,camera=camera,historical_setup=setup,screens=screens,
               arms=groups,demo_line_hashes=[sorted(v) for v in refs],windows=len(rows),trials=16,
               primary=sum(v["primary"] for v in groups.values()),both=paired["both"],replayed=False)
    if not quick:
        out["peak"] = k.replay(root,"tests",study,meta,rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)
    print("verified",len(rows),out["both"],"/",out["trials"],flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.quick)
