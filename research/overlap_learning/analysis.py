"""Decode physical spikes offline. Calibration runs contribute no accuracy values."""

import argparse
import shutil
import struct
from collections import Counter, defaultdict
from pathlib import Path

from neural_scaling import runner as lab
from selectivity.tables import write

from .schedule import design, layout, request
from .study import activity, check, match, verify_bridge


def cells(ids):
    return sum(1 << j for j in set(ids))


def regions(s):
    groups, maps, _ = layout(s["family"], s["geometry"], s["k"])
    shared = [set.intersection(*map(set, row)) for row in groups]
    unique = [[set(g) - common for g in row] for row, common in zip(groups, shared, strict=True)]
    return unique, shared, maps


def evidence(mask, groups, i):
    counts = [(mask & g).bit_count() for g in groups]
    target = counts.pop(i)
    return target, max(counts)


def score(s, unique, maps, answers, i):
    target = [i]
    for f in maps:
        target.append(f[target[-1]])
    row = {"id": s["id"], "cue": i, "y": target[1], "z": target[2], "w": target[3]}

    def hit(step, source, dest, view, relative=False):
        a = answers[step, source, target[source], view][dest - source - 1]
        correct, rival = evidence(a, unique[dest], target[dest])
        minimum = max(1, (unique[dest][0].bit_count() + 3) // 4) if relative else 4
        return correct > rival and correct >= minimum

    def strict(n, extra, relative=False, prior=False):
        for view in ("clean", extra):
            for source in range(min(n, 3)):
                if hit(source if prior else 0, source, source + 1, view, relative):
                    return False
                for step in range(source + 1, n + 1):
                    if not hit(step, source, source + 1, view, relative) or not hit(
                        step, 0, source + 1, view, relative
                    ):
                        return False
        return True

    for n in range(1, 4):
        row[f"strict{n}"] = int(strict(n, "omit"))
    row["strict"] = int(strict(4, "omit"))
    row["strict_prior"] = int(row["strict"] and strict(4, "omit", prior=True))
    row["distributed4"] = int(strict(4, "spread"))
    row["relative"] = int(strict(4, "spread", True))
    for view in ("clean", "omit", "spread"):
        row[view] = int(all(hit(4, 0, dest, view) for dest in range(1, 4)))
        row["relative_" + view] = int(all(hit(4, 0, dest, view, True) for dest in range(1, 4)))
    for dest in range(1, 4):
        mask = answers[4, 0, i, "clean"][dest - 1]
        correct, rival = evidence(mask, unique[dest], target[dest])
        row[f"target{dest}"] = correct
        row[f"rival{dest}"] = rival
    return row


def weights(s, out, unique, shared, maps):
    """Describe final excitatory synapses. Group membership never reaches the rule."""
    neg = set(out["inh"])
    changed = dict(out["changed"])
    assert_all = all(out["src"][i] not in neg and 0 <= v <= 0.821 for i, v in changed.items())
    check(assert_all, "inhibitory change or weight bounds")
    sums = Counter()
    counts = Counter()
    for b, f in enumerate(maps):
        category = {v: index for index, group in enumerate(unique[b]) for v in group}
        for i, j in enumerate(f):
            for q in sorted(unique[b + 1][j]):
                for edge in range(q * 64, (q + 1) * 64):
                    p = out["src"][edge]
                    if p in neg:
                        continue
                    if p in shared[b]:
                        key = "shared"
                    elif p in category:
                        key = "paired" if category[p] == i else "rival"
                    else:
                        continue
                    counts[key] += 1
                    sums[key] += changed.get(edge, struct.unpack("f", struct.pack("f", 0.065))[0])
    return {
        "id": s["id"],
        **{k: counts[k] for k in ("paired", "rival", "shared")},
        **{k + "_weight": sums[k] for k in ("paired", "rival", "shared")},
    }


def inspect(s, record, tables):
    job, tags = request(s)
    out = record["result"]
    check(
        record["spec"] == s
        and lab.digest(job) == record["request_sha"]
        and lab.digest(out) == record["output_sha"]
        and record["cost"]["exit"] == 0,
        "hashes",
    )
    src = out["src"]
    check(
        len(src) == 16384
        and all(len(set(src[64 * i : 64 * i + 64]) - {i}) == 64 for i in range(256)),
        "degree",
    )
    check(job["plastic"] or not out["changed"], "freeze")
    active, silent, high = activity(out, tags) if s["series"] != "bridge" else (None, None, None)
    run = dict(
        **s,
        request=record["request_sha"],
        output=record["output_sha"],
        graph=lab.digest([src, out["inh"]]),
        weights=lab.digest(out["changed"]),
        changed=len(out["changed"]),
        active=active,
        silent=silent,
        high=high,
        sim_us=out["sim_us"],
    )
    tables["resources"].append(dict(id=s["id"], **record["cost"]))
    tables["runs"].append(run)
    if s["series"] in ("bridge", "calibration"):
        return run
    unique, shared, maps = regions(s)
    tables["weights"].append(weights(s, out, unique, shared, maps))
    groups = [[cells(g) for g in row] for row in unique]
    answers = {}
    clock = 0
    totals = Counter()
    training = []
    empty_spikes = 0
    for f, e, tag in zip(job["frames"], out["events"], tags, strict=True):
        check(
            clock == e["at"]
            and not f["cut"]
            and all(0 < t <= 32000 and 0 <= j < 256 for t, j in e["spikes"]),
            "clock",
        )
        check(not e["changes"] or (job["plastic"] and not f["probe"]), "probe changes")
        inputs = Counter(t for t, _ in f["pulses"])
        check(len(set(f["pulses"])) == len(f["pulses"]), "duplicate inputs")
        if tag is None:
            if inputs:
                check(
                    set(inputs) == {1000, 3000}
                    and all(abs(n * f["amplitude"] - 25.6) < 1e-6 for n in inputs.values()),
                    "dose",
                )
            totals.update(
                spikes=len(e["spikes"]),
                arrivals=e["arrivals"],
                changes=e["changes"],
                input_pulses=len(f["pulses"]),
            )
            training.append(e)
            tables["windows"].append(
                {
                    "id": s["id"],
                    "at": clock,
                    "spikes": len(e["spikes"]),
                    "changes": e["changes"],
                    "arrivals": e["arrivals"],
                    "pulses": len(f["pulses"]),
                    "amplitude": f["amplitude"],
                }
            )
            clock += 32000
            continue
        step, start, cue, view = tag
        if view == "empty":
            check(not inputs, "stimuli in an empty probe")
            # Some large cues induce sustained activity. Retain the trajectory and
            # flag an additional conservative score without dropping its denominator.
            empty_spikes += len(e["spikes"])
        else:
            dose = 25.6 if view == "clean" else 19.2
            check(
                set(inputs) == {1000} and abs(inputs[1000] * f["amplitude"] - dose) < 1e-6,
                "probe dose",
            )
        masks = tuple(cells(j for t, j in e["spikes"] if t == us) for us in (2500, 4000, 5500))
        answers[tag] = masks
        tables["probes"].append(
            {
                "id": s["id"],
                "step": step,
                "start": start,
                "cue": cue,
                "view": view,
                "stimulus": hex(cells(j for _, j in f["pulses"])),
                "amplitude": f["amplitude"],
                "spikes": len(e["spikes"]),
                "at1": hex(masks[0]),
                "at2": hex(masks[1]),
                "at3": hex(masks[2]),
            }
        )
    check(clock == out["sim_us"] == 206 * 32000 and len(answers) == 185, "duration")
    run.update(
        training=lab.digest(training), ex_x=len(unique[0][0]), ex_target=len(unique[1][0]), **totals
    )
    cases = [score(s, groups, maps, answers, i) for i in range(4)]
    run["empty_spikes"] = empty_spikes
    for case in cases:
        case["strict_quiet"] = int(case["strict"] and not empty_spikes)
    tables["cases"].extend(cases)
    if len(unique[1][0]) < 4:
        check(not any(r["strict"] or r["clean"] for r in cases), "below threshold")
    if len(unique[0][0]) <= 4:
        check(sum(r["omit"] for r in cases) <= 1, "identical cues")
        check(len({answers[4, 0, i, "omit"] for i in range(4)}) == 1, "input collision")
    if not unique[0][0]:
        check(len({answers[4, 0, i, "clean"] for i in range(4)}) == 1, "clean collision")
    return run


def analyze(raw, folder, series):
    src = raw / series
    dest = folder / series
    dest.mkdir(parents=True, exist_ok=True)
    manifest = lab.load(src / "manifest.json.gz")
    gains = None if series in ("bridge", "calibration") else lab.load(raw / "matched.json")
    jobs = list(design(series, gains))
    check(
        not lab.load(src / "failures.json")
        and jobs == manifest["jobs"]
        and gains == manifest["matches"],
        "design",
    )
    if series == "bridge":
        verify_bridge(src)
    if series == "calibration":
        check(match(src, folder) == lab.load(raw / "matched.json"), "matching")
    tables = defaultdict(list)
    graphs = {}
    outputs = {}
    for s in jobs:
        r = inspect(s, lab.load(src / (s["id"] + ".json.gz")), tables)
        check(graphs.setdefault(s["seed"], r["graph"]) == r["graph"], "paired graph")
        check(outputs.setdefault(r["request"], r["output"]) == r["output"], "same physical input")
    for key, rows in tables.items():
        write(dest / (key + ".csv.gz"), rows)
    shutil.copyfile(src / "manifest.json.gz", dest / "manifest.json.gz")
    print(series, {k: len(rows) for k, rows in tables.items()}, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("results", type=Path)
    p.add_argument("series", nargs="+")
    options = p.parse_args()
    for sub in options.series:
        analyze(options.raw, options.results, sub)
