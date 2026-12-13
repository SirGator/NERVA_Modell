"""H240. Audit fresh Thunar preparation, frozen source contacts and both live arms.

Run with OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.folder_audit "$INTR/H240".
Only the full audit replays the native observer and writes tests/audit.json.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import anticipation_study, effect_range, folder_build, folder_desk, folder_lines, folder_study as lab
from . import follow_audit as old, located_trace as spatial, quiet_study
from . import successor_audit as ref, terminal_audit as k
from .field_audit import Persistent
from .sequence_origin import raster


class PreparationEvents(k.Events):
    """Check all external setup taps before the preview, separately from neural actions."""
    def __init__(self, folder, clock, names):
        super().__init__(folder, clock)
        self.names = names
        self.ready = None

    def event(self, tag, values, start, end, origin="extern"):
        if tag == "handover" and values[1] == 0:
            require(self.ready is not None, "missing folder preparation")
            start = max(start, self.ready)
            self.ready = None
        super().event(tag, values, start, end, origin)
        if tag == "restore":
            require(self.ready is None, "overlapping folder preparations")
            earliest = self.last + 550_000
            for keys, pause in folder_desk.prepare_keys(self.names[values[0]]):
                self.tap(keys, earliest, end)
                earliest = self.last + round(pause * 1_000_000)
            self.ready = earliest

    def finish(self):
        require(self.ready is None, "incomplete folder preparation")
        super().finish()


def read(net, inputs, layer, model, learned, counts, weights, previous, copy, extra, stop):
    """Reconstruct H231 first, then combine the raw source at the final two gates."""
    signals = net["local"]["active"]
    detected = effect_range.response(model.on, signals, "dual")
    temporal = ref.successor(weights, detected, previous, bool(signals), copy)
    require(net["successor"] == temporal, "successor prediction")
    sustained = temporal["quiet"] or temporal["held"]
    pred = anticipation_study.predict(layer, inputs, "tolerant", net["local"]["fired"])
    pred.update(optical=detected, changes=[0]*4,
                **{f:learned[f] for f in ("afferents", "contacts", "confirmed")})
    before = set(pred["relay"]).union(temporal["fired"])
    pred["relay"] = sorted(before.union(extra))
    require(net["prediction"] == pred, "spatial prediction or combined relay")
    known = [v for v in inputs if layer.seen[v] >= 2]
    q = quiet_study.respond(len(known), [sum(c[v] >= 2 for v in known) for c in counts], "local", [0]*4)
    base = q["connected"] or sustained
    q["connected"] = base or stop
    require(net["quiet"] == q, "combined inhibition")
    for j,b in enumerate(net["bins"]):
        expected = [int(1 <= j <= 8 and i in pred["relay"]) for i in range(len(k.PORTS))]
        require(b["relay"] == expected and b["inhibition"] == int(q["connected"]),
                "relay or inhibition timing")
    return sustained, dict(new=sorted(set(extra)-before), concurrent=sorted(set(extra)&before),
                           prior_inhibition=base, extra_inhibition=stop and not base)


def validate_batch(root, run, start, end, rows, shared):
    grid,layer,model,learned,counts,saved,weights = shared
    old.check_field(root, run, rows, True)
    source = folder_build.Source(saved["source"])
    connected = run["arm"] == "joined"
    trace = Persistent(grid)
    trace.trace.quiet = saved["traces"]["quiet"]
    require(trace.snapshot() == saved["traces"], "unexpected initial trace")
    sustained = saved["successor"]["sustained"]
    evidence = []
    for r in rows:
        net = r["net"]
        gray = raster(root/"tests", r)
        copied = bool(r["executed"])
        projected, step = trace.advance(spatial.fields(gray), bool(net["local"]["active"]), copied)
        require(step == net["trace"], f"field trace at {r['i']}")
        extra, stop = source.read(gray, net, connected)
        require(net["source"]["connected"] is connected and (connected or not (extra or stop)),
                "inactive source reached a motor input")
        sustained, contribution = read(net, spatial.pool(projected), layer, model, learned, counts,
                                       weights, sustained, copied, extra, stop)
        trace.trace.quiet = net["quiet"]["connected"]
        evidence.append(dict(i=r["i"], **contribution))
    header = anticipation_study.header(root/run["save"])
    require(header["traces"] == trace.snapshot() and header["prediction"] == saved["prediction"]
            and header["source"] == saved["source"]
            and header["successor"] == dict(saved["successor"], sustained=sustained),
            "stored projections, contacts or final quiet history")
    return old.trace(root, run, start, end, rows, True), evidence


def report(folder, rows, refs, names):
    trials, own = [], []
    for part,name in enumerate(names):
        sequence = rows[17*part:17*(part+1)]
        turns = sequence[9:]
        own.extend(turns)
        score = folder_lines.evaluate(folder, sequence, refs, name)
        require(score["episode"] == part and score["previous"]["verified_start"],
                "unverified initial prompt")
        score.update(trained=name[1:] != "blue",
                     changed=old.differences(folder, sequence[8], turns[0]),
                     quiet=[r["net"]["quiet"]["connected"] for r in turns],
                     predictions=[[k.PORTS[p] for p in r["net"]["prediction"]["fired"]] for r in turns],
                     source_predictions=[[k.PORTS[p] for p in r["net"]["source"]["prediction"]["fired"]]
                                         for r in turns],
                     motor=[sum(r["net"]["motor"]) for r in turns])
        trials.append(score)
    totals = {key:sum(t[key] for t in trials) for key in
              ("primary","both","first","first_free","exact","answer_exact","answer_visible",
               "verified_start","backspaces","enters","pauses","silent","submitted_answer","wrong_answer")}
    by_group = {}
    for key,trained in (("seen",True), ("new",False)):
        subset = [t for t in trials if t["trained"] == trained]
        require(len(subset) == 4 and {t["expected"] for t in subset} == set("abcd"),
                "unbalanced initial letters")
        by_group[key] = dict(trials=len(subset), **{field:sum(t[field] for t in subset)
                              for field in ("primary","first","first_free","exact","verified_start")})
    return dict(trials=trials, all_windows=old.stats(rows), own=old.stats(own), by_group=by_group,
                previous=sum(t["previous"]["primary"] for t in trials),
                inhibited=sum(sum(t["quiet"]) for t in trials),
                relay=sum(sum(b["relay"]) for r in own for b in r["net"]["bins"]), **totals)


def paired(rows, names):
    """Do not attribute divergent actions to the intervention after different sensor histories."""
    result = []
    for part,name in enumerate(names):
        a,b = (rows[17*i:17*(i+1)] for i in (part,part+len(names)))
        first_sensor = first_choice = first_drive = None
        matched = 0
        for j,(x,y) in enumerate(zip(a,b,strict=True)):
            require(x["slot"] == y["slot"] == j and x["task"] == y["task"], "unpaired tasks")
            if x["sensor"] != y["sensor"] and first_sensor is None:
                first_sensor = j
            if first_choice is None:
                require(x["executed"] == y["executed"], "copy differs before first action change")
                if first_sensor is None:
                    matched += 1
                    net = [r["net"] for r in (x,y)]
                    outputs = [(n["prediction"]["relay"],n["quiet"]["connected"]) for n in net]
                    if outputs[0] != outputs[1] and first_drive is None:
                        first_drive = j
                if x["sent"] != y["sent"]:
                    first_choice = j
                    require(first_sensor is not None or first_drive is not None, "choice without input change")
        result.append(dict(name=name, first_sensor=first_sensor, first_choice=first_choice,
                           first_drive=first_drive, matched_prefix=matched,
                           comparable=matched == (17 if first_choice is None else first_choice+1)))
    return result


def lesson(course, saved, layer, learned, counts, weights):
    """Rebuild the H239 source from the two passes, including quiet frames."""
    data = k.read(course/"course.json")
    rows = old.history.checked_lines(course/"course.jsonl", data["trace"])
    entries = k.read(course/"setup/meta.json")["entries"]
    require(len(rows) == data["samples"] == 48 and
            [e["name"] for e in entries[:8]] == [a+b for b in ("arch","bell") for a in "ABCD"],
            "training coverage")
    source = folder_build.Source()
    field = old.live_contacts.LivePathway()
    field.model, field.last, field.spikes = old.live_contacts.history(course/"start.nvm", folder_build.START)
    trace = Persistent(spatial.fields(field.last))
    sustained = False
    for i,r in enumerate(rows):
        entry = entries[(i//3)%8]
        stage = ("question","answer","quiet")[i%3]
        require((r["image"],r["t"]) == (entry[stage],entry[stage+"_at"]) and
                k.pixels(course/"train",r["sensor"]) == k.pixels(course/"setup",r["image"]).translate(k.ATTENUATE),
                "training frame")
        gray = raster(course/"train", r)
        expected = field.sample(gray, [], learn=False)
        net = r["net"]
        projected, step = trace.advance(spatial.fields(gray), bool(expected["active"]), False)
        require(net["local"] == dict(expected,coupled=True) and net["trace"] == step,
                f"training field at {i}")
        sustained, _ = read(net, spatial.pool(projected), layer, field.model, learned, counts,
                            weights, sustained, False, [], False)
        trace.trace.quiet = net["quiet"]["connected"]
        require(net["source"] == source.predict(gray, False, net), f"training projection at {i}")
    old.live_contacts.check_state(course/"course.nvm", lab.START, field)
    require(saved["source"] == source.snapshot() and saved["traces"] == trace.snapshot()
            and saved["successor"]["sustained"] == sustained, "stored H239 projection differs from teaching")


def initial(root, study):
    prior,origin,course = (root.parent/x for x in ("H220","H231","H239"))
    start = study["parent"]
    require(lab.START == 32304 and start == old.state(root,"course.nvm",start["sha256"],lab.START,[]),
            "initial state")
    learned = quiet_study.course(prior)
    layer = old.ref.course_state(prior, learned)
    counts = quiet_study.check_quiet(prior, [r["net"] for r in k.h.lines(prior/"course.jsonl")])
    model,gray,_ = old.live_contacts.history(root/"course.nvm", lab.START)
    header = anticipation_study.header(root/"course.nvm")
    saved = {key:header[key] for key in ("traces","prediction","successor","source")}
    links,weights = ref.check_lesson(origin, prior)
    require(journal.fingerprint(course/"start.nvm") == journal.fingerprint(origin/"course.nvm")
            and saved["prediction"] == anticipation_study.header(origin/"course.nvm")["prediction"]
            and saved["successor"] == dict(links,sustained=saved["successor"]["sustained"]),
            "changed pre-existing projections")
    lesson(course, saved, layer, learned, counts, weights)
    return spatial.fields(gray),layer,model,learned,counts,saved,weights


def audit(root, quick=False):
    folder,course = root/"tests",root.parent/"H239"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,setup,refs = lab.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"]) == ("H240","tests",iso)
            and sorted(meta["devices"]) == k.DEVICES and iso == study["iso"]
            and meta["setup"] == study["setup"] == journal.fingerprint(course/"setup/meta.json")
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["sources"] == lab.sources() and meta["course"] == study["course"]
            and k.read(course/"setup/meta.json")["completed"] <= meta["created"] <= meta["completed"]
            and meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")}, "recording provenance")
    rows = old.history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    specs = list(lab.schedule())
    require(lab.NAMES == ("Carch","Ablue","Bbell","Dblue","Aarch","Cblue","Dbell","Bblue")
            and lab.TEST == ("frozen","joined")
            and specs == [(arm,i,8*j+i,8,34) for j,arm in enumerate(lab.TEST) for i in range(8)]
            and len(rows) == 272 and len(meta["runs"]) == 16, "schedule or coverage")
    shared = initial(root, study)
    start = study["parent"]
    last,peak = meta["clock"],0
    events = PreparationEvents(folder, last, lab.NAMES*2)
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
            jobs[save] = pool.submit(validate_batch,root,run,start,end,batch,shared)
            endpoints[save] = end
        for save,job in jobs.items():
            currents[save],changes = job.result()
            evidence.extend(changes)
            print("checked",save,flush=True)
    events.finish()
    require(set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder, rows, bands)
    require(screens["matching_task_band"] == len(rows), "assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                                  for g in rows if g["slot"] in (0,9)],task_count=42)
    groups = {arm:report(folder,[r for r in rows if r["arm"] == arm],refs,lab.NAMES) for arm in lab.TEST}
    temporal = ref.evidence(rows)
    for event in temporal:
        # A simultaneous source signal alone does not count as a temporal contribution.
        event["additional"] = (event["fresh"] or event["held"]) and not event["image"]
    modules = (old,ref,folder_build,folder_lines,folder_desk,old.follow_lines,folder_lines.need_score)
    out = dict(protocol="H240",role="tests",windows=len(rows),trials=len(specs),arms=groups,
               comparisons=paired(rows,lab.NAMES),source_evidence=evidence,temporal=temporal,currents=currents,
               manifest_sha256=journal.fingerprint(folder/"meta.json"),source=journal.fingerprint(Path(__file__)),
               checks={m.__name__:journal.fingerprint(Path(m.__file__)) for m in modules},
               line_check=journal.fingerprint(Path(folder_lines.__file__)),reference=study["reference"],
               endpoints=endpoints,peak_acquisition=peak,camera=camera,historical_setup=setup,screens=screens,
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
