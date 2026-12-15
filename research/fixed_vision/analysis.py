"""Audit raw trials. Scores only use recorded spikes and known intervention times."""

import argparse
import math
from collections import Counter
from pathlib import Path

from neural_scaling import runner as lab
from selectivity.tables import write
from temporal_access.study import checksum

from .study import FRESH, OLD, VIEWS, design, request

LAYERS = "SITC"


def require(ok, text):
    if not ok:
        raise ValueError(text)


def separate(baseline, query):
    """No fitting, no search. Ties and empty masks fail either direction."""
    result = {}
    ok = True
    for i, key in enumerate("xy"):
        template = baseline[i] & ~baseline[1 - i]
        direct = query[i] & ~query[1 - i]
        reverse = query[1 - i] & ~query[i]
        keep = (template & direct).bit_count()
        flip = (template & reverse).bit_count()
        ok = ok and keep > flip
        result.update(
            {
                key + "_template": template.bit_count(),
                key + "_only": direct.bit_count(),
                key + "_keep": keep,
                key + "_flip": flip,
            }
        )
    return dict(
        passed=int(ok),
        collision=int(query[0] == query[1]),
        hamming=(query[0] ^ query[1]).bit_count(),
        **result,
    )


def activity(event):
    cells, codes, counts, latency = [0] * 4, [0] * 4, [0] * 4, [None] * 4
    for time, neuron in event["spikes"]:
        require(0 < time <= 32000 and 0 <= neuron < 256, "clock or cell")
        layer, local = divmod(neuron, 64)
        cells[layer] |= 1 << local
        codes[layer] |= 1 << (local + 64 * min(time // 4000, 7))
        counts[layer] += 1
        latency[layer] = min(time, latency[layer] if latency[layer] is not None else time)
    return [
        {
            "active": mask.bit_count(),
            "spikes": counts[i],
            "latency": latency[i],
            "silent": int(not mask),
            "saturated": int(mask.bit_count() >= 58),
            "code": codes[i],
        }
        for i, mask in enumerate(cells)
    ]


def summarize(spec, record):
    job, tags = request(spec)
    out = record["result"]
    require(
        record["spec"] == spec
        and record["tags"] == tags
        and not record["cost"].get("reason")
        and lab.digest(job) == record["request_sha"]
        and lab.digest(out) == record["output_sha"],
        "request, response or cost",
    )
    start, end = out["initial"], out["end"]
    require(
        len(start["sites"]) == 256
        and start["sites"] == end["sites"]
        and len(start["contacts"]) == 2048,
        "position",
    )
    for e, f in zip(start["contacts"], end["contacts"], strict=True):
        require(e[:4] == f[:4] and e[5] == f[5], "contact changed")
    if not job["plastic"]:
        require(start == end, "learning in control")
    currents = out["currents"]
    require(
        len(currents) == 14
        and all(
            len(row) == 64 and sum(row) > 0 and all(math.isfinite(x) and x >= 0 for x in row)
            for row in currents
        ),
        "projection",
    )
    probes, windows, trials, interventions = {}, [], [], []
    t, training = 0, Counter()
    for i, (frame, (phase, view, side), event) in enumerate(
        zip(job["frames"], tags, out["rows"], strict=True)
    ):
        stats = event["stats"]
        require(event["at"] == t and len(event["spikes"]) == stats["spikes"], "window")
        require(
            not any(
                stats[k]
                for k in (
                    "formed",
                    "pruned",
                    "moved",
                    "born",
                    "removed",
                    "delay_changes",
                    "shortage",
                    "rejected",
                )
            ),
            "shape or budget",
        )
        if frame["probe"] or not job["plastic"]:
            require(not stats["weight_changes"], "probe learning")
        current = [0.0] * 64 if frame["input"] is None else currents[frame["input"]]
        if frame["omit"]:
            current = [x if j % 4 else 0.0 for j, x in enumerate(current)]
        responses = activity(event)
        row = {
            "id": spec["id"],
            "index": i,
            "phase": phase,
            "view": view,
            "side": side,
            "at": t,
            "charge": sum(current),
            "contacts": stats["arrivals"],
            "spikes": stats["spikes"],
            "changes": stats["weight_changes"],
            "demand": stats["demand"],
            "prior": sum(at < 1000 for at, j in event["spikes"]),
        }
        for layer, r in zip(LAYERS, responses):
            row[layer] = format(r["code"], "x")
            row[layer + "_active"], row[layer + "_spikes"], row[layer + "_first"] = (
                r["active"],
                r["spikes"],
                r["latency"],
            )
        windows.append(row)
        if frame["probe"]:
            probes[phase, view, side] = (
                responses,
                current,
                Counter(j for at, j in event["spikes"]),
            )
        else:
            t += 32000
            training.update(stats)
    require(t == out["sim_us"] == 576000, "duration")
    cut = spec["layout"] == "feedback"
    for phase in ("pre", "post", "cut_i", "cut_c") if cut else ("pre", "post"):
        for view in VIEWS:
            sample = [probes[phase, view, k] for k in (0, 1)]
            ref = [probes[phase, "base", k] for k in (0, 1)]
            delta = [sum(abs(a - b) for a, b in zip(u[1], v[1])) for u, v in zip(sample, ref)]
            for j, layer in enumerate(LAYERS):
                base = [v[0][j]["code"] for v in ref]
                query = [v[0][j]["code"] for v in sample]
                counts = {
                    k: sum(v[0][j][k] for v in sample)
                    for k in ("active", "spikes", "silent", "saturated")
                }
                trials.append(
                    dict(
                        **spec,
                        phase=phase,
                        view=view,
                        layer=layer,
                        charge=sum(sum(v[1]) for v in sample),
                        changed_inputs=sum(x > 0 for x in delta),
                        l1=sum(delta),
                        input_collision=int(sample[0][1] == sample[1][1]),
                        changed_codes=sum(x != y for x, y in zip(base, query)),
                        **counts,
                        **separate(base, query),
                    )
                )
            if cut and phase == "post":
                # Estimated transmitted dose under the intact response, before muting.
                for which, offset in (("i", 2), ("c", 4)):
                    edges = [
                        e
                        for e in end["contacts"]
                        if e[2] // 64 == 2 and e[0] % 8 in (offset, offset + 1)
                    ]
                    require(
                        len(edges) == 128
                        and all(e[1] // 64 == (1 if offset == 2 else 3) for e in edges),
                        "unexpected matched inputs",
                    )
                    activity_counts = [sum(v[2][e[1]] for v in sample) for e in edges]
                    interventions.append(
                        {
                            "id": spec["id"],
                            "view": view,
                            "source": which,
                            "n": len(edges),
                            "weight": sum(e[4] for e in edges),
                            "arrivals_if_sent": sum(activity_counts),
                            "impulse": sum(e[4] * e[5] * n for e, n in zip(edges, activity_counts)),
                            "positive": sum(not end["sites"][e[1]][4] for e in edges),
                            "delay": sum(e[3] for e in edges),
                        }
                    )
    first = (spec["seed"] + spec["family"]) % 2
    novelty = {}
    for j, layer in enumerate(LAYERS):
        for k, kind in ((first, "repeat"), (1 - first, "new")):
            before, after = [probes[p, "base", k][0][j] for p in ("pre", "novelty")]
            for m in ("spikes", "active", "silent"):
                novelty[layer + "_" + kind + "_" + m] = after[m]
                novelty[layer + "_" + kind + "_before_" + m] = before[m]
    row = dict(
        **spec,
        first=first,
        **{k: training[k] for k in ("weight_changes", "spikes", "arrivals", "demand")},
        request_sha=record["request_sha"],
        output_sha=record["output_sha"],
        initial=lab.digest(start),
        final=lab.digest(end),
        currents=lab.digest(currents),
        **novelty,
    )
    return row, windows, trials, interventions


def analyze(folder, dest):
    dest.mkdir(exist_ok=False, parents=True)
    manifest = lab.load(folder / "manifest.json.gz")
    jobs = list(design("dose" in manifest["jobs"][0]))
    require(manifest["jobs"] == jobs and not lab.load(folder / "failures.json"), "incomplete study")
    for file in (OLD, FRESH):
        require(
            manifest["sources"][str(file.relative_to(OLD.parents[4]))] == checksum(file),
            "image source",
        )
    sessions, costs, windows, trials, cuts = [], [], [], [], []
    graphs, inputs, prefixes = {}, {}, {}
    for spec in jobs:
        record = lab.load(folder / (spec["id"] + ".json.gz"))
        row, events, probes, matched = summarize(spec, record)
        key = (spec["seed"], spec["family"], spec["divisor"], spec.get("dose", 1))
        require(
            row["initial"] == graphs.setdefault((spec["seed"], spec["layout"]), row["initial"]),
            "graph",
        )
        require(row["currents"] == inputs.setdefault(key, row["currents"]), "input coupling")
        if spec["arm"] != "frozen":
            h = lab.digest(record["result"]["rows"][:26])
            require(h == prefixes.setdefault((*key, spec["layout"]), h), "prefix")
        sessions.append(row)
        costs.append(dict(id=spec["id"], **record["cost"]))
        windows.extend(events)
        trials.extend(probes)
        cuts.extend(matched)
    lab.save(dest / "manifest.json.gz", manifest)
    for name, rows in (
        ("sessions", sessions),
        ("costs", costs),
        ("windows", windows),
        ("trials", trials),
        ("cuts", cuts),
    ):
        write(dest / (name + ".csv.gz"), rows)
    print(
        "verified",
        len(sessions),
        "sessions,",
        len(windows),
        "windows,",
        len(trials),
        "paired layer probes",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    analyze(args.raw, args.output)
