"""Cross the provenance of three weight projections and the remaining frozen state."""

import json
import subprocess
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import collect, digest, encode, read, write

from . import audit_visual_carry as audit
from . import audit_visual_hemispheres as verify
from . import audit_visual_placement as visual
from . import visual_carry as study
from . import visual_hemispheres as procedure
from . import visual_paths as paths
from .cohort import batches, checked, compact, records

REVISION = "4b96fc82ff5522f2511d046e7c539e9e4c25899d"
FRESH = list(range(32200, 32212))
SEEDS = study.SEEDS + FRESH
FACTORS = ("visual", "inner", "motor", "state")
ARCHIVE = paths.ROOT / "visual-factorial.jsonl.xz"
TARGETS = ("control", "trained")


def designs():
    return {
        k: v | {"interference": v["interference"] | {"swap_paths": True}}
        for k, v in paths.exchange().items()
    }


def label(mask, target):
    group = "_".join(f for i, f in enumerate(FACTORS[:3]) if mask & (1 << i))
    return group + "_to_" + target


def reduced(model):
    a = model["interference"].copy()
    keep = set(procedure.HISTORIES) | set(paths.SWAPS)
    extra = {label(mask, t) for t in TARGETS for mask in range(1, 8)}
    for order in paths.ORDERS:
        if set(a[order]) != keep | extra:
            raise ValueError("incomplete set of projection interventions")
        a[order] = {k: v for k, v in a[order].items() if k in keep}
    return model | {"interference": a}


def check(seed, spec, record):
    paths.check(seed, spec, record | {"response": reduced(record["response"])})


def capture(binary, seed, spec):
    job = procedure.request(seed, spec)
    z = json.loads(subprocess.check_output([binary], input=encode(job)))
    row = {"request": digest(job), "response": z}
    check(seed, spec, row)
    return row


def origins(order):
    """Bit i = 1 iff factor i is from the trained run, regardless of swap direction."""
    result = {0: order["none"], 15: order["both"]}
    for mask in range(1, 8):
        result[mask] = order[label(mask, "control")]
        result[15 ^ mask] = order[label(mask, "trained")]
    return result


def trials(graph, order):
    """Check all donor weights, sham-equivalent reads, times and black controls."""
    data = origins(order)
    for mask in range(1, 8):
        forward = paths.validate_exchange(graph["edges"], data[0], data[15], data[mask], mask)
        reverse = paths.validate_exchange(graph["edges"], data[15], data[0], data[15 ^ mask], mask)
        if forward != reverse:
            raise ValueError("different numbers of contacts across exchange directions")
    for j in range(13):
        rows = [data[i]["trials"][j] for i in range(16)]
        # For each of eight contexts only the motor weights differ within a pair.
        if any(rows[i]["core"] != rows[i | 4]["core"] for i in range(16) if not i & 4):
            raise ValueError("motor intervention changed the core in a mixed state")
        if j < 12:
            yield rows


def classify(choices):
    """Determine dependence on the full Boolean cube, not just its two endpoints."""
    if len(choices) != 16:
        raise ValueError("need every source combination")
    a, b = choices[0], choices[15]
    distinct = a != b
    stats = Counter(probes=1, different=int(distinct), same=int(not distinct))
    dimensions = 0
    singleton = 0
    for bit, name in enumerate(FACTORS):
        flag = 1 << bit
        active = any(choices[i] != choices[i | flag] for i in range(16) if not i & flag)
        follows = distinct and all(v == (b if i & flag else a) for i, v in enumerate(choices))
        stats["active_" + name] = int(active)
        stats["only_" + name] = int(follows)
        dimensions += active
        singleton += follows
    if singleton != int(dimensions == 1):
        raise ValueError("inconsistent attribution")
    stats["multiple"] = int(distinct and dimensions > 1)
    stats["unmasked"] = int(not distinct and dimensions > 0)
    stats["third"] = int(distinct and any(v not in (a, b) for v in choices))
    return stats


def ordinary_readout(left, right):
    """Distinguish changes of ordinary winner from ties and modifier-only changes."""
    out = Counter()
    a, b = (set(t["keys"]) - visual.MODIFIERS for t in (left, right))
    for label, trial, choice in (("control", left, a), ("trained", right, b)):
        if visual.keys(trial["motor"]) != trial["keys"]:
            raise ValueError("unmatched ordinary channel")
        has_event = any(k not in visual.MODIFIERS for k, _ in trial["motor"])
        out[label + "_present"] = int(bool(choice))
        out[label + "_tied"] = int(not choice and has_event)
        out[label + "_silent"] = int(not has_event)
    out["lost"] = int(bool(a) and not b)
    out["gained"] = int(bool(b) and not a)
    out["switched"] = int(bool(a) and bool(b) and a != b)
    return out


def factorial(model):
    full, ordinary = Counter(), Counter()
    for order in paths.ORDERS:
        for panel in trials(model["graph"], model["interference"][order]):
            keys = [frozenset(t["keys"]) for t in panel]
            full.update(classify(keys))
            # A stable key can hide changed event times after the five-second pause.
            for field in ("core", "motor"):
                full["state_" + field] += any(
                    sorted(panel[i][field]) != sorted(panel[i + 8][field]) for i in range(8)
                )
            ordinary.update(classify([k - visual.MODIFIERS for k in keys]))
            ordinary.update(ordinary_readout(panel[0], panel[15]))
    return full, ordinary


def paired_memory(native, clustered):
    """Post hoc check for unequal opportunities to recognize a retained first-block response."""
    counts = Counter()
    for order in paths.ORDERS:
        for i, image in enumerate(verify.INDICES[:-1]):
            # Symbol indices 0 and 1 belong to A, 2 and 3 to B.
            if (image % 4 < 2) != (order == "ab"):
                continue
            outcomes = []
            for model in (native, clustered):
                group = model["interference"][order]
                a, b, c, d = (
                    sorted(group[k]["trials"][i]["core"])
                    for k in ("none", "first", "second", "both")
                )
                outcomes.append((b != a and b != c, b == d))
            (left, keep_left), (right, keep_right) = outcomes
            counts["probes"] += 1
            counts["eligible_native"] += left
            counts["eligible_h4"] += right
            counts["exact_native"] += left and keep_left
            counts["exact_h4"] += right and keep_right
            if left and right:
                counts["common"] += 1
                counts["native_only"] += keep_left and not keep_right
                counts["h4_only"] += keep_right and not keep_left
                counts["both"] += keep_left and keep_right
                counts["neither"] += not keep_left and not keep_right
    return counts


def paired_wiring(native, clustered):
    """Contrast the same probe across wirings with and without weight learning."""
    counts = Counter()
    for order in paths.ORDERS:
        panels = [
            m["interference"][order][arm]["trials"][:-1]
            for arm in ("none", "both")
            for m in (native, clustered)
        ]
        for rows in zip(*panels, strict=True):
            counts["probes"] += 1
            for prefix, ignored in (("full", frozenset()), ("ordinary", visual.MODIFIERS)):
                a, b, c, d = (set(r["keys"]) - ignored for r in rows)
                counts[prefix + "_frozen"] += a != b
                counts[prefix + "_trained"] += c != d
                counts[prefix + "_converged"] += a != b and c == d
                counts[prefix + "_diverged"] += a == b and c != d
                counts[prefix + "_changed_native"] += a != c
                counts[prefix + "_changed_h4"] += b != d
    return counts


def single(seed, rows, previous=None):
    """Verify all histories and recompute the 105-channel readout from archived motor events."""
    if previous is not None and len(previous) != len(rows):
        raise ValueError("incomplete earlier study")
    native = {}
    out = {}
    hashes = {}
    for i, ((profile, layout), row) in enumerate(zip(audit.GROUPS, rows, strict=True)):
        name = profile + "_" + layout
        record = row["records"]
        task = audit.assignment(seed, profile, layout, "Pair")
        request = task | {
            "interference": task["interference"] | {"swap_motor": True, "swap_paths": True}
        }
        if row["description"]["name"] != name + "_pair" or record["request"] != digest(request):
            raise ValueError("unmatched assignment in factorial study")
        z = record["response"]
        motor = reduced(z)
        if previous is not None and digest(motor) != digest(previous[i]["records"]["response"]):
            raise ValueError(f"{seed} {name} differs from the original exchange study")
        pair = paths.reference(motor)
        view = {"records": {"request": digest(task), "response": pair}}
        base = native.setdefault(profile, pair)
        metrics = verify.verify(view, task, verify.LAYOUTS[layout], base, Counter())
        counts = paths.changes(pair, metrics)
        full, ordinary = factorial(z)
        if (
            full["different"] != counts["keys_vs_frozen"]
            or ordinary["different"] != counts["ordinary_changed"]
            or ordinary["different"] != ordinary["lost"] + ordinary["gained"] + ordinary["switched"]
            or full["probes"] != 24
            or ordinary["probes"] != 24
        ):
            raise ValueError("incorrect endpoint or number of probes")
        out[name] = {"pair": counts, "full": full, "ordinary": ordinary}
        if layout == "h4_clusters":
            matched = paired_memory(base, pair)
            wiring = paired_wiring(base, pair)
            for short, long in (("native", "native"), ("h4", "h4_clusters")):
                original = out[profile + "_" + long]["pair"]
                if matched["probes"] != 12 or any(
                    matched[k + "_" + short] != original["first_core_" + k]
                    for k in ("eligible", "exact")
                ):
                    raise ValueError("unmatched first-block probe indexing")
                if (
                    wiring["probes"] != 24
                    or wiring["full_changed_" + short] != original["keys_vs_frozen"]
                    or wiring["ordinary_changed_" + short] != original["ordinary_changed"]
                ):
                    raise ValueError("unmatched wiring contrast")
            out[name]["paired_memory"] = matched
            out[name]["paired_wiring"] = wiring
        hashes[name] = digest(record)
    return out, hashes


def evaluate(archive, original=paths.ARCHIVE):
    previous = checked(
        records(original), study.SEEDS, paths.exchange(), paths.REVISION, paths.check
    )
    old = batches(previous)
    results = checked(records(archive), SEEDS, designs(), REVISION, check)
    groups = {key: {"starts": {}, "records": {}, "profiles": {}} for key in ("prior", "fresh")}
    engines = set()
    for seed, rows in batches(results):
        earlier = None
        if seed in study.SEEDS:
            n, earlier = next(old)
            if n != seed:
                raise ValueError("unmatched previous seed")
        arm = groups["prior" if earlier is not None else "fresh"]
        tag = str(seed)
        arm["starts"][tag], arm["records"][tag] = single(seed, rows, earlier)
        arm["profiles"][tag] = paths.profile_controls(rows)
        engines.add(rows[0]["description"]["engine"])
    if next(old, None) is not None or len(engines) != 1:
        raise ValueError("extra previous rows or mixed engines")
    for arm in groups.values():
        first = next(iter(arm["starts"].values()))
        arm["summary"] = {
            name: {
                k: paths.aggregate([s[name][k] for s in arm["starts"].values()])
                for k in first[name]
            }
            for name in study.GROUPS
        }
        arm["architecture"] = paths.architecture(arm["starts"])
    return groups | {"engine": engines.pop()}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--original", type=Path, default=paths.ARCHIVE)
    parser.add_argument(
        "--estimates", type=Path, default=paths.ROOT / "visual-factorial-estimates.json.gz"
    )
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=4)
    parser.add_argument(
        "--record", action="store_true", help="write new results after auditing every row"
    )
    args = parser.parse_args()
    if bool(args.binary) != bool(args.folder):
        parser.error("specify both --binary and --folder")
    if args.binary:
        collect(
            args.binary, args.folder, SEEDS, designs(), args.jobs, revision=REVISION, runner=capture
        )
        compact(args.folder, args.archive, SEEDS, designs())
    data = evaluate(args.archive, args.original)
    if args.record:
        write(args.estimates, data)
    else:
        saved = read(args.estimates)
        if args.binary:
            # Compare the complete result hashes even for an independently rebuilt executable.
            saved["engine"] = data["engine"]
        if data != saved:
            raise ValueError("factorial estimates or response fingerprints differ")
    print(
        json.dumps(
            {arm: data[arm]["summary"] for arm in ("prior", "fresh")}, indent=2, allow_nan=False
        )
    )


if __name__ == "__main__":
    main()
