"""H121. Read-only single-window branches from the real H120 histories.

python3 -B -m intrinsic.route_cells H120 PRIVATE_DIRECTORY build
python3 -B -m intrinsic.route_cells H120 PRIVATE_DIRECTORY measure
python3 -B -m intrinsic.route_cells H120 PRIVATE_DIRECTORY compare
Run in a private service with a separate Cargo target and memory limits.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit, ROOT
from .long_audit import checked_lines
from .pool_coincidence import LABELS
from .pool_coverage import wiring
from .route_build import PROFILES, PROGRAMS, generate, panel, compile_models, hashes, N
from .terminal_audit import PORTS, read

ARMS = (*PROFILES, "frozen")


def instrument(files):
    files["hundred/route_cells.rs"] = (ROOT/"examples/hundred/route_cells.rs").read_text()
    for name in PROGRAMS:
        contents = files[name+".rs"]
        replacements = (
            ("struct Batch<'a> {", f'const ROUTE_FIXED: bool = {str(name == "hold").lower()};\n'
                                    'include!("hundred/route_cells.rs");\nstruct Batch<\'a> {'),
            ("        let copy = feedback(&input.feedback)?;",
             """        let copy = feedback(&input.feedback)?;
        let mut probe = copy.map(|_| RouteProbe::new(&self.h.motor));"""),
            ("            let regions = thread::scope(|scope| {",
             """            let checks = probe.as_mut().map(|p| p.prepare(&self.cells, &batch));
            let regions = thread::scope(|scope| {"""),
            ("            std::mem::swap(&mut self.previous, &mut self.next);",
             """            for (i,c) in checks.into_iter().flatten() {
                assert_eq!(self.cells[i], c);
                assert_eq!(self.next[i] != 0, c.last == tick);
            }
            std::mem::swap(&mut self.previous, &mut self.next);"""),
            ("            let fan: [u64; 3] =", """            if let Some(p) = &mut probe {
                for branch in &mut p.branches {
                    branch.observe(tick, &self.cells, &p.joint, &arrivals, &hits)?;
                }
            }
            let fan: [u64; 3] ="""),
            ('"visual_trace":visual_trace', '"route":probe.map(RouteProbe::report),"visual_trace":visual_trace'),
        )
        for old, new in replacements:
            contents = change(contents, old, new)
        files[name+".rs"] = contents


def build(root, out):
    records = {}
    require(not (out/"engines.json").exists(), "preserve previous build")
    with TemporaryDirectory(dir=out) as work:
        for profile in PROFILES:
            tmp = Path(work)/profile
            files = generate(root, profile)
            before = hashes(files)
            instrument(files)
            budget(out, N, read(root.parent/"H114/study.json")["dims"], 0)
            compile_models(tmp, files)
            for name in PROGRAMS:
                target = out/(profile+"-"+name)
                require(not target.exists(), "preserve engine")
                shutil.copy2(tmp/name, target)
                records[target.name] = dict(program=journal.fingerprint(target), base=before,
                                             instrumented=hashes(files))
            print("verified", profile, flush=True)
    journal.store(out/"engines.json", records)


def analyze(record, r, ids, fields, fixed):
    key, = r["executed"]
    k = PORTS.index(key)
    cells = record["cells"]
    require(len(cells) == 256 and [v[0] for v in cells] == ids[k].tolist(), "copy recipients")
    # Independent H116 contact enumeration, before any recurrent input.
    spikes = np.zeros(3*4096, dtype=int)
    for channel, n in r["net"]["visual_trace"][0]:
        spikes[channel] += n
    expected = [spikes[4096*(p+1)+fields[p, k]].sum(axis=1) for p in (0, 1)]
    require(np.array_equal(np.array(cells)[:, 1:3].T, expected)
            and all(v[3] in LABELS and (v[1]+v[2] or v[3] in (0, 10, 15))
                    and (not v[4] or (v[3] == 8 and not fixed)) for v in cells), "arrival or response")
    if r["arm"] != "random":
        require([int(v.sum()) for v in expected] == r["net"]["bins"][0]["planes"][1:],
                "incomplete shifted coverage")
    active = [v for v in cells if v[1]+v[2]]
    joint = [v for v in active if v[3] == 8]
    changed = sum(v[4] for v in joint)
    initial = record["omit"]["steps"][0]
    require(changed <= initial["weight_count"] <= 4*changed, "weight count")
    for name in ("omit", "weights"):
        branch = record[name]
        steps = branch["steps"]
        start = steps[0]
        require(len(steps) == 32 and start["weight_count"] == initial["weight_count"]
                and start["weight_l1"] == initial["weight_l1"]
                and start["lost"] == (len(joint) if name == "omit" else 0)
                and start["gained"] == start["outside"] == start["weight_outside"] == 0
                and start["motor_arrivals"] == start["motor_spikes"] == 0, "invalid initial branch")
        for s in steps:
            require(s["initial_still_different"] <= min(start["weight_count"], s["weight_count"])
                    and (not fixed or s["weight_count"] == 0), "invalid weight trajectory")
        if not joint or (name == "weights" and not changed):
            require(not any(any(s.values()) for s in steps), "response under null intervention")
        if not any(s["motor_arrivals"] for s in steps):
            require(not any(s["motor_spikes"] for s in steps)
                    and all(branch[k] == r["net"][k] for k in ("motor", "keys")), "motor mismatch")
        branch["choice_changed"] = branch["keys"] != r["net"]["keys"]
    return dict(i=r["i"], key=key, arm=r["arm"], episode=r["episode"], slot=r["slot"],
                sensor=r["sensor"], active=active, cells=cells, original=r["net"]["keys"],
                omit=record["omit"], weights=record["weights"])


def summary(events):
    active = [v for e in events for v in e["active"]]
    joint = [v for v in active if v[3] == 8]
    hits = [e for e in events if any(v[3] == 8 for v in e["active"])]
    result = dict(presses=len(events), keys=dict(Counter(e["key"] for e in events)),
                  arrivals=sum(bool(e["active"]) for e in events), active_cells=len(active),
                  response=dict(Counter(LABELS[v[3]] for v in active)), joint_presses=len(hits),
                  joint_keys=dict(Counter(e["key"] for e in hits)), distinct=len({v[0] for v in joint}),
                  weight_cells=sum(v[4] for v in joint), single=sum(v[1]+v[2] == 1 for v in active),
                  joint_single=sum(v[1]+v[2] == 1 for v in joint),
                  all_cells=dict(Counter(LABELS[v[3]] for e in events for v in e["cells"])))
    for name in ("omit", "weights"):
        branches = [e[name] for e in events]
        start = [b["steps"][0] for b in branches]
        follow = [s for b in branches for s in b["steps"][1:]]
        last = [b["steps"][-1] for b in branches]
        result[name] = dict(start_weights=sum(s["weight_count"] for s in start),
                            start_l1=sum(s["weight_l1"] for s in start),
                            later_cases=sum(any(s["lost"]+s["gained"] for s in b["steps"][1:]) for b in branches),
                            outside_cases=sum(any(s["outside"] for s in b["steps"]) for b in branches),
                            **{k: sum(s[k] for s in follow) for k in
                               ("lost", "gained", "outside", "motor_arrivals", "motor_spikes")},
                            choices=sum(b["choice_changed"] for b in branches),
                            **{"end_"+k: sum(s[k] for s in last) for k in
                               ("weight_count", "initial_still_different", "weight_outside", "weight_l1")})
    return result


def physical(folder, rows):
    with (folder/"actions.jsonl").open() as stream:
        taps = iter([r for r in map(json.loads, stream) if r["origin"] == "neuronal"])
    for i, row in enumerate(rows):
        require((row["arm"], row["episode"], row["trial"], row["slot"]) ==
                (ARMS[i//128], i//16 % 8, i//16, i % 16)
                and row["role"] == ("observe" if i % 16 < 6 else "own")
                and row["sent"] == (row["net"]["keys"] if row["role"] == "own" else [])
                and row["executed"] == (rows[i-1]["sent"] if i % 128 else []), "sequence")
        if row["sent"]:
            down, up = next(taps), next(taps)
            require(down["type"] == up["type"] == "keys" and down["values"] == row["sent"]
                    and up["values"] == [] and row["decided"] <= down["t"] < up["t"] <= row["released"],
                    "unmatched physical event")
    require(next(taps, None) is None, "additional physical action")


def measure(root, out):
    folder = root/"train"
    study = read(root/"study.json")
    engines = read(out/"engines.json")
    meta = read(folder/"meta.json")
    require(meta["protocol"] == "H120" and meta["role"] == "train" and meta["completed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["hashes"]["actions.jsonl"] == journal.fingerprint(folder/"actions.jsonl")
            and len(meta["runs"]) == 8 and not (out/"response.json").exists(), "training archive or output")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 512, "training size")
    physical(folder, rows)
    endpoints, events, excluded, peak = [], [], [], 0
    with TemporaryDirectory(dir=out) as work:
        tmp = Path(work)
        path, dest = tmp/"screen.ppm", tmp/"after.nvm"
        for j, run in enumerate(meta["runs"]):
            arm = ARMS[j//2]
            fixed = arm == "frozen"
            profile = "shift" if fixed else arm
            program = "hold" if fixed else "balanced"
            exe = out/(profile+"-"+program)
            built = engines[exe.name]
            files = generate(root, profile)
            require(built["base"] == study["records"][profile]["sources"] == hashes(files), "H120 code")
            instrument(files)
            require(built["instrumented"] == hashes(files) and built["program"] == journal.fingerprint(exe)
                    and sizes(exe) == study["dims"], "privately built code")
            ids, _ = panel(root, profile)
            fields, _ = wiring(ids, PROFILES[profile][0])
            expected = study["artifacts"][profile+"/start.nvm"] if j % 2 == 0 else endpoints[-1]
            require((run["first"], run["arm"], run["count"], run["part"], run["tick"], run["binary"]) ==
                    (j*64, arm, 64, j % 2, 48+2048*(j % 2), profile+"/"+program) and
                    journal.fingerprint(root/run["old"]) == run["before"] == expected, "source chain")
            guard = budget(out, N, study["dims"], peak)
            with process(exe, N, root/run["old"], dest, expected_tick=run["tick"]) as (info, query):
                for r in rows[j*64:j*64+64]:
                    journal.restore_frame(folder, r["sensor"], path)
                    net = query(path, r["executed"])
                    record = net.pop("route")
                    require(exact(net, r["net"]) and bool(record) == bool(r["executed"]),
                            f"reproduction failed at {r['i']}")
                    if record:
                        event = analyze(record, r, ids, fields, fixed)
                        prior = rows[r["i"]-1]
                        if r["slot"] == 0 or r["image"] != prior["after"]:
                            event["reason"] = "reset" if r["slot"] == 0 else "frame_drift"
                            excluded.append(event)
                        else:
                            require(prior["role"] == r["role"] == "own", "missing action")
                            events.append(event)
            require(info["peak"] < guard["reserve"] and journal.fingerprint(dest) == run["after"] ==
                    journal.fingerprint(root/run["save"]), "checkpoint discrepancy")
            peak = max(peak, info["peak"])
            dest.unlink()
            endpoints.append(run["after"])
            print("verified", arm, run["part"], "eligible so far", len(events), flush=True)
    groups = {}
    for arm in ARMS:
        group = [e for e in events if e["arm"] == arm]
        other = [e for e in excluded if e["arm"] == arm]
        section = [r for r in rows if r["arm"] == arm]
        sent = sum(bool(r["sent"]) for r in section)
        pending = section[-1]["sent"]
        require(len(group)+len(other)+len(pending) == sent, "unclassified action")
        groups[arm] = dict(summary(group), sent=sent, silent=80-sent, pending=pending,
                           excluded=dict(Counter(e["reason"] for e in other)))
        print(arm, groups[arm], flush=True)
    journal.store(out/"response.json", dict(training=journal.fingerprint(folder/"meta.json"),
                  engines=journal.fingerprint(out/"engines.json"), endpoints=endpoints, peak=peak,
                  cell_fields=["id", "on", "off", "response", "weight_depends_on_both", "brightness"],
                  labels=LABELS, windows=len(rows), evaluated=256*(len(events)+len(excluded)),
                  groups=groups, events=events, excluded=excluded))


def compare(root, out):
    """Compare only after checking all physical histories against H114 mixed."""
    earlier = root.parent/"H114/train"
    prior = root.parent/"setup-H117/response.json"
    h117, current = read(prior), read(out/"response.json")
    folder = root/"train"
    require(h117["training"] == journal.fingerprint(earlier/"meta.json") and
            current["training"] == journal.fingerprint(folder/"meta.json") and
            h117["tables"] == journal.fingerprint(root.parent/"setup-H116/coverage.json") and
            not (out/"comparison.json").exists(), "reference chain")
    old = checked_lines(earlier/"journal.jsonl", read(earlier/"meta.json")["hashes"]["journal.jsonl"],
                        lambda i: 256 <= i < 384)
    rows = checked_lines(folder/"journal.jsonl", read(folder/"meta.json")["hashes"]["journal.jsonl"])
    refs = {e["i"]-256: e for e in h117["events"] if e["arm"] == "mixed"}
    require(len(refs) == 17 and len(old) == 128 and len(rows) == 512, "expected H114 controls")
    result = {}
    for arm in ARMS:
        profile = "shift" if arm == "frozen" else arm
        name, gain = PROFILES[profile]
        group = [r for r in rows if r["arm"] == arm]
        for r, b in zip(group, old, strict=True):
            require(all(r[k] == b[k] for k in ("sent", "executed", "image", "after", "sensor", "slot", "task"))
                    and r["net"]["visual_trace"] == b["net"]["visual_trace"], "unmatched experience")
        observed = {e["i"]%128: e for e in current["events"] if e["arm"] == arm}
        require(observed.keys() == refs.keys(), "different action set")
        controls = []
        for slot, e in observed.items():
            saved = np.array([v[:5] for v in e["active"]], dtype=int).reshape(-1, 5)
            predicted = np.array(refs[slot]["groups"][name]["active"], dtype=int).reshape(-1, 5)
            require(e["key"] == refs[slot]["key"] and np.array_equal(saved[:, :3], predicted[:, :3]),
                    "different receptor arrivals in H117")
            for actual, ref in zip(saved.tolist(), predicted.tolist(), strict=True):
                controls.append(dict(slot=slot, key=e["key"], cell=actual[0], h117=ref[3:], h121=actual[3:]))
        changes = {field: sum(u[field] != v[field] for r, b in zip(group, old, strict=True)
                              for u, v in zip(r["net"]["bins"], b["net"]["bins"], strict=True))
                   for field in ("core", "motor_arrivals", "motor")}
        result[arm] = dict(gain=gain, table=name, differences=changes, compared=controls,
                           unique=len({(r["sensor"], r["sent"][0], r["after"]) for r in group if r["sent"]}))
    journal.store(out/"comparison.json", dict(arms=result, reference=journal.fingerprint(prior),
                                               source=journal.fingerprint(out/"response.json")))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("directory", type=Path)
    cli.add_argument("operation", choices=("build", "measure", "compare"))
    args = cli.parse_args()
    root, out = args.archive.resolve(), args.directory.resolve()
    require(not out.is_relative_to(root), "preserve H120")
    memory_limit(100_000_000)
    out.mkdir(exist_ok=True)
    if args.operation == "build":
        build(root, out)
    elif args.operation == "measure":
        measure(root, out)
    else:
        compare(root, out)
