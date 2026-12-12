"""Offline controlled deletion of the first physical key echo in H100/H103.

Replay the completed left-cycle trial twice. The second input stream differs
in precisely one echo. Subsequent screens and echoes remain the archived ones.
All reported window and tick numbers start at one.
"""
import argparse
import json
import os
from pathlib import Path
import resource
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import decode, require
from .hundred import SEED, SIZES, STEPS, GIB, budget, plan, process, sizes
from .hundred_audit import check_board, check_net, exact, lines, restore
from .hundred_controls import bins, metrics, require_exact, sequence
from .motor_cone import sources

HORIZON = 64


def earliest(n, graph, key, output):
    """Minimum tick, counting a direct input at tick one, or None through 64.

    Both graphs are reciprocal. Alternate expansion of two balls until they
    intersect, keeping each search shallower than a full motor cone.
    """
    receivers = {area*(n//8) + 2*i + int(key == "d") for area in range(8) for i in range(16)}
    targets = {v for v in sources(n) if v % 5 == 1 + int(output == "d")}
    require(len(receivers) == 128 and len(targets) == 64, "invalid projections")
    inv = pow(11, -1, n)
    step = n//8 + 17
    for tick in range(1, HORIZON+1):
        if not receivers.isdisjoint(targets):
            return tick
        if tick == HORIZON:
            break
        if graph == "H103":
            receivers |= {y % n for x in receivers for y in (x-1, x+1, 11*x+2, inv*(x-2))}
        else:
            receivers |= {y % n for x in receivers for y in (x-1, x+1, x+step, x-step)}
        receivers, targets = targets, receivers
    return None


def bounds(n, graph, key, reach):
    limits = {k: earliest(n, graph, key, k) for k in "ad"}
    if reach:
        table = json.loads((reach / f"{n}.json").read_text())
        require(table["n"] == n, "wrong structural size")
        pools = {v["pool"].lower(): v["levels"] for v in table["sweeps"] if v["graph"] == graph}
        for name in ("a", "d", "ad"):
            levels = pools[name]
            require([v["tick"] for v in levels] == list(range(1, HORIZON+1)), "incomplete reach data")
            found = next((v["tick"] for v in levels if v["copies_ad"][int(key == "d")]), None)
            expected = min((limits[k] for k in name if limits[k] is not None), default=None)
            require(found == expected, "structural deadline differs from reach")
    return limits


def guard(folder, n, dims, peak):
    """Check the live Linux resource envelope immediately before each launch."""
    groups = Path("/proc/self/cgroup").read_text().splitlines()
    cg = Path("/sys/fs/cgroup") / next(p[4:] for p in groups if p.startswith("0::/"))
    limits = dict(address=list(resource.getrlimit(resource.RLIMIT_AS)), nice=os.nice(0),
                  maximum=int((cg / "memory.max").read_text()), swap=int((cg / "memory.swap.max").read_text()),
                  current=int((cg / "memory.current").read_text()))
    require(limits["nice"] == 17 and limits["address"] == [8*GIB]*2 and
            limits["maximum"] == 8*GIB and limits["swap"] == 0,
            "need LimitAS=8G MemoryMax=8G MemorySwapMax=0 Nice=17")
    mem = budget(folder, n, dims, peak)
    require(limits["current"] + mem["reserve"] <= limits["maximum"], "insufficient cgroup reserve")
    return dict(limits=limits, budget=mem)


def trial(graph, folder, binary, n, tmp):
    meta = json.loads((folder / "meta.json").read_text())
    require(meta.get("completed") and meta["protocol"] == "H100" and meta["seed"] == SEED and
            meta["plan"] == list(map(list, plan())) and meta["steps"] == STEPS and
            journal.fingerprint(binary) == meta["binary"], "archive or binary mismatch")
    study = folder.parent / "study.json"
    if graph == "H103":
        manifest = json.loads(study.read_text())
        require(manifest["study"] == graph and manifest["binary"] == meta["binary"] and
                manifest["magic"] == "NV103A01" and manifest["delta"] ==
                journal.fingerprint(folder.parent / "changes.diff"), "wrong affine intervention")
    else:
        require(not study.exists(), "select H103 for a derived archive")
    for name in ("journal.jsonl", "actions.jsonl"):
        require(journal.fingerprint(folder / name) == meta["hashes"][name], name)
    rows = lines(folder / "journal.jsonl")
    require(len(rows) == STEPS*len(plan()), "incomplete journal")
    images = restore(folder, rows, tmp)
    mapping = {k: decode(v)[0] for k, v in images.items()}
    check_board(meta, rows, lines(folder / "actions.jsonl"), mapping)
    idx = plan().index((n, "a"))
    return meta, rows[idx*STEPS:(idx+1)*STEPS], images


def replay(out, binary, rows, images, omit, dims, peak):
    n = rows[0]["cells"]
    log = guard(out, n, dims, peak)
    history = [r["executed"] if i != omit else [] for i, r in enumerate(rows)]
    results = []
    prev, ever = [0]*8, 0
    with process(binary, n) as (info, query):
        for i, (row, keys) in enumerate(zip(rows, history, strict=True)):
            net = query(images[row["image"]], keys)
            prev, ever = check_net(dict(cells=n, net=net, motor=net["motor"], sent=net["keys"],
                                        executed=keys), 4*i, prev, ever)
            results.append(net)
    log.update(process=info, feedback=history, results=results)
    journal.store(out / ("baseline.json.gz" if omit is None else "omitted.json.gz"), log)
    return results, info["peak"]


def effect(base, changed, omit, limits):
    require_exact(base[:omit], changed[:omit])
    left, right = bins(base), bins(changed)
    start = 4*omit
    require(len(left) == len(right) == 4*STEPS and
            [i for i, (x, y) in enumerate(zip(left, right)) if x["copy"] != y["copy"]] == [start],
            "expected one changed copy pulse")
    require(all(x["visual"] == y["visual"] and x["visual_arrivals"] == y["visual_arrivals"]
                for x, y in zip(left, right)), "visual input changed")

    def ticks(field, channel=None):
        def read(row):
            return row[field] if channel is None else row[field][channel]
        indices = [i for i, (x, y) in enumerate(zip(left, right)) if read(x) != read(y)]
        if not indices:
            return None
        i = indices[0]
        return dict(window=i//4+1, sub=i%4+1, tick=i+1, since_copy=i-start+1,
                    total_changed=len(indices), original=read(left[i]), omitted=read(right[i]))

    first = {k: ticks(k) for k in ("signature", "core", "integrated", "traffic", "movement",
                                  "motor_arrivals", "motor")}
    motors = {}
    for i, k in enumerate("ad"):
        motors[k] = {field: ticks(field, i) for field in ("motor_arrivals", "motor")}
        for event in motors[k].values():
            if event:
                require(limits[k] is not None and event["since_copy"] >= limits[k],
                        "motor effect before structural deadline")
    changed_windows = [i+1 for i, (a, b) in enumerate(zip(base, changed)) if a["keys"] != b["keys"]]
    return dict(original=metrics(base), omitted=metrics(changed), first=first, per_motor=motors,
                changed_motor_counts=[i+1 for i, (a, b) in enumerate(zip(base, changed)) if a["motor"] != b["motor"]],
                changed_choices=changed_windows, first_choice=next(iter(changed_windows), None))


def run(graph, folder, binary, out, n, reach):
    os.umask(0o077)
    require(not out.is_relative_to(folder), "keep the recording read-only")
    out.mkdir()
    with TemporaryDirectory(dir=out) as tmp:
        meta, rows, images = trial(graph, folder, binary, n, Path(tmp))
        sent = next((i for i, r in enumerate(rows) if r["sent"]), None)
        report = dict(graph=graph, n=n, trial=rows[0]["trial"], seed=SEED, hashes=meta["hashes"],
                      binary=meta["binary"], images=[r["image"] for r in rows],
                      source=sequence(r["net"] for r in rows), sent_window=None if sent is None else sent+1)
        if sent is None or sent+1 == STEPS:
            report["status"] = "no_key" if sent is None else "no_following_frame"
        else:
            omit, key = sent+1, rows[sent]["sent"][0]
            require(rows[omit]["executed"] == [key], "missing matching echo")
            limits = bounds(n, graph, key, reach)
            guard(out, n, meta["dims"], 0)
            require(sizes(binary) == meta["dims"], "wrong memory layout")
            base, peak = replay(out, binary, rows, images, None, meta["dims"], 0)
            require_exact([r["net"] for r in rows], base)
            changed, _ = replay(out, binary, rows, images, omit, meta["dims"], peak)
            report.update(status="complete", key=key, copy_window=omit+1, observed_ticks=4*(STEPS-omit),
                          structural_ticks=limits, reach_checked=bool(reach),
                          effect=effect(base, changed, omit, limits))
        journal.store(out / "summary.json", report)
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("graph", choices=("H100", "H103"))
    cli.add_argument("archive", type=Path)
    cli.add_argument("binary", type=Path)
    cli.add_argument("output", type=Path, help="new directory outside the archive")
    cli.add_argument("--cells", type=int, choices=(SIZES[0], SIZES[-1]), default=SIZES[0])
    cli.add_argument("--reach", type=Path, help="independent reach.rs JSON directory")
    args = cli.parse_args()
    run(args.graph, args.archive.resolve(), args.binary.resolve(), args.output.resolve(), args.cells, args.reach)
