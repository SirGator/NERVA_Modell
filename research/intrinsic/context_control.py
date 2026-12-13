"""H263. Three authenticated observers compared only on shared guest histories."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import edge_control as edge, shift_control as control
from .anticipation_study import header
from .audit import require
from .hundred import budget, process
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import archive
from .terminal_audit import N, PORTS, TICKS

REFERENCE = {"H255":"three", "H257":"three", "H261":"joined", "H262":"joined"}
PROGRAMS = {"three":("H254","joined"), "bare":("H260","bare"), "joined":("H260","joined")}
PAIRS = (("three","bare"), ("bare","joined"), ("three","joined"))
GROUPS = [3240,38,371,27]
NAMES = (("Brnx","Ymint"), ("Brny","Xmint"), ("Brinaax","Ymint"), ("Brinaay","Xmint"),
         ("Brinaxy","Ymint"), ("Brinayx","Ymint"), ("Brinaxy","Xmint"), ("Brinayx","Xmint"))
digest = journal.fingerprint


def design(tag):
    if tag == "H255":
        return [(control.PAIRS[i], task, canonical, spaces)
                for i, task, canonical, spaces in control.design(tag)]
    if tag in ("H257","H261"):
        return [(edge.PAIRS[i//2], q, 38 if q == 43 else 40, 0) for i,q in enumerate(edge.TASKS)]
    require(tag == "H262", "unknown study")
    return [(pair, q, 38 if q == 43 else 40, 0) for i,pair in enumerate(NAMES)
            for q in ((43,44) if i in (0,3,4,7) else (44,43))]


def candidates(name, net, outputs):
    """Check all simultaneous proposals against the learned output weights."""
    d = net["displacement"]
    if name == "three":
        matches = control.displacement(net)
    else:
        width, expanded = (0, GROUPS) if name == "bare" else (2,[6420,92,456,79])
        require(name in ("bare","joined") and (d["gap"], d["radius"], d["groups"],
                d["context"], d["expanded"]) == (32,64,GROUPS,width,expanded), "group geometry")
        matches = d["matches"]
    ids = set()
    for item in matches:
        i = item["unit"]
        require(0 <= i < len(outputs) and i not in ids and len(item["offsets"]) == len(d["groups"])
                and all(group and group == sorted(set(group)) and
                        all(type(k) is int and abs(k) <= 64 for k in group)
                        for group in item["offsets"]), "unknown candidate or offset")
        ids.add(i)
    active = {value for i in ids for value in outputs[i]}
    bind = net["binding"]
    require(bind["hits"] == len(ids) and bind["quiet"] == ("quiet" in active)
            and bind["fired"] == [j for j,k in enumerate(PORTS) if k in active],
            "candidate weights disagree")
    return matches


def geometry(three, bare, joined):
    """Splitting a group relaxes one common shift. Extra neighbours restrict each set."""
    simple = {m["unit"]:m["offsets"] for m in bare}
    merged = {}
    for unit, (text, name, prompt, last) in simple.items():
        common = sorted(set(name).intersection(prompt))
        if common:
            merged[unit] = [text,common,last]
    require(merged == {m["unit"]:m["offsets"] for m in three}, "shared shift mismatch")
    for item in joined:
        i = item["unit"]
        require(i in simple and all(set(x) <= set(y) for x,y in
                zip(item["offsets"], simple[i], strict=True)), "context added a placement")


def collect(batch, query, reference):
    """Restart from an empty copy, then use only keys from this specific replay."""
    pending, trace = [], []
    for slot, r in enumerate(batch):
        require((r["slot"], r["executed"], r["role"], r["sent"]) ==
                (slot, pending, "own" if slot else "preview", r["net"]["keys"] if slot else []),
                "copy, preview or device mismatch")
        net = query(r["sensor"],pending)
        if reference:
            require(exact(net,r["net"]), f"reference changed in window {r['i']}")
        trace.append(net)
        pending = net["keys"] if slot else []
        if pending != r["sent"]:
            break
    require(trace and (not reference or len(trace) == len(batch)), "incomplete reference")
    return trace


def describe(name, batch, trace, outputs):
    records = []
    for j,net in enumerate(trace):
        proposals = candidates(name,net,outputs)
        response, channels = control.routed(net,batch[j]["executed"])
        records.append(dict(response, matches=proposals,
                            times={k:c["spikes"] for k,c in channels.items() if c["spikes"]},
                            counts=net["motor"], sent=net["keys"] if j else []))
    return records


def contrast(a, b, x, y):
    """Inspect through the first different physical choice, including all earlier drives."""
    limit = min(len(a),len(b))
    require(limit and len(a) == len(x) and len(b) == len(y), "missing replay")
    first = dict.fromkeys(("units","proposal","relay","inhibition","drive","spikes","decoder","choice"))
    first_tick = None
    for j in range(limit):
        v,w = x[j],y[j]
        change = {k:v[k] != w[k] for k in ("relay","inhibition","decoder")}
        change["units"] = {m["unit"] for m in v["matches"]} != {m["unit"] for m in w["matches"]}
        change["proposal"] = (v["proposed"],v["quiet"]) != (w["proposed"],w["quiet"])
        change["drive"] = change["relay"] or change["inhibition"]
        change["choice"] = v["sent"] != w["sent"]
        ticks = [tick for tick,(u,z) in enumerate(zip(a[j]["bins"],b[j]["bins"],strict=True))
                 if u["motor"] != z["motor"]]
        change["spikes"] = bool(ticks)
        if first["drive"] is None:
            effective = change["drive"]
            require(exact(control.shared(a[j],upstream=effective),control.shared(b[j],upstream=effective)),
                    "nonidentical history or input before motor intervention")
            require(not effective or change["proposal"], "no proposal changed before new drive")
            require(not ticks or change["inhibition"] or ticks[0] >= 1, "premature motor change")
        if first_tick is None and ticks:
            first_tick = ticks[0]
        for field in first:
            if first[field] is None and change[field]:
                first[field] = j
        if change["choice"]:
            require(j+1 == limit and first["drive"] is not None, "control passed a divergent action")
    return dict(windows=limit, first=first, first_motor_tick=first_tick)


def summaries(trials):
    """Score only common opportunities. Do not silently drop changed or unobserved follow-ups."""
    out = {}
    for left,right in PAIRS:
        key = left+"_"+right
        q = [t for t in trials if t["comparisons"][key]["windows"] >= 10]
        after = [t for t in q if t["comparisons"][key]["windows"] >= 11
                 and t["paths"][left][9]["sent"] == t["paths"][right][9]["sent"] == [t["expected"]]]
        group = dict(question=len(q), followup=len(after),
                     changed=sum(t["comparisons"][key]["first"]["choice"] is not None for t in trials))
        for name in (left,right):
            questions = [(t["paths"][name][9], t["expected"]) for t in q]
            follow = [t["paths"][name][10] for t in after]
            group[name] = dict(only_target=sum(v["proposed"] == [goal] and not v["quiet"] for v,goal in questions),
                               correct=sum(v["sent"] == [goal] for v,goal in questions),
                               competing=sum(bool(v["proposed"]) and v["quiet"] for v in follow),
                               quiet_only=sum(not v["proposed"] and v["quiet"] for v in follow),
                               extra=sum(bool(v["sent"]) for v in follow))
        out[key] = group
    return out


def swaps(trials):
    """Compare the two orders separately for each question and each unchanged last name."""
    by_case = {(tuple(t["pair"]),t["task"]):t for t in trials}
    results = []
    for last in ("Ymint","Xmint"):
        for q in (43,44):
            a,b = (by_case[((first,last),q)] for first in ("Brinaxy","Brinayx"))
            pair = dict(left=a["trial"],right=b["trial"],task=q,last=last,
                        same_start=a["sensors"][0] == b["sensors"][0],
                        targets=[a["expected"],b["expected"]], observers={})
            for name in PROGRAMS:
                left,right = a["paths"][name],b["paths"][name]
                if min(len(left),len(right)) < 10:
                    pair["observers"][name] = None
                    continue
                require([w["sent"] for w in left[:9]] == [w["sent"] for w in right[:9]], "prior keys differ")
                x,y = left[9],right[9]
                pair["observers"][name] = dict(
                    units_equal={m["unit"] for m in x["matches"]} == {m["unit"] for m in y["matches"]},
                    offsets_equal=x["matches"] == y["matches"],
                    signals_equal=(x["proposed"],x["quiet"]) == (y["proposed"],y["quiet"]),
                    drive_equal=(x["relay"],x["inhibition"]) == (y["relay"],y["inhibition"]),
                    times_equal=x["times"] == y["times"], keys=[x["sent"],y["sent"]])
            results.append(pair)
    return results

def execute(name, model, batch, tmp, folder, reference, peak):
    """No next image is supplied to a control after a divergent motor action."""
    binary, meta, start = model
    guard = budget(tmp,N,meta["dims"],peak)
    frame, save = tmp/(name+".ppm"),tmp/(name+".nvm")
    require(digest(binary) == meta["artifacts"][binary.name] and
            digest(start) == meta["parent"]["sha256"], "changed model or start")
    with process(binary,N,start,save,expected_tick=control.START) as (info,query):
        def step(sensor,pending):
            journal.restore_frame(folder,sensor,frame)
            return query(frame,pending)
        trace = collect(batch,step,reference)
    require(info["peak"] < guard["reserve"], "unexpected observer memory")
    end = digest(save)
    save.unlink()
    return trace,end,info["peak"]


def case(spec, trial, state, report, rows, course):
    pair, task, canonical, spaces = spec
    expected = pair[1][0].lower() if canonical == 38 else pair[0][-1]
    require((report["trial"],report["episode"],tuple(report["pair"]),report["task"],
             report["canonical"],report["spaces"],report["expected"]) ==
            (trial,trial,pair,task,canonical,spaces,expected), "name, question or target")
    require((state["arm"],state["first"],state["part"],state["count"],state["previous"],
             state["binary"],state["old"],state["tick"],state["before"],state["save"]) ==
            ("joined",17*trial,trial,17,[],"joined","course.nvm",control.START,course,
             f"tests/states/joined-{trial}.nvm"), "reference program")
    batch = rows[trial*17:trial*17+17]
    require(len(batch) == 17 and all(
        (r["trial"],r["episode"],r["arm"],r["slot"],r["task"],r["net"]["start"],r["net"]["end"]) ==
        (trial,trial,"joined",j,8 if j<9 else task,(control.START+TICKS*j)*10000+1,
         (control.START+TICKS*(j+1))*10000) for j,r in enumerate(batch)), "window timeline")
    return batch


def trial_result(label, batch, runs, ref, expected_end, outputs):
    traces = {k:v[0] for k,v in runs.items()}
    ends = {k:v[1] for k,v in runs.items()}
    require(len(traces[ref]) == 17 and ends[ref] == expected_end, "reference endpoint mismatch")
    paths = {k:describe(k,batch,trace,outputs) for k,trace in traces.items()}
    for trio in zip(*(paths[name] for name in ("three","bare","joined"))):
        geometry(*(side["matches"] for side in trio))
    comparisons = {}
    for a,b in PAIRS:
        record = contrast(traces[a],traces[b],paths[a],paths[b])
        full = record["windows"] == 17 and record["first"]["choice"] is None
        record["same_end"] = ends[a] == ends[b] if full else None
        comparisons[a+"_"+b] = record
    return dict(trial=label["trial"],pair=label["pair"],task=label["task"],canonical=label["canonical"],
                spaces=label["spaces"],expected=label["expected"],both=label["both"],
                sensors=[r["sensor"] for r in batch], paths=paths, endpoints=ends, comparisons=comparisons)


def measure(parent, tag, tmp):
    folder, ref = parent/tag, REFERENCE[tag]
    study = control.identity(parent,tag)
    builds = {code:control.identity(parent,code) for code in ("H254","H260")}
    models = {k:(parent/code/program,builds[code],parent/code/"course.nvm")
              for k,(code,program) in PROGRAMS.items()}
    programs = {k:digest(v[0]) for k,v in models.items()}
    require(len(set(programs.values())) == 3 and programs[ref] == study["artifacts"]["joined"],
            "different reference or repeated program")
    outputs = edge.contacts(header(folder/"course.nvm")["binding"])
    require(len(outputs) == 16 and sum(map(len,outputs)) == 16, "lesson")
    states, audit, rows = archive(folder,"tests")
    tasks = design(tag)
    cases = audit["arms"]["joined"]["trials"]
    require(len(tasks) == len(states) == len(cases) == audit["trials"] and
            len(rows) == audit["windows"] == 17*len(tasks) and
            audit["manifest_sha256"] == digest(folder/"tests/meta.json"), "incomplete guest audit")
    peaks = dict.fromkeys(PROGRAMS,0)
    trials = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i,(spec,state,label) in enumerate(zip(tasks,states,cases,strict=True)):
            batch = case(spec,i,state,label,rows,study["parent"]["sha256"])
            expected = digest(folder/state["save"])
            require(expected == state["after"] == audit["endpoints"][state["save"]]["sha256"], "end state")
            guard = budget(tmp,N,study["dims"],max(peaks.values()))
            require(3*guard["reserve"] < 7*2**30 and guard["available"] >= 3*guard["reserve"]+6*2**30,
                    "insufficient memory for simultaneous replays")
            jobs = {k:pool.submit(execute,k,v,batch,tmp,folder/"tests",k==ref,peaks[k])
                    for k,v in models.items()}
            runs = {k:f.result() for k,f in jobs.items()}
            for k,(_,_,peak) in runs.items():
                peaks[k] = max(peaks[k],peak)
            result = trial_result(label,batch,runs,ref,expected,outputs)
            trials.append(result)
            print(tag,i,{k:v["first"]["choice"] for k,v in result["comparisons"].items()},flush=True)
    return dict(protocol="H263", plan=digest(Path(__file__).with_name("H263.md")),
                source=digest(Path(__file__)), helpers=[digest(Path(m.__file__)) for m in (control,edge)],
                recording=tag, reference=ref, study=digest(folder/"study.json"),
                audit=digest(folder/"tests/audit.json"), programs=programs, course=study["parent"]["sha256"],
                peaks=peaks, windows={k:sum(len(t["paths"][k]) for t in trials) for k in PROGRAMS},
                summary=summaries(trials), swaps=swaps(trials) if tag=="H262" else [], trials=trials)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("studies",choices=tuple(REFERENCE),nargs="+")
    args = cli.parse_args()
    memory_limit(100_000_000)
    root = args.archive.resolve()
    out = root/"H263"
    out.mkdir(exist_ok=True,mode=0o700)
    require(not out.is_symlink() and len(set(args.studies)) == len(args.studies), "private destination")
    for tag in args.studies:
        path = out/(tag+".json")
        require(not path.exists() and not path.is_symlink(), "preserve prior analysis")
        with TemporaryDirectory(dir=out) as name:
            data = measure(root,tag,Path(name))
        with path.open("x") as handle:
            handle.write(journal.compact(data))
        print(path.name,data["windows"],digest(path),flush=True)
