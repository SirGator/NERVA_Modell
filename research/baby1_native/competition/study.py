"""Replay paired motor competition arms on physically captured RGB trajectories."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from itertools import product
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from baby1_native.study import readout
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
HISTORY = HERE.parent / "results" / "observations.json.gz"
ARMS = ("baseline", "short-loop", "early-trigger", "short-early")
CONFIRM_SEEDS = range(90911, 90915)


def design(confirm):
    archive = runner.load(HISTORY)["records"]
    if confirm:
        return list(product(CONFIRM_SEEDS, [r for r in archive if r["arm"] == "random"]))
    return [(r["seed"], r) for r in archive if r["arm"] == "joint"]


def tick(proc, rgb):
    reply = model.exchange(
        proc, {"width": 1280, "height": 800, "path": str(rgb), "motor_timing": True}
    )
    timing = reply.pop("motor_timing")
    observed = [reply["action"], reply["quorum_us"], timing["first_motor_us"], timing["first_inhibitor_us"]]
    return reply, observed


def measure(private, seed, record):
    family = desktop.name(record["seed"], record["context"], record["arm"])
    frames = private / family / "frames"
    output = {arm: {"steps": [], "fork": []} for arm in ARMS}
    branch_at = record["branch"]["step"]
    with TemporaryDirectory(prefix="baby1-motor-") as temporary, ExitStack() as stack:
        directory = Path(temporary)
        rgb = directory / "frame.rgb"
        running = {
            arm: stack.enter_context(
                model.connected(
                    directory, ["--stream", str(seed), "rgb", "joint", "--competition", arm]
                )
            )
            for arm in ARMS
        }
        for i, row in enumerate(record["rows"], 1):
            rgb.write_bytes(desktop.read_rgb(frames, row["before"]))
            for arm, live in running.items():
                reply, observed = tick(live.proc, rgb)
                require(reply["step"] == i and reply["mode"] == "joint", "session clock")
                require((reply["cells"], reply["edges"]) == (1539, 26852), "graph inventory")
                if arm == "baseline" and record["arm"] == "joint":
                    require(reply == row["result"], "baseline replay differs")
                output[arm]["steps"].append(observed)
            if i != branch_at:
                continue
            cuts = {arm: directory / f"{arm}.ndm" for arm in ARMS}
            for arm, path in cuts.items():
                running[arm].save(path)
            for kind in ("after", "before"):
                rgb.write_bytes(desktop.read_rgb(frames, row[kind]))
                for arm, path in cuts.items():
                    with model.connected(directory, ["--resume", path]) as fork:
                        reply, observed = tick(fork.proc, rgb)
                        require(reply["step"] == i + 1, "fork clock")
                        output[arm]["fork"].append(observed)
    for arm in ARMS:
        if branch_at < desktop.STEPS:
            require(output[arm]["steps"][branch_at] == output[arm]["fork"][0], "fork diverged")
    return {"seed": seed, "family": family, "fork_at": branch_at, "arms": output}


def can_arrive(groups, inhibition, delay, time, *, strict=False):
    """A competing pathway can reach a group attaining its quorum at time."""
    for source, spike in enumerate(inhibition):
        if spike is None or spike + delay > time or (strict and spike + delay == time):
            continue
        if any(group != source and q == time for group, q in enumerate(groups)):
            return True
    return False


def stats(history, return_delay):
    steps = history["steps"]
    actions = Counter(s[0] for s in steps)
    concurrent = all_groups = fresh_min = 0
    quorums = []
    for _, groups, _, inhibition in steps:
        reached = sorted(t for t in groups if t is not None)
        quorums.append(len(reached))
        concurrent += len(reached) >= 2 and reached[1] - reached[0] <= 390
        all_groups += len(reached) == 7
        if len(reached) >= 2:
            fresh_min += can_arrive(groups, inhibition, return_delay, reached[1])
    live, stale = history["fork"]
    return {
        "near_quorum": concurrent / len(steps),
        "all_groups": all_groups,
        "mean_quorums": mean(quorums),
        "timely_inhibition_steps": fresh_min,
        "wait": actions.pop("wait", 0) / len(steps),
        "output_types": len(actions),
        "distribution": ";".join(f"{a}={n}" for a, n in sorted(actions.items())),
        "changed_fork": live[0] != stale[0],
    }


def audit_record(r, seed, source):
    family = desktop.name(source["seed"], source["context"], source["arm"])
    at = source["branch"]["step"]
    require((r["seed"], r["family"], r["fork_at"]) == (seed, family, at), "wrong pair")
    require(set(r["arms"]) == set(ARMS), "complete comparison arms")
    for arm, history in r["arms"].items():
        steps = history["steps"]
        require(len(steps) == desktop.STEPS and len(history["fork"]) == 2, "stream length")
        require(at < desktop.STEPS and steps[at] == history["fork"][0], "fork timing")
        for action, quorum, motor, inhibition in steps + history["fork"]:
            for times in (quorum, motor, inhibition):
                require(len(times) == 7 and all(
                    t is None or type(t) is int and 0 <= t <= 24_000 for t in times
                ), "invalid motor times")
            require(action == readout({"quorum_us": quorum}), "inconsistent output")
            for q, m in zip(quorum, motor, strict=True):
                require(q is None or (m is not None and m <= q), "missing first spike")
        if arm == "baseline" and source["arm"] == "joint":
            expected = [s["result"] for s in source["rows"]]
            expected.extend(source["branch"][k] for k in ("live", "previous"))
            for sample, old in zip(steps + history["fork"], expected, strict=True):
                require(sample[:2] == [old["action"], old["quorum_us"]], "G motor mismatch")


def totals(records, rows):
    """Raw counts, with exploratory timing and output comparisons after screening."""
    baseline = [s[0] for r in records for s in r["arms"]["baseline"]["steps"]]
    for arm in ARMS:
        cohort = [r for r in rows if r["arm"] == arm]
        steps = [s for r in records for s in r["arms"][arm]["steps"]]
        times = [sorted(t for t in s[1] if t is not None) for s in steps]
        delay = 20 if arm in {"short-loop", "short-early"} else 180
        yield {
            "arm": arm,
            "sessions": len(cohort),
            "steps": len(steps),
            "near_quorum": sum(len(t) >= 2 and t[1] - t[0] <= 390 for t in times),
            "all_groups": sum(len(t) == 7 for t in times),
            "quorums": sum(map(len, times)),
            "timely_inhibition_steps": sum(s["timely_inhibition_steps"] for s in cohort),
            "wait": sum(s[0] == "wait" for s in steps),
            "no_quorum": sum(not t for t in times),
            "first_tie": sum(len(t) >= 2 and t[1] == t[0] for t in times),
            "before_first": sum(
                can_arrive(s[1], s[3], delay, t[0], strict=True)
                for s, t in zip(steps, times, strict=True) if t
            ),
            "changed_action": sum(
                s[0] != base for s, base in zip(steps, baseline, strict=True)
            ),
            "varied_sessions": sum(s["output_types"] >= 3 for s in cohort),
            "changed_fork": sum(s["changed_fork"] for s in cohort),
        }


def summarize(records, confirm):
    require(len(records) == (16 if confirm else 4), "complete paired sessions")
    rows = []
    pairs = []
    for r, (seed, source) in zip(records, design(confirm), strict=True):
        audit_record(r, seed, source)
        pair = {}
        for arm in ARMS:
            history = r["arms"][arm]
            delay = 20 if arm in {"short-loop", "short-early"} else 180
            pair[arm] = stats(history, delay)
            rows.append({"seed": r["seed"], "family": r["family"], "arm": arm, **pair[arm]})
        base, candidate = pair["baseline"], pair["short-early"]
        pairs.append({
            "seed": r["seed"], "family": r["family"],
            "quorum_advantage": base["near_quorum"] - candidate["near_quorum"],
            "extra_wait": candidate["wait"] - base["wait"],
            "varied": candidate["output_types"] >= 3,
            "extra_fork": int(candidate["changed_fork"]) - int(base["changed_fork"]),
        })
    gates = {key: mean(p[key] for p in pairs) for key in ("quorum_advantage", "extra_wait", "varied")}
    gates["extra_fork"] = sum(p["extra_fork"] for p in pairs)
    gates["passed"] = (
        gates["quorum_advantage"] >= 0.20 and gates["extra_wait"] <= 0.10 and gates["varied"] >= 0.75
    )
    if confirm:
        gates["interval"] = interval(crossed(pairs, lambda p: p["quorum_advantage"]))
        gates["passed"] = gates["passed"] and gates["interval"][1] > 0
        gates["fork_passed"] = gates["extra_fork"] >= 4
    return rows, gates


def audit(out):
    bundle = runner.load(out / "observations.json.gz")
    require(bundle["plan"] == fingerprint(HERE / "PLAN.md"), "changed preregistration")
    require(bundle["archive"] == fingerprint(HISTORY), "changed G archive")
    records = bundle["records"]
    rows, gates = summarize(records, bundle["confirm"])
    require(gates == runner.load(out / "gates.json"), "gate audit")
    with TemporaryDirectory() as temporary:
        for name, table in (("sessions", rows), ("summary", list(totals(records, rows)))):
            csv = Path(temporary) / f"{name}.csv"
            write(csv, table)
            require(csv.read_bytes() == (out / csv.name).read_bytes(), f"{name} audit")
    return bundle, gates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--binary", type=Path, default=LAB / "target/release/examples/baby1_native")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    parser.add_argument("--confirm", type=Path, help="screening output directory")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    if args.verify:
        _, gates = audit(out)
        print(gates)
        return
    if args.private is None:
        parser.error("--private must identify the original guest-runs directory")
    if args.confirm:
        screening, gate = audit(args.confirm)
        require(not screening["confirm"] and gate["passed"], "screening did not pass")
    model.BIN = args.binary.resolve(strict=True)
    jobs = design(bool(args.confirm))
    out.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending = [pool.submit(measure, args.private.resolve(), seed, r) for seed, r in jobs]
        records = [job.result() for job in pending]
    rows, gates = summarize(records, bool(args.confirm))
    bundle = {
        "binary": fingerprint(model.BIN), "archive": fingerprint(HISTORY),
        "plan": fingerprint(HERE / "PLAN.md"), "confirm": bool(args.confirm), "records": records,
    }
    runner.save(out / "observations.json.gz", bundle)
    write(out / "sessions.csv", rows)
    write(out / "summary.csv", list(totals(records, rows)))
    runner.save(out / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    main()
