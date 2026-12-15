"""Read-only measurements on trial logs. The native process has already exited."""

import argparse
import csv
import gzip
from collections import Counter, defaultdict
from math import ceil, sqrt
from pathlib import Path

import numpy as np

from .runner import digest, generate, load, save

ONSET = 2500
WINDOW = 12000
TEST = (2, 3, 4)


def csv_write(path, rows):
    iterator = iter(rows)
    first = next(iterator)
    with gzip.open(path, "wt", newline="") if path.suffix == ".gz" else path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(iterator)


def read(path):
    with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as f:
        return list(csv.DictReader(f))


def codes(spikes):
    cell, raster, onset = set(), {b: set() for b in (2, 4, 8)}, {}
    counts = Counter()
    for t, i in spikes:
        cell.add(i)
        counts[i] += 1
        for b, slots in raster.items():
            slots.add(i * b + min(b - 1, (t - ONSET) * b // WINDOW))
        onset.setdefault(i, (t - ONSET) * 8 // WINDOW)
    return {
        "bin1": cell,
        "bin2": raster[2],
        "bin4": raster[4],
        "bin8": raster[8],
        "first": {i * 8 + t for i, t in onset.items()},
        "count": counts,
    }


def compare(query, gallery, i):
    def cosine(a, b):
        if isinstance(a, Counter):
            return sum(value * b[k] for k, value in a.items()) / max(
                1, sqrt(sum(v * v for v in a.values()) * sum(v * v for v in b.values()))
            )
        return len(a & b) / max(1, sqrt(len(a) * len(b)))

    scores = [cosine(query, ref) for ref in gallery]
    best = max(scores)
    winners = [k for k, s in enumerate(scores) if best - s <= 1e-10]
    prediction = -2 if not query else -1 if len(winners) != 1 else winners[0]
    return int(prediction == i), prediction, scores[i] - max(s for k, s in enumerate(scores) if k != i)


def effective(sets):
    # The centered Gram matrix has the same nonzero spectrum as the
    # population covariance up to the common factor 1/(m-1).
    g = np.array([[len(x & y) for x in sets] for y in sets], dtype=float)
    c = g - g.mean(axis=0) - g.mean(axis=1)[:, None] + g.mean()
    square = (c * c).sum()
    return round(float(c.trace() ** 2 / square), 7) if square > 1e-10 else None


def regional(graph):
    if (
        abs(sum(graph["mass"]) - graph["n"]) > 1e-6
        or abs(sum(map(sum, graph["flow"])) - graph["enabled"]) > 1e-5
    ):
        raise ValueError("mass is not conserved")
    return {
        k: graph[k]
        for k in ("mass", "negative_mass", "flow", "inhibitory_mass", "delay_mass", "strength", "trace")
    }


def summarize(record, inputs):
    spec, cfg, res = record["spec"], record["config"], record["result"]
    initial, end = res["initial"], res["end"]
    n, port = cfg["n"], cfg["port"]
    if initial["n"] != n or initial["s"] != n * cfg["degree"] or initial["degree"] != [cfg["degree"]] * 2:
        raise ValueError("unmatched design")
    common = {"id": spec["id"], "group": spec["group"], "seed": spec["seed"], "family": spec["family"]}
    decision, galleries, memory, contexts, image = {}, {}, {}, {}, {}
    observations, trajectory = [], []
    totals = Counter()
    lesion = {}
    responses = defaultdict(list)
    for k, (tag, action, w) in enumerate(
        zip(record["tags"], record["actions"], res["events"], strict=True)
    ):
        stage, key, view = tag
        if stage == "cut":
            lesion = w
            continue
        if stage == "growth":
            continue
        stimulus = inputs[action["input"]]["changes"] if "input" in action else []
        samples = [(t, i) for t, i in w["spikes"] if n // 2 <= i < n and ONSET <= t < ONSET + WINDOW]
        fire = codes(samples)
        receptor = {i for t, i in w["spikes"] if t == ONSET and 32 <= i < 32 + port}
        if stage.endswith("Image"):
            image[stage[:-5], key] = receptor
        elif stage.endswith("Motor"):
            memory[stage[:-5], key] = {
                i for t, i in w["spikes"] if 1100 <= t <= 2100 and 32 <= i < 32 + port
            }
        if stage in ("pair", "partner"):
            contexts[stage, key] = fire["bin4"]
        if stage in ("post", "pre"):
            decision[stage, key, view] = fire
            if view == 0:
                galleries[stage, key] = fire
        label_counts = Counter(t for t, _ in samples)
        region_firing = [0.0] * 5
        for t, i in w["spikes"]:
            if ONSET <= t < ONSET + WINDOW:
                x = max(0.0, min(4.0, (end["depth"][i] * 2.5 + 2)))
                l = min(3, int(x))
                region_firing[l] += 1 - (x - l)
                region_firing[l + 1] += x - l
        active = len(fire["bin1"])
        row = dict(
            **common,
            step=k,
            stage=stage,
            key=key,
            view=view,
            pixels=len(stimulus),
            A=sum(v != 0 for _, d in stimulus for v in d),
            contrast=sum(abs(v) for _, d in stimulus for v in d),
            contacts=w["contacts"],
            charge=round(sum(w["currents"]), 6),
            receptor=len(receptor),
            total_spikes=len(w["spikes"]),
            output_spikes=len(samples),
            active=active,
            available=n // 2,
            silent=int(not active),
            saturated=int(10 * active >= 9 * (n // 2)),
            peak_bin=max(label_counts.values(), default=0),
            latency_us=min(label_counts, default=ONSET - 1) - ONSET,
            regional_spikes=" ".join(f"{r:.4f}" for r in region_firing),
            stimulus=digest(stimulus),
            currents=digest(w["currents"]),
            early=digest(sorted(receptor)),
            code=digest(sorted(fire["bin4"])),
            spikes=digest(w["spikes"]),
            bin1="",
            bin2="",
            bin4="",
            bin8="",
            first="",
            count="",
            choice="",
            gap="",
        )
        trajectory.append(row)
        if stage == "post" and view in TEST:
            observations.append(row)
            responses[view].append(fire["bin4"])
    if len(observations) != 18:
        raise ValueError("unbalanced readout")
    for row in trajectory:
        stage, i, v = row["stage"], row["key"], row["view"]
        if stage not in ("pre", "post") or v == 0:
            continue
        for code, q in decision[stage, i, v].items():
            correct, winner, gap = compare(q, [galleries[stage, j][code] for j in range(6)], i)
            row[code] = correct
            if code == "bin4":
                row.update(choice=winner, gap=round(gap, 8))

    def successful(stage):
        if (stage, 0) not in memory:
            return set()
        targets = [image[stage, j] for j in range(4)]
        return {i for i in range(4) if compare(memory[stage, i], targets, i)[0]}

    early, rest, final = successful("early"), successful("rest"), successful("final")
    acquired = early & {0, 1}
    flips = 0
    if contexts:
        for i in (0, 2):
            targets = [contexts["partner", j] for j in (i, i + 1)]
            if all(targets) and all(compare(contexts["pair", j], targets, j - i)[0] for j in (i, i + 1)):
                flips += 1
    for row in observations:
        for k in (
            "bin1",
            "bin2",
            "bin4",
            "bin8",
            "first",
            "count",
            "active",
            "silent",
            "saturated",
            "output_spikes",
            "A",
        ):
            totals[k] += row[k]
    raw_latency = [r["latency_us"] if r["latency_us"] >= 0 else WINDOW + 1 for r in observations]
    variants = {
        k: sum(len({r[k] for r in observations if r["view"] == v}) for v in TEST)
        for k in ("stimulus", "currents", "early", "code")
    }
    geometry = [
        (len(a ^ b), len(a | b)) for vv in responses.values() for j, a in enumerate(vv) for b in vv[:j]
    ]
    main = dict(
        **common,
        arm=spec["arm"],
        p=spec["p"],
        scaled=int(spec["scaled"]),
        P=cfg["width"] * cfg["height"],
        R=3 * cfg["width"] * cfg["height"],
        bits=8,
        n=n,
        actual=end["n"],
        degree=cfg["degree"],
        port=port,
        layout=cfg["layout"],
        delay=cfg["delay"],
        drive=cfg["drive"],
        s=initial["s"],
        final_s=end["enabled"],
        degree_min=end["degree"][0],
        degree_max=end["degree"][1],
        short=end["short"],
        reached=end["reachable"],
        first_path_us=end["first_path_us"],
        initial=initial["graph"],
        graph=end["graph"],
        eye=end["eye"],
        learned=end["learned"],
        gap=end["gap"],
        sim_us=res["sim_us"],
        test_us=WINDOW,
        queries=len(observations),
        cells=n // 2,
        **dict(totals),
        ties=sum(r["choice"] == -1 for r in observations),
        known=sum(r["bin4"] for r in observations if r["key"] < 4),
        novel=sum(r["bin4"] for r in observations if r["key"] >= 4),
        moved=sum(r["bin4"] for r in observations if r["view"] == 2),
        perturbed=sum(r["bin4"] for r in observations if r["view"] == 3),
        background=sum(r["bin4"] for r in observations if r["view"] == 4),
        baseline=sum(r["bin4"] for r in trajectory if r["stage"] == "pre" and r["view"] == 2),
        pre_n=sum(r["stage"] == "pre" and r["view"] == 2 for r in trajectory),
        late90_us=sorted(raw_latency)[ceil(0.9 * len(raw_latency)) - 1],
        different_input=variants["stimulus"],
        different_current=variants["currents"],
        different_eye=variants["early"],
        different_codes=variants["code"],
        collisions=len(observations) - variants["code"],
        min_hamming=min(x for x, _ in geometry),
        mean_hamming=round(sum(x for x, _ in geometry) / len(geometry), 6),
        dimension=effective([x for v in responses.values() for x in v]),
        quiet=sum(r["total_spikes"] for r in trajectory if r["stage"] == "pause"),
        blank_active=trajectory[-1 if not contexts else -9]["active"],
        pre_motor=len(successful("pre")),
        early_A=len(acquired),
        after_rest=len(acquired & rest),
        retained=len(acquired & final),
        new_B=len((final - {0, 1}) - rest),
        final_B=len(final & {2, 3}),
        final_ids="".join(str(int(i in final)) for i in range(4)),
        acquisition_ids="".join(str(int(i in acquired)) for i in range(2)),
        switches=flips,
        pairs=2 if contexts else 0,
        grown=len(end["born"]),
        **{
            name: lesion.get(name, 0)
            for name in ("cut", "source_spikes", "delay_us", "weight", "inhibitory")
        },
        **record["cost"],
        **{k: record[k] for k in ("stimulus_sha", "schedule_sha", "spikes_sha", "output_sha")},
    )
    return main, trajectory, dict(**common, before=regional(initial), after=regional(end))


def evaluate(folder, bank=None):
    rows, tr, regions = [], [], []
    for spec in load(folder / "manifest.json")["specs"]:
        rec = load(folder / (spec["id"] + ".json.gz"))
        if rec["result"] is None:
            continue
        data = (
            generate(spec["p"], spec["scaled"], spec["family"])
            if bank is None
            else bank[str(spec["family"])]
        )
        if digest(data) != rec["stimulus_sha"] or digest(rec["result"]) != rec["output_sha"]:
            raise ValueError("run integrity failure")
        result, trial, reg = summarize(rec, data)
        rows.append(result)
        tr.extend(trial)
        regions.append(reg)
    csv_write(folder / "trials.csv.gz", tr)
    csv_write(folder / "scores.csv", rows)
    save(folder / "regional.json.gz", regions)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--bank", type=Path)
    args = parser.parse_args()
    evaluate(args.folder, load(args.bank) if args.bank else None)
