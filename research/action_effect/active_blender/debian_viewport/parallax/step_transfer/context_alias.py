"""Observer-only comparison of local receipt histories on the published blind cohort."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import site_audit as site
from .capture import ARCHIVE, RESULTS
from .. import step_forecast as study


def candidates(probe, tile):
    # The same anchored A→B feature can project to several next displacements.
    # Count it once per tile for the local A→B speed composition.
    by_anchor = defaultdict(set)
    for prior, (x, y, channel, next_dx) in site.candidates(probe, tile):
        by_anchor[prior, x, y, channel].add(next_dx)
    fast = sum(abs(a[0]) == 2 for a in by_anchor)
    return by_anchor, 2 * fast >= len(by_anchor)


def receipt(probe, tile, margins):
    # In 1/1000 of model charge units. Every contribution
    # lies between 124 and 125 in this conditional interval calculation.
    tx, ty = tile
    counts = Counter(f["dx"] for f in probe["outcome"]
                     if abs(2*f["x"] + f["dx"] - 2*tx) <= 4 and abs(f["y"] - ty) <= 2)

    def above(a, b):
        low, high = 124*a - 125*b, 125*a - 124*b
        require(high < 180 or low > 180, "receipt threshold not certified by intervals")
        margins.append(max(low - 180, 180 - high))
        return low > 180

    positive = []
    for sign in (-1, 1):
        direction = above(counts[sign] + counts[2*sign], counts[-sign] + counts[-2*sign])
        for offset in (sign, sign*2):
            size = above(counts[offset], counts[sign*3 - offset])
            if direction and size:
                positive.append(offset)
    require(len(positive) <= 1, "simultaneous conflicting receipts")
    value = positive[0] if positive else 0
    require(value == site.receipt(probe, tile), "interval disagrees with integer reconstruction")
    return value


def inventory(table):
    known = errors = ambiguous = 0
    for counts in table.values():
        sizes = [v for k, v in counts.items() if k]
        if sizes:
            known += sum(sizes)
            errors += sum(sizes) - max(sizes)
            ambiguous += len(sizes) > 1
    return {"keys": len(table), "ambiguous": ambiguous, "known": known,
            "unknown": sum(counts[0] for counts in table.values()), "minimum_errors": errors}


def contrast(source, held):
    overlap = Counter()
    for key, counts in held.items():
        seen = set(source.get(key, {})) - {0}
        for outcome, n in counts.items():
            if outcome:
                tag = ("unseen", "one", "both")[len(seen)]
                overlap[tag + ("_includes" if outcome in seen else "_excludes")] += n
    return {"source": inventory(source), "heldout": inventory(held), "source_to_heldout": dict(overlap)}


def support(record, training, probes):
    margins, history = [], defaultdict(list)
    tables = [{False: defaultdict(Counter), True: defaultdict(Counter)} for _ in range(2)]
    for arm, (phase, rows) in enumerate((("training", training), ("probes", probes))):
        for i, (row, probe) in enumerate(zip(rows, record[phase], strict=True)):
            for tile in site.TILES:
                by_anchor, fast = candidates(probe, tile)
                outcome = receipt(probe, tile, margins)
                for prior in {a[0] for a in by_anchor}:
                    key = tile, prior, row["motor"]
                    if not arm:
                        history[key].append((i, outcome, fast))
                    if i < 32:  # each physical episode once, independently of training repeats
                        tables[arm][False][key][outcome] += 1
                        tables[arm][True][key, fast][outcome] += 1
    detail = {"comparisons": len(margins), "min_margin_milli": min(margins),
              "base": contrast(tables[0][False], tables[1][False]),
              "fast_half": contrast(tables[0][True], tables[1][True])}
    return detail, history


def end_weights(history):
    weights = {}
    for key, visits in history.items():
        weights[key] = {}
        for dx in site.STEPS:
            w = 0.005
            for _, observed, _ in visits[:-1]:  # no new arrival to commit the final outcome
                w = site.estimate(w, observed == dx)
            require(abs(w - 0.050) > len(visits[:-1]) * 1e-5, "route too close to threshold")
            weights[key][dx] = w
    return weights


def carriers(probes, record, history):
    weights = end_weights(history)
    grouped = defaultdict(list)
    by_port, by_receipt, split = Counter(), Counter(), Counter()
    total = 0
    for index, (row, probe) in enumerate(zip(probes, record["probes"], strict=True)):
        active = multi = sent = 0
        events = set()
        for tile in site.TILES:
            by_anchor, fast = candidates(probe, tile)
            actual = site.receipt(probe, tile)
            for (prior, x, y, channel), options in sorted(by_anchor.items()):
                key = tile, prior, row["motor"]
                choices = sorted(dx for dx in options if weights.get(key, {}).get(dx, 0) >= 0.05)
                active += bool(choices)
                sent += len(choices)
                events.update((tile, (x, y, channel, dx)) for dx in choices)
                if len(choices) < 2:
                    continue
                multi += 1
                by_port[str(row["motor"])] += 1
                past = history[key][:-1]
                known = {dx for _, dx, _ in past if dx}
                require(set(choices) == known and len(choices) == 2, "unexpected projected alternatives")
                by_receipt["unknown" if not actual else "included" if actual in known else "excluded"] += 1
                matched = sorted({dx for _, dx, high in past if dx and high == fast})
                state = ("unseen", "one", "both")[len(matched)]
                match = "unknown" if not actual else "included" if actual in matched else "excluded"
                split[state + "_" + match] += 1
                grouped[key].append([index, x, y, channel, fast, actual, choices, matched])
        native = probe["cohort_audit"]
        require((active, multi, sent) == (native["active_carriers"], native["multi_route_carriers"],
                                         native["routed_events"]), "native carrier count mismatch")
        require(events == site.decode(probe), "phase raster differs")
        total += active
    groups = []
    for key, instances in sorted(grouped.items()):
        tile, prior, motor = key
        past = history[key]
        groups.append({"tile": tile, "prior": prior, "motor": motor, "history": past,
                       "committed": dict(Counter(str(dx) for _, dx, _ in past[:-1])),
                       "instances": instances})
    margin = min(abs(w - 0.05) for v in weights.values() for w in v.values())
    return {"active": total, "multiple": sum(by_port.values()), "by_motor": dict(by_port),
            "by_receipt": dict(by_receipt), "fast_half": dict(split), "groups": groups,
            "min_estimated_margin": round(margin, 8)}


def audit(binary):
    dataset = runner.load(ARCHIVE)
    ref = runner.load(RESULTS / "cohort_audit.json")
    require(fingerprint(ARCHIVE) == ref["archive"], "physical source differs")
    worlds = study.prepare(dataset)
    training = study.training_cases(dataset, worlds["source"])
    probes = [study.spec(row, dataset) for row in worlds["heldout"]]
    require(len(training) == 96 and len(probes) == 32, "unexpected physical panel size")
    for start in range(0, 96, 32):
        block = {runner.digest(t) for t in training[start:start + 32]}
        require(len(block) == 32 and block == {runner.digest(t) for t in training[:32]},
                "training blocks are not exact permutations")
    record = study.run_native(binary.resolve(), "cohort", "intact", training, probes)
    digest = runner.digest(record)
    require(digest == ref["assays"]["cohort"]["native_sha256"], "different native replay")
    site.reconstruct(record, training, probes)
    detail, history = support(record, training, probes)
    return {"native_sha256": digest, "support": detail, "carriers": carriers(probes, record, history)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--write", action="store_true", help="create archive only once")
    args = parser.parse_args()
    summary = audit(args.binary)
    output = RESULTS / "context_alias.json.gz"
    if args.write:
        require(not output.exists(), "preserve preceding diagnosis")
        runner.save(output, summary)
    require(runner.encode(summary) == runner.encode(runner.load(output)), "context replay differs")
    print(summary["support"], summary["carriers"]["multiple"], "multiple carriers verified")
