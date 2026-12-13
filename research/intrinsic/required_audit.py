"""H242. Rebuild the mandatory field sets and verify both live continuations.

Run with OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.required_audit "$INTR/H242".
Only a full native replay produces tests/audit.json.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import anticipation_study, folder_audit as base, folder_build, folder_lines
from . import follow_audit as old, located_trace as spatial, required_study as lab
from . import successor_audit as ref, terminal_audit as k
from .field_audit import Persistent
from .hundred_audit import exact
from .sequence_origin import archive, raster

REST = len(k.PORTS)


def codes(fields):
    """Pool the current raster independently of any projected field history."""
    return frozenset(code for _,code in spatial.pool(fields))


def measure(shared, counts, active, raw):
    """All 30 comparisons precede this step's update, including inactive outputs."""
    return dict(fired=raw["prediction"]["fired"], quiet=raw["quiet"]["fired"][0],
                sizes=[len(row) for row in shared], counts=counts.copy(),
                missing=[len(row-active) for row in shared])


def gate(raw, observation):
    """Intersect the old candidate set with eligible outputs. Never create a candidate."""
    keep = {i for i,(n,missing) in enumerate(zip(observation["counts"], observation["missing"],
                                                 strict=True)) if n == 2 and missing == 0}
    fired = [i for i in observation["fired"] if i in keep]
    stop = observation["quiet"] and REST in keep
    prediction = dict(raw["prediction"], fired=fired, relay=fired)
    quiet = dict(raw["quiet"], fired=[stop,raw["quiet"]["fired"][1]], connected=raw["connected"] and stop)
    return dict(raw, prediction=prediction, quiet=quiet)


def read(source, gray, fields, net, connected, shared, counts):
    """Compare raw responses, the complete gate record and the transmitted values."""
    raw = source.predict(gray, connected)
    raw["prediction"].update(optical=net["prediction"]["optical"], changes=[0]*4)
    observed = measure(shared, counts, codes(fields), raw)
    require(net["required"] == observed, "unfiltered projection or mandatory field counts")
    gated = gate(raw, observed)
    require(net["source"] == gated, "gated projection or source connection")
    fired = gated["prediction"]["fired"]
    removed = sorted(set(observed["fired"])-set(fired))
    suppression = observed["quiet"] and not gated["quiet"]["fired"][0]
    return fired if connected else [], gated["quiet"]["connected"], removed, suppression


def lesson(root, header):
    """Accumulate each intersection directly from the preceding H239 training frame."""
    course = root.parent/"H239"
    original = k.h.lines(course/"course.jsonl")
    meta = k.read(root/"course.json")
    rows = old.history.checked_lines(root/"course.jsonl", meta["trace"])
    require(meta["protocol"] == "H242" and meta["reference"] == journal.fingerprint(course/"course.json")
            and len(rows) == len(original) == meta["samples"] == 48, "lesson coverage")
    shared = [frozenset() for _ in range(REST+1)]
    counts = [0]*(REST+1)
    previous = None
    for r,prior in zip(rows,original,strict=True):
        i = r["i"]
        net = r["net"]
        require(all(r[f] == prior[f] for f in ("i","image","sensor","t"))
                and exact({key:v for key,v in net.items() if key != "required"}, prior["net"]),
                f"divergence from original lesson at {i}")
        active = codes(spatial.fields(raster(course/"train", prior)))
        require(net["required"] == measure(shared, counts, active, prior["net"]["source"]),
                f"pre-update gate record at {i}")
        if previous is not None:
            outputs = set(prior["net"]["source"]["prediction"]["optical"])
            if not prior["net"]["local"]["active"]:
                outputs.add(REST)
            for j in outputs:
                # Saturated counters still allow a later example to remove a field.
                shared[j] = shared[j] & previous if counts[j] else previous
                counts[j] = min(2,counts[j]+1)
        previous = active
    require(header == dict(shared=[sorted(s) for s in shared],counts=counts)
            and meta["shared"] == list(map(len,shared)), "mandatory fields at restart")


def validate_batch(root, run, start, end, rows, initial):
    grid,layer,model,learned,quiet,saved,weights = initial
    old.check_field(root, run, rows, True)
    source = folder_build.Source(saved["source"])
    shared = [frozenset(row) for row in saved["required"]["shared"]]
    counts = saved["required"]["counts"]
    connected = run["arm"] == "joined"
    trace = Persistent(grid)
    trace.trace.quiet = saved["traces"]["quiet"]
    require(trace.snapshot() == saved["traces"], "unexpected initial trace")
    sustained = saved["successor"]["sustained"]
    evidence = []
    for r in rows:
        gray = raster(root/"tests", r)
        fields = spatial.fields(gray)
        net, copied = r["net"], bool(r["executed"])
        projected, step = trace.advance(fields, bool(net["local"]["active"]), copied)
        require(step == net["trace"], f"field trace at {r['i']}")
        extra,stop,removed,suppressed = read(source,gray,fields,net,connected,shared,counts)
        sustained, contribution = base.read(net,spatial.pool(projected),layer,model,learned,quiet,
                                            weights,sustained,copied,extra,stop)
        trace.trace.quiet = net["quiet"]["connected"]
        evidence.append(dict(i=r["i"], removed=removed, removed_quiet=suppressed,
                             fired=net["source"]["prediction"]["fired"],
                             quiet=net["source"]["quiet"]["fired"][0], **contribution))
    header = anticipation_study.header(root/run["save"])
    require(all(header[key] == saved[key] for key in ("prediction","source","required"))
            and header["traces"] == trace.snapshot()
            and header["successor"] == dict(saved["successor"],sustained=sustained),
            "changed contacts or incorrect final traces")
    return old.trace(root,run,start,end,rows,True), evidence


def compare(left, right, names):
    """Verify each common history up to the first changed relay, inhibition or input."""
    def upstream(net):
        # A disconnected source can issue different predictions without affecting the network.
        return {k:v for k,v in net.items() if k not in ("required","source")}
    require(len(left) == len(right) == 17*len(names), "comparison coverage")
    pairs = base.paired(left+right, names)
    for part,pair in enumerate(pairs):
        prefix = pair["matched_prefix"]
        drive = pair["first_drive"]
        for j in range(prefix if drive is None else drive):
            a,b = (rows[17*part+j]["net"] for rows in (left,right))
            require(exact(upstream(a),upstream(b)), "neural change before first changed input")
    return pairs


def historical(root, groups, names):
    prior = root.parent/"H240"
    _,audit,rows = archive(prior, "tests")
    require(audit["windows"] == len(rows) == 272 and
            all([t["name"] for t in audit["arms"][arm]["trials"]] == list(names) for arm in groups),
            "historical pairing")
    comparisons = {arm:compare([r for r in rows if r["arm"] == arm],group,names)
                   for arm,group in groups.items()}
    return dict(audit=journal.fingerprint(prior/"tests/audit.json"),arms=comparisons)


def batches(root, meta, study, rows, specs, initial):
    folder,start = root/"tests",study["parent"]
    last,peak = meta["clock"],0
    events = base.PreparationEvents(folder,last,lab.NAMES*2)
    endpoints,currents,jobs = {},{},{}
    evidence = []
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("spawn")) as pool:
        for spec,run in zip(specs,meta["runs"],strict=True):
            arm,part,j,_,_ = spec
            save = f"tests/states/{arm}-{part}.nvm"
            require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                     run["before"],run["save"],run["tick"],run["previous"]) ==
                    (j*17,arm,part,arm,17,"course.nvm",start["sha256"],save,lab.START,[]),"checkpoint history")
            end = old.state(root,save,run["after"],lab.START+32*17,run["pending"])
            batch = rows[j*17:(j+1)*17]
            last,peak = old.verify_run(folder,run,start,end,batch,events,last,peak,spec,typing=lab.typing)
            jobs[save] = pool.submit(validate_batch,root,run,start,end,batch,initial)
            endpoints[save] = end
        for save,job in jobs.items():
            currents[save],changes = job.result()
            evidence.extend(changes)
            print("checked",save,flush=True)
    events.finish()
    require(set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    return dict(endpoints=endpoints,peak_acquisition=peak,currents=currents,source_evidence=evidence)


def audit(root, quick=False):
    folder,course = root/"tests",root.parent/"H239"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,setup,refs = lab.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"]) == ("H242","tests",iso)
            and sorted(meta["devices"]) == k.DEVICES and iso == study["iso"]
            and meta["setup"] == study["setup"] == journal.fingerprint(course/"setup/meta.json")
            and study["reference"] == journal.fingerprint(course/"study.json")
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["sources"] == lab.sources() and meta["course"] == study["course"]
            and k.read(course/"setup/meta.json")["completed"] <= meta["created"] <= meta["completed"]
            and meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")}, "recording provenance")
    rows = old.history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    specs = list(lab.schedule())
    require(lab.NAMES == ("Carch","Ablue","Bbell","Dblue","Aarch","Cblue","Dbell","Bblue")
            and lab.TEST == ("frozen","joined") and lab.START == 32304
            and specs == [(arm,i,8*j+i,8,34) for j,arm in enumerate(lab.TEST) for i in range(8)]
            and len(rows) == 272 and len(meta["runs"]) == 16,
            "schedule or coverage")
    initial = base.initial(root, study)
    saved = initial[5]
    saved["required"] = anticipation_study.header(root/"course.nvm")["required"]
    lesson(root, saved["required"])
    print("checked lesson",flush=True)
    checked = batches(root,meta,study,rows,specs,initial)
    screens = k.images(folder, rows, bands)
    require(screens["matching_task_band"] == len(rows), "assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                                  for g in rows if g["slot"] in (0,9)],task_count=42)
    split = {arm:[r for r in rows if r["arm"] == arm] for arm in lab.TEST}
    groups = {arm:base.report(folder,group,refs,lab.NAMES) for arm,group in split.items()}
    for group in groups.values():
        for label,trained in (("seen",True),("new",False)):
            group["by_group"][label]["previous"] = sum(t["previous"]["primary"] for t in
                                                       group["trials"] if t["trained"] == trained)
    temporal = ref.evidence(rows)
    for event in temporal:
        event["additional"] = (event["fresh"] or event["held"]) and not event["image"]
    modules = (base,old,ref,folder_build,folder_lines,base.folder_desk,old.follow_lines,folder_lines.need_score)
    out = dict(protocol="H242",role="tests",windows=len(rows),trials=len(specs),arms=groups,**checked,
               comparisons=compare(split["frozen"],split["joined"],lab.NAMES),temporal=temporal,
               historical=historical(root,split,lab.NAMES),manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),
               checks={m.__name__:journal.fingerprint(Path(m.__file__)) for m in modules},
               line_check=journal.fingerprint(Path(folder_lines.__file__)),reference=study["reference"],
               camera=camera,historical_setup=setup,screens=screens,
               primary=sum(v["primary"] for v in groups.values()),both=sum(v["both"] for v in groups.values()),
               replayed=False)
    if not quick:
        out["peak"] = k.replay(root,"tests",study,meta,rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"), out)
    print("verified",len(rows),out["both"],"/",out["trials"],flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.quick)
