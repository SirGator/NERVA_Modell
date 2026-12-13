"""H227. Reconstruct the spatial projection, checkpoint, guest actions and matched history."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import field_study as lab, follow_audit as old, located_trace as spatial, terminal_audit as k
from .hundred_audit import exact
from .sequence_origin import raster, archive


class Persistent:
    """Dense independent array reference for the native sparse map."""
    def __init__(self,prior):
        self.trace = spatial.Located()
        self.trace.transition(prior,False,False)
        self.on = np.zeros_like(prior,dtype=bool)

    def advance(self,grid,optical,copy):
        self.on &= grid==self.trace.last
        _,step = self.trace.transition(grid,optical,copy)
        surprise = step.pop("unexpected")
        if surprise:
            self.on |= self.trace.count==2
        require(np.all(self.trace.count[self.on]==2),"release without confirmation")
        step.pop("projected")
        step.update(surprise=surprise,active=int(self.on.sum()))
        return np.where(self.on,self.trace.original,grid),step

    def snapshot(self):
        ix = np.flatnonzero(self.trace.count>=0)
        return dict(quiet=self.trace.quiet,marks={str(i):[int(self.trace.original.flat[i]),
                    int(self.trace.count.flat[i]),bool(self.on.flat[i])] for i in ix})


def compare(row,baseline,check_net):
    require(all(row[k]==baseline[k] for k in ("trial","slot","task","image","sensor","executed","arm")),
            "different H223 prefix")
    if check_net:
        actual = {k:v for k,v in row["net"].items() if k!="trace"}
        require(exact(actual,baseline["net"]) and row["sent"]==baseline["sent"]
                and row["after"]==baseline["after"],"changed first task")


def verify_sequence(folder,start,batch,baseline,layer,model,learned,counts,saved,end):
    local = Persistent(start)
    first,steps = None,[]
    for j,r in enumerate(batch):
        net = r["net"]
        if j<=9:
            compare(r,baseline[j],j<9)
        grid = spatial.fields(raster(folder,r))
        projected,step = local.advance(grid,bool(net["local"]["active"]),bool(r["executed"]))
        require(step==net["trace"],"trace mismatch at "+str(r["i"]))
        inputs = spatial.pool(projected)
        old.ref.check_prediction(net,inputs,"tolerant",layer,model.on,learned)
        old.quiet.verify_quiet(net,inputs,"local",layer.seen,counts)
        local.trace.quiet = net["quiet"]["connected"]
        steps.append(step)
        if first is None:
            compare(r,baseline[j],False)
            if r["sent"]!=baseline[j]["sent"]:
                first = j
    require(end["prediction"]==saved and end["traces"]==local.snapshot(),"stored projection")
    return dict(first_change=first,steps=steps)


def audit(root,quick):
    folder,prior,origin = root/"tests",root.parent/"H220",root.parent/"H223"
    study = lab.build.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,setup = lab.lab.setup(origin)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H227","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==study["setup"]
            and iso==study["iso"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==lab.sources() and meta["course"]==study["course"]
            and k.read(origin/"tests/meta.json")["completed"]<=meta["created"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = old.history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==136 and len(meta["runs"])==8,"coverage")
    _,baseline,original = archive(origin,"tests")
    require(baseline["matched_h220"]==144 and baseline["windows"]==272 and
            k.read(origin/"study.json")["parent"]==study["parent"], "origin")
    refs = [set(line) for line in baseline["demo_line_hashes"]]
    learned = lab.lab.old.course(prior)
    layer = old.ref.course_state(prior,learned)
    counts = lab.lab.old.check_quiet(prior,[r["net"] for r in k.h.lines(prior/"course.jsonl")])
    model,gray,_ = old.live_contacts.history(root/"course.nvm",lab.START)
    grid = spatial.fields(gray)
    header = lab.lab.old.old.header
    saved = header(root/"course.nvm")["prediction"]
    start = study["parent"]
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents,comparison = {},{},[]
    for spec,run in zip(lab.schedule(),meta["runs"],strict=True):
        arm,part,j,first,second = spec
        save = f"tests/states/{arm}-{part}.nvm"
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (j*17,arm,part,"field",17,"course.nvm",start["sha256"],save,lab.START,[]),"checkpoint history")
        end = old.state(root,save,run["after"],lab.START+32*17,run["pending"])
        batch = rows[j*17:(j+1)*17]
        last,peak = old.verify_run(folder,run,start,end,batch,events,last,peak,spec)
        old.check_field(root,run,batch,True)
        comparison.append(verify_sequence(folder,grid,batch,original[j*17:(j+1)*17],layer,model,
                                           learned,counts,saved,header(root/save)))
        currents[save] = old.trace(root,run,start,end,batch,True)
        endpoints[save] = end
        print("checked",j,first,second,flush=True)
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                                  for g in rows if g["slot"] in (0,9)])
    group = old.report(folder,rows,refs,"keep")
    out = dict(protocol="H227",matched_h223=72,comparison=comparison,currents=currents,role="tests",
               manifest_sha256=journal.fingerprint(folder/"meta.json"),source=journal.fingerprint(Path(__file__)),
               line_check=journal.fingerprint(Path(old.follow_lines.__file__)),reference=journal.fingerprint(origin/"tests/audit.json"),
               endpoints=endpoints,peak_acquisition=peak,camera=camera,historical_setup=setup,screens=screens,
               arms={"keep":group},demo_line_hashes=[sorted(v) for v in refs],windows=len(rows),trials=8,
               primary=group["primary"],both=group["both"],replayed=False)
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
