"""Cross prediction veto and temporal alignment in the native question task."""

from collections import Counter
from itertools import product

from sensory_organization.temporal import (
    BITS,
    PAIRS,
    build,
    choose,
    inspect,
    mask,
    readout,
    simulate,
)
from sensory_organization.trials import digest, targets

from .cohort import batches, run
from .omission import outcomes
from .reacquisition import PANEL, bits
from .regulation import regulated

REVISION = "8e7d5a1f8de14565062a24a16c7d53c90d61f6ed"
SEEDS = list(range(32500, 32524))
DELAYS = (0, 150, 600, 1200)
WINDOWS = (0, 600)
INDICES = PANEL[:-1]  # 72 pairs, 48 singles, 36 transfers. One blank per network.


def designs():
    variants = {}
    for offset, veto in product(WINDOWS, BITS):
        plan = regulated(veto=1.2 if veto else 0.0)
        plan["config"]["paths"] = [2400 + offset, 3600 + offset]
        variants[f"window{offset}-veto{veto}"] = plan | {"window": offset, "delays": list(DELAYS)}
    return variants


def postpone(row, delay):
    return row | {"frames": [frame | {"at": frame["at"] + delay} for frame in row["frames"]]}


def request(seed, world, spec):
    task = build(seed, world, spec)
    baseline = task["probes"]
    return task | {
        "lessons": [postpone(row, spec["window"]) for row in task["lessons"]],
        "probes": [postpone(baseline[k], delay) for delay in spec["delays"] for k in INDICES]
        + [baseline[-1]],
    }


def check(seed, spec, records):
    first = None
    outputs = []
    for world, row in zip(BITS, records, strict=True):
        task = request(seed, world, spec)
        if row["request"] != digest(task):
            raise ValueError("unexpected question or timing")
        visual = task["probes"], [(m["cue"], m["frames"]) for m in task["lessons"]]
        if first is not None and visual != first:
            raise ValueError("meaning leaked into input")
        first = visual
        outputs.append(inspect(task, row["response"]))
    return outputs


def capture(binary, seed, spec):
    rows = [simulate(binary, request(seed, world, spec)) for world in BITS]
    check(seed, spec, rows)
    return rows


def block(rows, delay):
    start = DELAYS.index(delay) * len(INDICES)
    return rows[start : start + len(INDICES)]


def compare_trace(trace):
    # The first cue reaches the learned prediction cells at 7301 us.
    # A later spike cannot substitute for the early comparison.
    return next((int(x, 16) >> 672 & 3 for t, x in trace["events"] if t == 7351), 0)


def score(seed, probes, outputs, tests, delay):
    answers = [dict(zip(INDICES, block(values, delay), strict=True)) for values in outputs]
    scores = outcomes(seed, answers, probes)
    ports = targets(seed, 0)
    motor = []
    transfer = []
    tally = Counter(full=sum(scores["full"]), exact=sum(scores["exact"]))
    for field in ("quiet", "present", "routed", "empty"):
        tally[field] = sum(scores[field])
    for k in range(72, 144, 4):
        pair = PAIRS[k // 4 % 6]
        motor.append(
            all(
                choose(answers[w][i]) == ports[pair[((i // 2) % 2) ^ (i % 2) ^ w]]
                for i, w in product(range(k, k + 4), BITS)
            )
        )
    for k in range(240, 276, 4):
        transfer.append(
            all(
                readout(answers[w][i], {}) == mask(probes[i]["frames"][w ^ (i % 2)]["cue"])
                for i, w in product(range(k, k + 4), BITS)
            )
        )
    for world, rows in zip(BITS, tests, strict=True):
        for i, trial in zip(INDICES, block(rows, delay), strict=True):
            actual = answers[world][i]
            tally["comparison"] += int(compare_trace(trial) == 1 << (world ^ (i % 2)))
            tally["gate_active"] += int(bool(actual >> 192 & 0xFFFFFFFF))
            tally["code_active"] += int(bool(readout(actual, {})))
            tally["motor_active"] += int(choose(actual) != -2)
            if i < 144:
                slot = world ^ (i % 2)
                code = readout(actual, {})
                other = code == mask(probes[i]["frames"][1 - slot]["cue"])
                tally["other_image"] += int(other)
                tally["second_reads_first"] += int(slot == 1 and other)
                tally["first_empty"] += int(slot == 0 and not code)
    tally.update(pairs=sum(motor), transfer=sum(transfer))
    return {
        "counts": dict(tally),
        "masks": {
            k: bits(values)
            for k, values in (
                ("full", scores["full"]),
                ("exact", scores["exact"]),
                ("pairs", motor),
                ("transfer", transfer),
            )
        },
    }


def pulse_train(trial, low, high):
    """Project all spike times, preserving cell identities within a half-open range."""
    limit = (1 << (high - low)) - 1
    return [(t, z) for t, x in trial["events"] if (z := int(x, 16) >> low & limit)]


def matched(data):
    totals = Counter()
    for window, world in product(WINDOWS, BITS):
        a, b = [data[f"window{window}-veto{i}"][world] for i in BITS]
        if a["training"] != b["training"] or a["weights"] != b["weights"]:
            raise ValueError("the veto changed the training trace or learned weights")
        totals["veto_matches"] += 1
    for world in BITS:
        # Count each trained weight only once. The veto copies were matched above.
        a, b = [data[f"window{window}-veto1"][world] for window in WINDOWS]
        totals["equal_weights"] += int(a["weights"] == b["weights"])
        for name, old, new in zip(
            ("gate", "motor", "prediction"), a["weights"], b["weights"], strict=True
        ):
            totals[name + "_changes"] += sum(x != y for x, y in zip(old, new, strict=True))
        for veto in BITS:
            first, second = [
                block(data[f"window{offset}-veto{veto}"][world]["tests"], offset)
                for offset in WINDOWS
            ]
            for x, y in zip(first, second, strict=True):
                for name, low, high in (
                    ("gate", 192, 224),
                    ("code", 480, 608),
                    ("motor", 608, 640),
                ):
                    totals[f"veto{veto}_{name}_different"] += int(
                        pulse_train(x, low, high) != pulse_train(y, low, high)
                    )
    return dict(totals)


def contrasts(group):
    def hits(window, veto, delay):
        return group[f"window{window}-veto{veto}"][str(delay)]["counts"]["full"]

    standard, delayed, adjusted = hits(0, 1, 0), hits(0, 1, 600), hits(600, 1, 600)
    return {
        "veto": standard - hits(0, 0, 0),
        "delay_loss": standard - delayed,
        "retiming": adjusted - delayed,
        "interaction": adjusted - delayed - (hits(600, 0, 600) - hits(0, 0, 600)),
        "aligned": adjusted - standard,
    }


def summary(starts):
    totals = {}
    paths = Counter()
    pairs = {}
    for result in starts.values():
        paths.update(result["checks"])
        for name, intervals in result["scores"].items():
            for delay, entry in intervals.items():
                totals.setdefault(name, {}).setdefault(delay, Counter()).update(entry["counts"])
        for name, value in contrasts(result["scores"]).items():
            pairs.setdefault(name, []).append(value)
    comparisons = {
        label: {
            "sum": sum(values),
            "positive": sum(v > 0 for v in values),
            "equal": values.count(0),
            "negative": sum(v < 0 for v in values),
        }
        for label, values in pairs.items()
    }
    means = {
        name: {d: {k: n / len(starts) for k, n in values.items()} for d, values in item.items()}
        for name, item in totals.items()
    }
    return {
        "starts": starts,
        "means": means,
        "totals": totals,
        "checks": dict(paths),
        "comparisons": comparisons,
    }


def report(rows):
    starts = {}
    plans = designs()
    for n, entries in batches(rows):
        if [r["description"]["name"] for r in entries] != list(plans):
            raise ValueError("unexpected or incomplete alignment panel")
        scores = {}
        data = {}
        for name, item in zip(plans, entries, strict=True):
            spec = plans[name]
            records = item["records"]
            values = check(n, spec, records)
            probes = build(n, 0, spec)["probes"]
            data[name] = [row["response"] for row in records]
            tests = [r["tests"] for r in data[name]]
            scores[name] = {str(d): score(n, probes, values, tests, d) for d in DELAYS}
        starts[str(n)] = {"scores": scores, "checks": matched(data)}
    if list(starts) != list(map(str, SEEDS)):
        raise ValueError("unexpected starts")
    return summary(starts)


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
