"""Audit E6 sweeps and compare widths without pooling different network sizes.

    python3 -m echo.context_report "$OUT" "$OUT/comparison.json" [seeds...]

Retention and resource counters are reported as archived. Individual
retention decisions were not recorded. Reconstruct the two test blocks
from the raw motor traces, including blocked and unscaled interventions.
"""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from math import isfinite
import os
from pathlib import Path
from statistics import median

from observatory import journal
from .audit import require
from .context_scale import PHASES, PRACTICE, WIDTHS, WINDOW, WIRING, schedule
from .run import KEYS
from .sequence_audit import COPY, FROZEN, check_port, select
from .transfer_audit import archive

SERIES = {"E6+E6b": (7611, 7613, 7617, 7619), "E6c": (7621, 7623)}
MATERIALS = SERIES["E6+E6b"] + SERIES["E6c"]
TAUS = (300, 50)
CORE = COPY + 2*len(KEYS)
PLAN = {(tau, width, seed) for tau in TAUS for width in WIDTHS
        for seed in (WIRING if width else WIRING[:1])}
COUNTS = ("forks", "prefix1", "prefix2", "prefix3", "prefix4", "prefix6", "third", "quiet")
ERRORS = ("repeat", "other_branch", "other")
COSTS = ("calibration_s", "practice_s", "test_s", "peak_kib")


def scores(goals, replies):
    """Independently score one block, pairing starts by their second key."""
    require(len(goals) == len(replies) == 48, "incomplete block")
    paths, groups = {}, defaultdict(list)
    for i in range(0, 48, 6):
        goal = "".join(k or "-" for k in goals[i:i+6])
        actual = "".join(k or "-" for k in replies[i:i+6])
        require(goal[0] not in paths and goal[4:] == "--" and "-" not in goal[:4], "invalid target")
        paths[goal[0]] = dict(target=goal, response=actual)
        groups[goal[1]].append((goal, actual))
    require(len(groups) == 4 and all(len(g) == 2 for g in groups.values()), "unpaired starts")

    result = dict.fromkeys(COUNTS, 0)
    for pair in groups.values():
        require(pair[0][0][2] != pair[1][0][2] and pair[0][0][3] == pair[1][0][3], "bad fork")
        result["forks"] += all(a[:3] == b[:3] for a, b in pair)
        for goal, actual in pair:
            for n in (1, 2, 3, 4, 6):
                result[f"prefix{n}"] += actual[:n] == goal[:n]
            result["quiet"] += actual[4:] == "--"
            result["third"] += actual[2] == goal[2]
    return dict(result, paths=paths)


def errors(block):
    """Fourth action errors, conditional on the entire three-key prefix."""
    branches = defaultdict(set)
    for item in block["paths"].values():
        goal = item["target"]
        branches[goal[1]].add(goal[2])
    result = dict.fromkeys(ERRORS, 0)
    for item in block["paths"].values():
        goal, actual = item["target"], item["response"]
        if actual[:3] == goal[:3] and actual[3] != goal[3]:
            if actual[3] == goal[2]:
                result["repeat"] += 1
            elif actual[3] in branches[goal[1]]:
                result["other_branch"] += 1
            else:
                result["other"] += 1
    require(sum(result.values()) == block["prefix3"]-block["prefix4"], "fourth-key accounting")
    return result


def compare_block(block, zero, blocked):
    """Apply the registered criteria separately in every material, wiring and view."""
    context = block["forks"] >= 3 and block["forks"] > max(zero["forks"], blocked["forks"])
    return dict({k: block[k] for k in COUNTS}, **errors(block), zero_forks=zero["forks"],
                blocked_forks=blocked["forks"], context=context,
                combination=context and block["prefix6"] >= 6)


def grid(records, folder):
    indexed = {(r["tau"], r["width"], r["seed"]): r for r in records}
    require(len(records) == len(PLAN) and indexed.keys() == PLAN, "incomplete or duplicated grid")
    expected = {f"n{w}-s{s}-t{t}.json.gz" for t, w, s in PLAN}
    require({p.name for p in folder.glob("*.gz")} == expected, "wrong set of raw files")
    return indexed


def timeline(material, rows, table):
    require(len(rows) == PRACTICE+96, "incomplete live experiment")
    start = 208*WINDOW+1
    for i, (row, step) in enumerate(zip(rows, schedule(material), strict=True)):
        phase, trial, slot, key, span, _ = step
        practice = phase == "practice"
        require((row["phase"], row["trial"], row["slot"], row["expected"]) ==
                (phase, trial, slot, None if practice else key), f"unexpected schedule at {i}")
        net = row["net"]
        require((net["start"], net["end"]) == (start, start+span-1), f"invalid live clock at {i}")
        port = table.index(key) if practice else net["choice"]
        check_port(row["port"], port, "live port mismatch")
        check_port(row["copy"], port if practice else rows[i-1]["port"] if slot else None,
                   "live feedback mismatch")
        require(row["sent"] == (table[port] if port is not None else None), "live key mismatch")
        start += span


def read_trace(trace, rows, table, record, field, live):
    """Recover physical keys from potentials. Verify time, population and feedback."""
    learning = field == "training"
    replies, fired = [], {}
    prior = None
    for net, row in zip(trace, rows, strict=True):
        start = net["start"]
        ref = row["net"]
        require((start, net["end"]) == (ref["start"], ref["end"]), "replay clock mismatch")
        require(net["hidden"] == record["width"] and net["neurons"] == record["neurons"],
                "population mismatch")
        # A blockade disables the learned outputs, leaving the allocated
        # synapse count intact. Each extra neuron has three fixed inputs.
        disabled = record["context_edges"] if field == "blocked" else 0
        require(len(net["edges"]) == len(KEYS) and
                net["synapses"] == sum(net["edges"])+len(KEYS)+3*net["hidden"]+disabled,
                "inconsistent edge counts")
        if live:
            require(net == ref, f"live divergence at {row['i']}")
        if not learning:
            require(all(net[k] == 0 for k in FROZEN) and net["routes"] == record["routes"]
                    and net["synapses"] == record["edges"] and
                    net["context_edges"] == (0 if field == "blocked" else record["context_edges"]),
                    "wrong intervention or plastic probe")
        copy = row["copy"] if learning else prior if row["slot"] else None
        expected_active = [] if not learning and row["slot"] and copy is None else ref["active"]
        require(net["active"] == expected_active, "changed visual input")
        # The same copied port cannot spike twice less than 1000 us apart.
        expected = []
        if copy is not None and start-fired.get(copy, 0) >= 1000:
            fired[copy] = start
            expected.append([start, COPY+copy])
        observed = [s for s in net["spikes"] if COPY <= s[1] < COPY+len(KEYS)]
        require(expected == observed, "copy spike mismatch")
        prior = select(net["drive"])
        check_port(net["choice"], prior, "wrong motor winner")
        replies.append(table[prior] if prior is not None else None)
    if not learning:
        goals = [row["expected"] for row in rows]
        return {phase: scores(goals[i:i+48], replies[i:i+48]) for phase, i in zip(PHASES, (0, 48))}


def inspect(path, record, meta, rows, table, scaled):
    require(journal.fingerprint(path) == record["raw"], f"changed raw file {path.name}")
    with gzip.open(path) as stream:
        raw = json.load(stream)
    require(raw["measurements"] == {k:v for k,v in record.items() if k != "raw"},
            f"results differ from {path.name}")
    live = (record["width"], record["seed"], record["tau"]) == (
        meta["hidden"], meta["wiring"], meta["motor_tau"])
    require(record["live"] is live and record["neurons"] == CORE+record["width"], "wrong configuration")
    if live:
        require(record["sha_initial"] == meta["initial"] and record["sha_learned"] == meta["checkpoint"],
                "wrong live state")
    retained = record["retained"]
    require(retained["trials"] == 52 and all(type(retained[k]) is int and 0 <= retained[k] <= 52
            for k in ("correct", "changed")), "invalid retention totals")
    require(all(isfinite(record[k]) and record[k] > 0 for k in COSTS), "invalid resource measurement")
    read_trace(raw["training"], rows[:PRACTICE], table, record, "training", live)
    last = raw["training"][-1]
    require((last["synapses"], last["context_edges"], last["routes"]) ==
            (record["edges"], record["context_edges"], record["routes"]), "incorrect learned topology")
    arms = {"tests": "scores", "blocked": "blocked"}
    if scaled:
        require(record["gain"] == min(1, 256/max(1, record["width"])), "wrong gain")
        arms["unscaled"] = "unscaled"
        if record["gain"] == 1:
            require(raw["unscaled"] == raw["tests"], "unit gain changed the output")
    else:
        require("gain" not in record and "unscaled" not in record, "unexpected scaling")
    if not record["width"]:
        require(raw["tests"] == raw["blocked"], "sham changed the output")
    for field, score in arms.items():
        result = read_trace(raw[field], rows[PRACTICE:], table, record, field, live and field == "tests")
        require(result == record[score], f"{path.name} {field} scores differ from decisions")


def material(root, seed):
    folder = root/f"scale-{seed}"
    index = folder/"results.json"
    data = json.loads(index.read_text())
    layout = "normal" if seed in (7611, 7617, 7621) else "reverse"
    live = root/f"{seed}-{layout}"
    scaled = seed in SERIES["E6c"]
    binary = root/("echo-c" if scaled else "echo")
    if binary.is_file():
        require(journal.fingerprint(binary) == data["binary"], "archived binary changed")
    meta, rows = archive(live, data["binary"])
    require(meta.get("context") and seed == meta["seed"] == data["seed"] and meta["layout"] == layout
            and meta["parent_seed"] == (7201 if layout == "normal" else 7207)
            and meta.get("normalize", False) is scaled
            and meta["restart_at"] == PRACTICE and meta["threshold"] == 0.25
            and meta["hidden"] == WIDTHS[-1] and meta["wiring"] == WIRING[0]
            and meta["motor_tau"] == (50 if seed in (7617, 7619) else 300)
            and meta["hashes"]["journal.jsonl"] == data["journal"]
            and meta["initial"] == journal.fingerprint(live/"initial.nvm")
            and meta["checkpoint"] == journal.fingerprint(live/"learned.nvm"), "live archive mismatch")
    table = KEYS if layout == "normal" else KEYS[::-1]
    timeline(seed, rows, table)
    records = grid(data["measurements"], folder)
    for (tau, width, wiring), record in records.items():
        path = folder/f"n{width}-s{wiring}-t{tau}.json.gz"
        inspect(path, record, meta, rows, table, scaled)
    actual = records[meta["motor_tau"], meta["hidden"], meta["wiring"]]
    return records, dict(layout=layout, live_tau=meta["motor_tau"], files=len(records),
                         live_retained=actual["retained"], replay_costs={k:actual[k] for k in COSTS},
                         index=journal.fingerprint(index), journal=data["journal"], binary=data["binary"],
                         checks=data["checks"])


def differences(material, records):
    result = []
    for (tau, width, wiring), record in records.items():
        baseline = records[tau, 0, WIRING[0]]["scores"]
        for phase in PHASES:
            a, b = record["blocked"][phase], baseline[phase]
            if a != b:
                changed = {key: [path["response"], b["paths"][key]["response"]]
                           for key, path in a["paths"].items() if path != b["paths"][key]}
                result.append(dict(material=material, tau=tau, width=width, wiring=wiring,
                                   phase=phase, blocked_vs_zero=changed))
    return result


def total(runs, blocks, primary):
    require(len(blocks) == 2*len(runs), "wrong number of blocks")
    counts = {k: sum(b[k] for b in blocks) for k in COUNTS+ERRORS+("context", "combination")}
    if primary:
        # The sweep measures these only for the primary arm.
        retained = sum((Counter(r["retained"]) for r in runs), Counter())
        counts["retained"] = {k:retained[k] for k in ("trials", "correct", "changed")}
        counts["resources"] = {k: dict(median=median(r[k] for r in runs), peak=max(r[k] for r in runs))
                               for k in COSTS}
    return dict(counts, runs=len(runs), blocks=len(blocks), trials=8*len(blocks),
                possible_forks=4*len(blocks), all_context=counts["context"] == len(blocks),
                all_combination=counts["combination"] == len(blocks),
                edges=[min(r["edges"] for r in runs), max(r["edges"] for r in runs)],
                context_edges=[min(r["context_edges"] for r in runs), max(r["context_edges"] for r in runs)])


def summarize(materials, field):
    blocks, summary = [], []
    for tau in TAUS:
        for width in WIDTHS:
            runs, comparisons = [], []
            for seed, records in materials.items():
                for wiring in WIRING if width else WIRING[:1]:
                    run = records[tau, width, wiring]
                    runs.append(run)
                    for phase in PHASES:
                        zero = records[tau, 0, WIRING[0]][field][phase]
                        comparison = compare_block(run[field][phase], zero, run["blocked"][phase])
                        comparisons.append(dict(comparison, material=seed, wiring=wiring, phase=phase,
                                                live=run["live"] and field == "scores", tau=tau, width=width))
            blocks.extend(comparisons)
            summary.append(dict(total(runs, comparisons, field == "scores"), tau=tau, width=width, neurons=CORE+width,
                                gain=runs[0].get("gain", 1) if field == "scores" else 1))
    return dict(table=summary, blocks=blocks)


def hypothesis(materials):
    """E6c adds two strict within-block comparisons at 16,384 cells and 300 us."""
    blocks = []
    for seed, records in materials.items():
        for wiring in WIRING:
            run = records[300, 16384, wiring]
            for phase in PHASES:
                scaled, unscaled, blocked = (run[k][phase] for k in ("scores", "unscaled", "blocked"))
                zero = records[300, 0, WIRING[0]]["scores"][phase]
                result = compare_block(scaled, zero, blocked)
                better = result["prefix6"] > max(unscaled["prefix6"], blocked["prefix6"])
                blocks.append(dict(material=seed, wiring=wiring, phase=phase, scaled=scaled["prefix6"],
                                   unscaled=unscaled["prefix6"], blocked=blocked["prefix6"],
                                   combination=result["combination"], passed=better and result["combination"]))
    complete = set(materials) == set(SERIES["E6c"])
    return dict(tau=300, width=16384, blocks=blocks, passed=sum(b["passed"] for b in blocks),
                complete=complete, confirmed=all(b["passed"] for b in blocks) if complete else None)


def report(root, seeds):
    require(seeds and set(seeds) <= set(MATERIALS) and len(set(seeds)) == len(seeds), "invalid materials")
    records, sources, mismatches = {}, {}, []
    for seed in seeds:
        records[seed], sources[seed] = material(root, seed)
        mismatches.extend(differences(seed, records[seed]))
    series, live = {}, []
    for name, group in SERIES.items():
        inputs = {k:records[k] for k in group if k in records}
        if inputs:
            primary = summarize(inputs, "scores")
            series[name] = dict(materials=list(inputs), scores=primary)
            live.extend(b for b in primary["blocks"] if b["live"])
            if name == "E6c":
                series[name]["unscaled"] = summarize(inputs, "unscaled")
                series[name]["hypothesis"] = hypothesis(inputs)
    require(len(live) == 2*len(seeds), "wrong number of live trials")
    return dict(sources=sources, series=series, live=live, blocked_mismatches=mismatches)


def display(result):
    print("Blocked vs. zero differing blocks:", len(result["blocked_mismatches"]))
    for item in result["blocked_mismatches"]:
        print(journal.compact(item))
    for name, group in result["series"].items():
        for field in ("scores", "unscaled"):
            if field not in group:
                continue
            print(name, group["materials"], field)
            print("  tau width  forks    p3    p4    p6 quiet /trials   rep alt oth   context combo /blocks")
            for r in group[field]["table"]:
                print(f"{r['tau']:5} {r['width']:5} {r['forks']:3}/{r['possible_forks']:<3}"
                      f" {r['prefix3']:4} {r['prefix4']:5} {r['prefix6']:5} {r['quiet']:5} {r['trials']:7}"
                      f" {r['repeat']:5} {r['other_branch']:3} {r['other']:3}"
                      f" {r['context']:9} {r['combination']:5} {r['blocks']:7}")
            if field == "scores":
                print("  tau width  retained changed   median seconds (calibration practice test)  median/peak MiB")
                for r in group[field]["table"]:
                    ret, costs = r["retained"], r["resources"]
                    ram = costs["peak_kib"]
                    times = " ".join(f"{costs[k]['median']:10.3f}" for k in COSTS[:-1])
                    print(f"{r['tau']:5} {r['width']:5} {ret['correct']:4}/{ret['trials']:<4}"
                          f" {ret['changed']:6}   {times}       {ram['median']/1024:.1f}/{ram['peak']/1024:.1f}")
        if "hypothesis" in group:
            h = group["hypothesis"]
            print(f"E6c 300 us / 16384   {h['passed']}/{len(h['blocks'])} blocks, confirmed={h['confirmed']}")
    print("Live material tau width phase forks p3 p4 p6 quiet rep alt oth context combination")
    for r in result["live"]:
        print("    ", *(r[k] for k in ("material", "tau", "width", "phase", "forks", "prefix3", "prefix4",
                                      "prefix6", "quiet", *ERRORS, "context", "combination")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("seeds", nargs="*", type=int)
    args = parser.parse_args()
    os.umask(0o077)
    result = report(args.root, args.seeds or MATERIALS)
    journal.store(args.output, result)
    display(result)
