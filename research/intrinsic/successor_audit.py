"""H231. Verify optical learning, every propagated signal, the guest and paired history."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import successor_study as lab, follow_audit as old, located_trace as spatial, terminal_audit as k
from . import optical_successor as optical, effect_range, anticipation_study, quiet_study
from .field_audit import Persistent
from .hundred_audit import exact
from .sequence_origin import raster, archive


def check_lesson(root,prior):
    _,_,frames,_ = optical.course(prior)
    weights = optical.learn(frames,1)
    records = k.h.lines(root/"course.jsonl")
    earlier = k.h.lines(prior/"course.jsonl")
    for a,b in zip(records,earlier,strict=True):
        require((a["sensor"],a["i"])==(b["sensor"],b["i"]) and
                exact({f:v for f,v in a["net"].items() if f not in ("trace","successor")},b["net"]),
                "course differs from H220")
    learned = lab.build.lesson([r["net"] for r in records])
    head = anticipation_study.header(root/"course.nvm")
    saved = head.pop("successor")
    require(saved==learned and not saved["sustained"] and
            {(i,j):n for i,row in enumerate(saved["weights"]) for j,n in enumerate(row) if n}==weights
            and head.pop("traces")==dict(quiet=False,marks={})
            and head==anticipation_study.header(prior/"course.nvm"),"stored course contacts")
    return saved,weights


def successor(weights,detected,previous,active,copied):
    next_cells = optical.predict(weights,detected)
    fresh = optical.QUIET in next_cells
    held = previous and not active and not copied
    return dict(fired=[i for i in next_cells if i!=optical.QUIET],quiet=fresh,held=held,
                changes=0,confirmed=sum(v==2 for v in weights.values()))


def read(net,inputs,layer,model,learned,counts,weights,previous,copy):
    signals = net["local"]["active"]
    detected = effect_range.response(model.on,signals,"dual")
    extra = successor(weights,detected,previous,bool(signals),copy)
    require(net["successor"]==extra,"successor projection")
    pred = anticipation_study.predict(layer,inputs,"tolerant",net["local"]["fired"])
    pred.update(optical=detected,changes=[0]*4,**{f:learned[f] for f in ("afferents","contacts","confirmed")})
    pred["relay"] = sorted(set(pred["relay"]).union(extra["fired"]))
    require(net["prediction"]==pred,"incorrect relay or spatial projection")
    known = [v for v in inputs if layer.seen[v]>=2]
    q = quiet_study.respond(len(known),[sum(c[v]>=2 for v in known) for c in counts],"local",[0]*4)
    q["connected"] |= extra["quiet"] or extra["held"]
    require(net["quiet"]==q,"combined quiet")
    for j,b in enumerate(net["bins"]):
        expected = [int(1<=j<=8 and i in pred["relay"]) for i in range(len(k.PORTS))]
        require(b["relay"]==expected and b["inhibition"]==int(q["connected"]),"relay or inhibition timing")
    return extra["quiet"] or extra["held"]


def verify_sequence(folder,start,batch,baseline,layer,model,learned,counts,saved,end,links,weights):
    local = Persistent(start)
    first,steps,matched = None,[],0
    sustained = False
    for j,(r,b) in enumerate(zip(batch,baseline,strict=True)):
        net = r["net"]
        grid = spatial.fields(raster(folder,r))
        projected,step = local.advance(grid,bool(net["local"]["active"]),bool(r["executed"]))
        require(step==net["trace"],"trace mismatch at "+str(r["i"]))
        sustained = read(net,spatial.pool(projected),layer,model,learned,counts,weights,
                         sustained,bool(r["executed"]))
        local.trace.quiet = net["quiet"]["connected"]
        steps.append(step)
        if first is None:
            require(all(r[f]==b[f] for f in ("trial","slot","task","image","sensor","executed","arm")),
                    "different input before first change")
            same = exact({f:v for f,v in net.items() if f!="successor"},b["net"])
            if same and matched==j:
                matched+=1
            if r["sent"]!=b["sent"]:
                first = j
    require(end["prediction"]==saved and end["traces"]==local.snapshot()
            and end["successor"]==dict(links,sustained=sustained),"stored projection")
    return dict(first_change=first,steps=steps,matched=matched)


def evidence(rows):
    own = [r for r in rows if r["stage"]=="second"]
    result = []
    for r in own:
        n = r["net"]
        s = n["successor"]
        earlier = set(n["prediction"]["fired"])|set(n["local"]["fired"])
        result.append(dict(i=r["i"],new=sorted(set(s["fired"])-earlier),
                           concurrent=sorted(set(s["fired"])&earlier),
                           fresh=s["quiet"],held=s["held"],image=n["quiet"]["fired"][0],
                           additional=n["quiet"]["connected"] and not n["quiet"]["fired"][0]))
    return result


def audit(root,quick):
    folder,prior,origin = root/"tests",root.parent/"H220",root.parent/"H227"
    study = lab.build.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,setup = lab.lab.setup(root.parent/"H223")
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H231","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==study["setup"]
            and iso==study["iso"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==lab.sources() and meta["course"]==study["course"]
            and k.read(origin/"tests/meta.json")["completed"]<=meta["created"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = old.history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==136 and len(meta["runs"])==8,"coverage")
    _,baseline,original = archive(origin,"tests")
    require(baseline["matched_h223"]==72 and baseline["windows"]==136 and
            k.read(origin/"study.json")["parent"]==study["baseline"], "origin")
    refs = [set(line) for line in baseline["demo_line_hashes"]]
    learned = lab.lab.old.course(prior)
    layer = old.ref.course_state(prior,learned)
    counts = lab.lab.old.check_quiet(prior,[r["net"] for r in k.h.lines(prior/"course.jsonl")])
    model,gray,_ = old.live_contacts.history(root/"course.nvm",lab.START)
    grid = spatial.fields(gray)
    header = lab.lab.old.old.header
    saved = header(root/"course.nvm")["prediction"]
    links,weights = check_lesson(root,prior)
    start = study["parent"]
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents,comparison = {},{},[]
    for spec,run in zip(lab.schedule(),meta["runs"],strict=True):
        arm,part,j,first,second = spec
        save = f"tests/states/{arm}-{part}.nvm"
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (j*17,arm,part,"successor",17,"course.nvm",start["sha256"],save,lab.START,[]),"checkpoint history")
        end = old.state(root,save,run["after"],lab.START+32*17,run["pending"])
        batch = rows[j*17:(j+1)*17]
        last,peak = old.verify_run(folder,run,start,end,batch,events,last,peak,spec)
        old.check_field(root,run,batch,True)
        comparison.append(verify_sequence(folder,grid,batch,original[j*17:(j+1)*17],layer,model,
                                           learned,counts,saved,header(root/save),links,weights))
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
    out = dict(protocol="H231",matched_h227=sum(c["matched"] for c in comparison),
               comparison=comparison,currents=currents,role="tests",temporal=evidence(rows),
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
