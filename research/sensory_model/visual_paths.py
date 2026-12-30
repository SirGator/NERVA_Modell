"""Audit two three-factor variants, pair STDP and reciprocal motor-weight interventions."""

import json
import subprocess
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import median

from sensory_organization.trials import collect, digest, encode, read, write

from . import audit_visual_carry as audit
from . import audit_visual_hemispheres as verify
from . import audit_visual_placement as visual
from . import visual_carry as study
from . import visual_hemispheres as procedure
from .cohort import batches, checked, compact, records

REVISION = "626efc55298cc9d8050cd85bb4f61b5b7ba5d01e"
REFERENCE = "a14d3f598f4862803de4b654781899ea622c45c9"
ROOT = Path(__file__).parent / "results"
CARRY = ROOT / "visual-carry.jsonl.xz"
ARCHIVE = ROOT / "visual-paths.jsonl.xz"
PILOT = study.SEEDS[0]
MODES = (*study.MODES, "pair")
ORDERS = ("ab", "ba")
SWAPS = ("motor_to_control", "motor_to_trained")


def standard():
    plans = study.designs()
    plans.update({k + "_pair": plans[k + "_direct"] | {"rule": "Pair"} for k in study.GROUPS})
    return plans


def exchange():
    return {
        label: spec | {"interference": spec["interference"] | {"swap_motor": True}}
        for label, spec in standard().items()
        if label.endswith("_pair")
    }


def reference(model):
    a = model["interference"].copy()
    for order in ORDERS:
        a[order] = {k: v for k, v in a[order].items() if k not in SWAPS}
    return model | {"interference": a}


def check(seed, spec, record):
    if record["request"] != digest(procedure.request(seed, spec)):
        raise ValueError("unexpected exchange request")
    z = record["response"]
    procedure.check(seed, spec, record | {"response": reference(z)})
    for order in ORDERS:
        if set(z["interference"][order]) != set(procedure.HISTORIES) | set(SWAPS):
            raise ValueError("missing exchange")


def capture(binary, seed, spec):
    job = procedure.request(seed, spec)
    z = json.loads(subprocess.check_output([binary], input=encode(job)))
    row = {"request": digest(job), "response": z}
    check(seed, spec, row)
    return row


def recurrent_groups(data, edges):
    """Partition recurrent slots by their endpoints, independently of contact order."""
    if not data["layout"]:
        return {}
    rank = {
        cell: (part, i // 16) for part, g in enumerate(data["parts"]) for i, cell in enumerate(g)
    }
    sections = {"cluster": [], "adjacent": [], "bridge": []}
    for i, source, target, *_ in edges:
        if source not in rank or target not in rank:
            continue
        h, g = rank[source]
        k, j = rank[target]
        if k == (h + 1) % 4:
            path = "bridge"
        elif k == h and j == (g + 1) % 4:
            path = "adjacent"
        elif k == h and j == g:
            path = "cluster"
        else:
            raise ValueError("unexpected path between clusters")
        sections[path].append(i)
    if [len(v) for v in sections.values()] != [512, 256, 256]:
        raise ValueError("unexpected recurrent allocation")
    return sections


def weights(graph, data):
    groups = visual.validate_graph(graph)
    result = Counter()
    routes = {k: [i for v in rows.values() for i in v] for k, rows in groups.items()}
    routes.update(recurrent_groups(data, graph["edges"]))
    for path, ids in routes.items():
        for order in ORDERS:
            branch = data[order]
            first = branch["none"]["weights"]
            second = branch["both"]["weights"]
            result[path] += sum(first[i] != second[i] for i in ids)
    return result


def changes(z, measures):
    counts = audit.learning_control(z)
    counts.update({"weight_" + k: n for k, n in weights(z["graph"], z["interference"]).items()})
    for phase in ("first", "second"):
        for metric in ("changed", "eligible", "exact", "effect"):
            counts[phase + "_" + metric] = measures[phase + "_keys"][metric]
            for kind in ("core", "motor"):
                counts[f"{phase}_{kind}_{metric}"] = measures[f"{phase}_{kind}"][metric]
    for order in ORDERS:
        d = z["interference"][order]
        for control, trained in zip(
            d["none"]["trials"][:-1], d["both"]["trials"][:-1], strict=True
        ):
            left, right = set(control["keys"]), set(trained["keys"])
            counts["active_control"] += bool(left)
            counts["ordinary_changed"] += left - visual.MODIFIERS != right - visual.MODIFIERS
            counts["modifier_changed"] += left & visual.MODIFIERS != right & visual.MODIFIERS
            for key in ("core", "motor"):
                counts[key + "_counts"] += Counter(n for n, _ in control[key]) != Counter(
                    n for n, _ in trained[key]
                )
    return counts


def validate_exchange(edges, before, donor, swap, mask=4):
    """Bits 1, 2 and 4 select visual, recurrent and motor donor weights."""
    if mask not in range(1, 8):
        raise ValueError("invalid projection intervention")
    changed = 0
    for edge, a, b, v in zip(
        edges, before["weights"], donor["weights"], swap["weights"], strict=True
    ):
        projection = 1 if edge[1] < 768 else 2 if edge[2] < 1024 else 4
        expected = b if mask & projection else a
        if type(v) is not int or v != expected:
            raise ValueError("wrong donor or unintended projection change")
        changed += a != v
    if type(swap["changed"]) is not int or changed != swap["changed"]:
        raise ValueError("changed contact count differs")
    inputs = [t["input"] for t in before["trials"]]
    panel = visual.panel(swap["trials"], inputs, 5100, Counter())
    if len(panel) != 13 or any(panel[-1].values()):
        raise ValueError("missing trial or non-silent black stimulus")
    for x, y in zip(before["trials"], swap["trials"], strict=True):
        if (mask == 4 and x["core"] != y["core"]) or any(
            x[k] != y[k] for k in ("input", "start", "end")
        ):
            raise ValueError("changed upstream response")
        if changed == 0 and x != y:
            raise ValueError("response changed without a weight change")
    return changed


def classify(a, b, to_control, to_trained):
    """Distinguish both directions, a novel answer and changes behind an apparent tie."""
    if a == b:
        return {"same": 1, "unmasked": int(a != to_control or a != to_trained)}
    gain = to_control == b
    loss = to_trained == a
    return {
        "different": 1,
        "restored": int(loss),
        "transferred": int(gain),
        "both": int(gain and loss),
        "retained": int(to_control == a and to_trained == b),
        "neither": int(not gain and not loss),
        "third": int(to_control not in (a, b) or to_trained not in (a, b)),
    }


def crossed(z):
    counts = Counter()
    for order in ORDERS:
        d = z["interference"][order]
        a, b = d["none"], d["both"]
        c, t = (d[k] for k in SWAPS)
        n = validate_exchange(z["graph"]["edges"], a, b, c)
        if validate_exchange(z["graph"]["edges"], b, a, t) != n:
            raise ValueError("asymmetric transfer")
        counts["contacts"] += n
        for rows in zip(*(v["trials"][:-1] for v in (a, b, c, t)), strict=True):
            keys = [frozenset(r["keys"]) for r in rows]
            counts.update(classify(*keys))
            counts.update(
                {
                    "ordinary_" + k: v
                    for k, v in classify(*(ks - visual.MODIFIERS for ks in keys)).items()
                }
            )
    return counts


def replay(seed, folder, expected):
    def cached():
        for label in standard():
            yield read(folder / f"{label}-{seed}.json.gz")

    rows = list(checked(cached(), [seed], standard(), REFERENCE, procedure.check))
    for row in rows:
        k = row["description"]["name"]
        if digest(row["records"]) != digest(expected[k]):
            raise ValueError(f"{seed} {k} differs in the run without the exchange")
    return rows[0]["description"]["engine"]


def compare_profiles(a, b):
    """Audit the shared seed instead of assuming it holds all projections constant."""
    if (a["config"] | {"architecture": "Hippocampal"}) != b["config"] or (
        a["sensor"] != b["sensor"] or a["interference"]["parts"] != b["interference"]["parts"]
    ):
        raise ValueError("unmatched profiles")
    groups = visual.validate_graph(a["graph"])
    result = Counter()
    for path, rows in groups.items():
        ids = [i for v in rows.values() for i in v]
        endpoints = []
        for model in (a, b):
            edges = model["graph"]["edges"]
            pairs = {(edges[i][1], edges[i][2]) for i in ids}
            if len(pairs) != len(ids):
                raise ValueError("duplicate contact")
            endpoints.append(pairs)
        result[path + "_different_pairs"] = len(endpoints[0] - endpoints[1])
        result[path + "_different_initial"] = sum(a["initial"][i] != b["initial"][i] for i in ids)
        result[path + "_different_delay"] = sum(
            a["graph"]["edges"][i][3] != b["graph"]["edges"][i][3] for i in ids
        )
    if any(v for k, v in result.items() if k.startswith("visual_")):
        raise ValueError("visual inputs not matched across profiles")
    return result


def profile_controls(rows):
    models = {r["description"]["name"]: r["records"]["response"] for r in rows}
    return {
        layout: compare_profiles(
            models[f"cortical_{layout}_pair"], models[f"hippocampal_{layout}_pair"]
        )
        for layout in ("native", "h4_clusters")
    }


def single(seed, oldrows, newrows, cache):
    _, old_engine, _, earlier = audit.single(seed, oldrows)
    canonical = {r["description"]["name"]: r["records"] for r in oldrows}
    groups = {}
    for (profile, layout), raw in zip(audit.GROUPS, newrows, strict=True):
        name = profile + "_" + layout
        task = audit.assignment(seed, profile, layout, "Pair")
        extra = task | {"interference": task["interference"] | {"swap_motor": True}}
        if raw["description"]["name"] != name + "_pair" or raw["records"]["request"] != digest(
            extra
        ):
            raise ValueError("different task for exchange")
        z = raw["records"]["response"]
        pair = reference(z)
        view = {"response": pair, "request": digest(task)}
        canonical[name + "_pair"] = view
        native = canonical[profile + "_native_direct"]["response"]
        metrics = verify.verify({"records": view}, task, verify.LAYOUTS[layout], native, Counter())
        result = {"pair": changes(pair, metrics), "crossed": crossed(z)}
        for mode in study.MODES:
            previous = canonical[name + "_" + mode]["response"]
            study.compare(previous, pair)
            result[mode] = changes(previous, earlier[name][mode])
        if (
            result["crossed"]["contacts"] != result["pair"]["weight_motor"]
            or result["crossed"]["different"] != result["pair"]["keys_vs_frozen"]
            or result["crossed"]["ordinary_different"] != result["pair"]["ordinary_changed"]
        ):
            raise ValueError("reciprocal counts inconsistent with unmodified condition")
        groups[name] = result
    baseline = replay(seed, cache, canonical) if cache else None
    return (
        groups,
        {k: digest(v) for k, v in canonical.items()},
        (old_engine, newrows[0]["description"]["engine"], baseline),
    )


def aggregate(rows):
    totals = Counter()
    most = Counter()
    for counts in rows:
        totals.update(counts)
        most.update({k: int(n > 0) for k, n in counts.items()})
    return {
        "totals": totals,
        "nonzero_starts": most,
        "medians": {k: median(r.get(k, 0) for r in rows) for k in totals},
    }


def paired(diffs):
    """Keep the per-start signed differences, never pool trials as replications."""
    return {
        "changes": diffs,
        "total": sum(diffs),
        "median": median(diffs),
        "positive_tied_negative": [sum((d > 0) - (d < 0) == s for d in diffs) for s in (1, 0, -1)],
    }


def architecture(starts):
    """Descriptive 2×2 contrasts of the two complete wiring/profile configurations."""
    result = {}
    keys = (
        "weight_inner",
        "core_vs_frozen",
        "motor_vs_frozen",
        "keys_vs_frozen",
        "ordinary_changed",
        "first_eligible",
        "first_exact",
        "first_core_exact",
        "second_core_exact",
    )
    for metric in keys:
        c, h = [], []
        for row in starts.values():
            for profile, out in (("cortical", c), ("hippocampal", h)):
                a, b = (
                    row[profile + "_" + layout]["pair"][metric]
                    for layout in ("native", "h4_clusters")
                )
                out.append(b - a)
        result[metric] = {
            "cortical": paired(c),
            "hippocampal": paired(h),
            "interaction": paired([y - x for x, y in zip(c, h, strict=True)]),
        }
    return result


def summarize(starts):
    out = {}
    for group in study.GROUPS:
        by_seed = {int(s): r[group] for s, r in starts.items()}
        scores = {mode: aggregate([r[mode] for r in by_seed.values()]) for mode in MODES}
        comparisons = {}
        for mode in study.MODES:
            diffs = [
                v["pair"]["keys_vs_frozen"] - v[mode]["keys_vs_frozen"] for v in by_seed.values()
            ]
            comparisons[mode] = paired(diffs)["positive_tied_negative"]
        out[group] = scores | {
            "wins_ties_losses": comparisons,
            "pilot": by_seed[PILOT]["crossed"],
            "crossed": aggregate([r["crossed"] for s, r in by_seed.items() if s != PILOT]),
        }
    return out


def evaluate(archive, cache=None, original=CARRY):
    starts = {}
    expected = {}
    controls = {}
    engines = set()
    trials = checked(records(archive), study.SEEDS, exchange(), REVISION, check)
    for seed, (a, oldrows), (b, newrows) in zip(
        study.SEEDS, batches(records(original)), batches(trials), strict=True
    ):
        if a != seed or b != seed:
            raise ValueError("unmatched start")
        starts[str(seed)], expected[str(seed)], fingerprints = single(seed, oldrows, newrows, cache)
        controls[str(seed)] = profile_controls(newrows)
        engines.add(fingerprints)
    if len(engines) != 1:
        raise ValueError("mixed builds")
    old, binary, repeat = engines.pop()
    return {
        "starts": starts,
        "summary": summarize(starts),
        "architecture": architecture(starts),
        "profiles": controls,
        "records": expected,
        "reference_engine": old,
        "exchange_engine": binary,
        "repeat_engine": repeat,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--original", type=Path, default=CARRY)
    parser.add_argument("--estimates", type=Path, default=ROOT / "visual-paths-estimates.json.gz")
    parser.add_argument("--binary", type=Path, help="run the exchange-enabled experiment")
    parser.add_argument("--folder", type=Path, help="empty or matching simulation cache")
    parser.add_argument("--repeat", type=Path, help="verify all 288 ordinary records in this cache")
    parser.add_argument(
        "--repeat-binary", type=Path, help="run the ordinary comparison before checking it"
    )
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=4)
    parser.add_argument(
        "--record",
        action="store_true",
        help="save a complete new estimate, including repeat hashes",
    )
    args = parser.parse_args()
    if (
        bool(args.binary) != bool(args.folder)
        or (args.repeat_binary or args.record)
        and not args.repeat
    ):
        parser.error("pair --folder with --binary, and specify --repeat to repeat or record")
    if args.repeat_binary:
        collect(
            args.repeat_binary,
            args.repeat,
            study.SEEDS,
            standard(),
            args.jobs,
            revision=REFERENCE,
            runner=procedure.capture,
        )
    if args.binary:
        collect(
            args.binary,
            args.folder,
            study.SEEDS,
            exchange(),
            args.jobs,
            revision=REVISION,
            runner=capture,
        )
        compact(args.folder, args.archive, study.SEEDS, exchange())
    data = evaluate(args.archive, args.repeat, args.original)
    if args.record:
        write(args.estimates, data)
    else:
        saved = read(args.estimates)
        for k in ("repeat_engine", "exchange_engine", "reference_engine"):
            if (
                not isinstance(saved[k], str)
                or len(saved[k]) != 64
                or any(c not in "0123456789abcdef" for c in saved[k])
            ):
                raise ValueError(f"invalid engine hash for {k}")
        # A local rebuild can have a different executable digest. Compare all
        # input and response records, ignoring only that build's provenance.
        for key in ("exchange_engine", "repeat_engine"):
            if (key == "exchange_engine" and args.binary) or (
                key == "repeat_engine" and (args.repeat_binary or not args.repeat)
            ):
                saved[key] = data[key]
        if saved != data:
            raise ValueError("projection measurements or ordinary fingerprints differ")
    print(json.dumps(data["summary"], indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
