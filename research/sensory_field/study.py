"""Paired development with an unchanged native process across A, B and C."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import random

from generalization import native
from observatory import journal
from .capture import KEYS, TRAIN, TEST
from .inputs import BINARY, PAIRS, calibrate, read, setup

ARMS = ("compact", "compact_gain", "rgb", "regulated", "fixed_eye", "frozen", "swap",
        "freeze_bc", "no_rest", "wide", "born", "cut", "matched")
PROBES = ("base", *TEST)


def experiment(send, seed, arm, size, data, doses):
    rng = random.Random(seed + 73735)
    start = send("start", setup=setup(seed, arm, size, doses))
    record = dict(seed=seed, arm=arm, start=start, phases=[])
    learn = not arm.endswith("frozen")
    record["noise"] = [send("step", noise=rng.sample(range(512), 48), plastic=learn) for _ in range(6)]
    record["exposure"] = [send("step", stimulus=data["base", k], plastic=learn) for k in PAIRS[:2]]

    def probe():
        before = send("inspect")
        motor = [send("step", motor=m, plastic=False) for m in range(6)]
        image = [send("step", stimulus=data["base", k], plastic=False) for k in PAIRS]
        if before != send("inspect"):
            raise ValueError("frozen probe altered contacts")
        return dict(state=before, motor=motor, image=image)

    record["before"] = probe()
    for block in range(3):
        if block == 1 and arm == "born":
            record["extension"] = send("extend")
        plastic = learn and (block == 0 or arm != "freeze_bc")
        indices = [2*block, 2*block+1]
        training = [send("step", stimulus=data[v, PAIRS[m]], motor=m ^ int(arm == "swap"), plastic=plastic)
                    for _ in range(3) for v in TRAIN for m in rng.sample(indices, 2)]
        rest = [send("rest", consolidate=plastic and arm != "no_rest") for _ in range(3)]
        record["phases"].append(dict(training=training, rest=rest, **probe()))
    if arm in ("cut", "matched"):
        record["lesion"] = send("interrupt", descending=arm == "cut")
    record["end"] = send("inspect")
    record["quiet"] = send("step", stimulus=data["base", "-"], plastic=False)
    # Interleave presentation order. History may persist even across frozen probes.
    order = rng.sample([(v, k) for v in PROBES for k in KEYS], len(PROBES)*len(KEYS))
    visual = {v: {} for v in PROBES}
    for v, k in order:
        visual[v][k] = send("step", stimulus=data[v, k], plastic=False)
    record["visual"] = visual
    record["context"] = [
        dict(view=v, key=k, match=m == PAIRS.index(k),
             response=send("step", stimulus=data[v, k], motor=m, plastic=False))
        for v in ("base", "joint") for i, k in enumerate(PAIRS) for m in rng.sample([i, i ^ 1], 2)]
    if send("inspect") != record["end"]:
        raise ValueError("measurement changed weights")
    return record


def fired(trial, low=320, high=512, start=2500, stop=16000):
    return {i for t, i in trial["spikes"] if low <= i < high and start <= t < stop}


def cosine(a, b):
    return len(a & b) / max(1, (len(a) * len(b)) ** .5)


def hit(query, gallery, i):
    return int(cosine(query, gallery[i]) > max(cosine(query, a)
               for j, a in enumerate(gallery) if j != i) + 1e-10)


def preference(patterns):
    # A cell must answer exactly one key and the same one in every view.
    selective = []
    for group in patterns.values():
        selective.append({(cell, i) for i, x in enumerate(group)
                          for cell in x if sum(cell in y for y in group) == 1})
    return len(set.intersection(*selective))


def score(record):
    seed, arm = record["seed"], record["arm"]
    start, end = record["start"], record["end"]
    phases = record["phases"]
    if arm.endswith("frozen") and start != end:
        raise ValueError("learning in frozen group")
    if arm == "freeze_bc" and phases[0]["state"] != end:
        raise ValueError("learning after A in control")
    if end["edges"] != end["cells"] * 16 or not min(start["up"], start["down"]):
        raise ValueError("unexpected graph")
    cut = record.get("lesion", {})
    trials = [w for p in phases for w in p["training"]]
    row = dict(seed=seed, arm=arm, initial=start["digest"], pre=phases[-1]["state"]["digest"],
               final=end["digest"], contacts=end["afferents"], grown=end["spent"],
               cut=cut.get("cut", 0), mass=round(cut.get("mass", 0.), 5),
               spikes=sum(len(w["spikes"]) for w in trials),
               late=sum(t >= 56000 for w in trials for t, _ in w["spikes"]),
               rest=sum(len(w["spikes"]) for p in phases for w in p["rest"]),
               blank=len(record["quiet"]["spikes"]))
    top = 320 if arm == "wide" else 192

    def eye(w):
        if arm in ("delayed", "delay_frozen"):
            return {i for t, i in w["spikes"] if 64 <= i < top and t == 2500 + 1000*(i % 4)}
        return fired(w, 64, top, 2500, 2501)

    for name, stage in zip("0ABC", [record["before"], *phases], strict=True):
        gallery = [eye(w) for w in stage["image"]]
        for tag, horizon in (("fast", 2101), ("full", 16000)):
            predictions = [fired(w, 64, top, 1100, horizon) for w in stage["motor"]]
            row[tag+name] = "".join(str(hit(q, gallery, i)) for i, q in enumerate(predictions))
            row[tag+name+"_active"] = sum(map(len, predictions))
    vis = record["visual"]
    for tag, readout in (("eye", eye), ("tissue", fired)):
        patterns = {v: [readout(vis[v][k]) for k in KEYS] for v in PROBES}
        row[tag+"_selective"] = preference(patterns)
        for v in PROBES:
            group = patterns[v]
            row[tag+"_"+v] = "".join(str(hit(q, patterns["base"], i)) for i, q in enumerate(group))
            row[tag+"_"+v+"_active"] = sum(map(len, group))
            row[tag+"_"+v+"_silent"] = sum(not q for q in group)
        row[tag+"_seen"] = sum(row[tag+"_"+v][:6].count("1") for v in TEST)
        row[tag+"_new"] = sum(row[tag+"_"+v][6:].count("1") for v in TEST)
    tests = [vis[v][k] for v in TEST for k in KEYS]
    row["saturated"] = sum(len(fired(w)) >= 173 for w in tests)
    row["silent"] = sum(not fired(w) for w in tests)
    row["late_only"] = sum(not fired(w, stop=5501) and bool(fired(w)) for w in tests)
    row["born_active"] = sum(len(fired(w, 512, 576)) for g in vis.values() for w in g.values())
    for tag, match in (("same", True), ("other", False)):
        obs = [c for c in record["context"] if c["match"] == match]
        row[tag] = round(sum(cosine(fired(c["response"]), fired(vis[c["view"]][c["key"]]))
                             for c in obs) / len(obs), 7)
    return row


def verify(rows):
    for seed in {r["seed"] for r in rows}:
        group = {r["arm"]: r for r in rows if r["seed"] == seed}
        if len({r["initial"] for r in group.values()}) != 1:
            raise ValueError("unmatched initial states")
        if "cut" in group and "matched" in group:
            if len({group[a]["pre"] for a in ("cut", "matched", "regulated")}) != 1:
                raise ValueError("unequal histories before intervention")
            if group["cut"]["cut"] != group["matched"]["cut"] or not group["cut"]["cut"]:
                raise ValueError("unmatched interventions")


def write(path, rows):
    with path.open("x") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(archive, output, seeds, workers, arms=ARMS, reference=None):
    size, data = read(archive)
    doses = calibrate(size, data, ("branched", "repeated") if "repeated" in arms else ("regular", "wide"))
    if reference is not None:
        doses["original"] = calibrate(*read(reference))["regular"]
    output.mkdir(parents=True, exist_ok=False)
    journal.store(output / "meta.json", dict(doses=doses, archive=journal.fingerprint(archive),
                  native=journal.fingerprint(BINARY), source=journal.fingerprint(Path(__file__))))

    def one(case):
        seed, arm = case
        with native.process(BINARY, None, None) as send:
            record = experiment(send, seed, arm, size, data, doses)
        journal.store(output / f"{seed}-{arm}.json.gz", record)
        return score(record)

    with ThreadPoolExecutor(workers) as pool:
        rows = list(pool.map(one, [(s, a) for s in seeds for a in arms]))
    verify(rows)
    write(output / "scores.csv", rows)


def replay(folder):
    rows = [score(json.loads(gzip.decompress(p.read_bytes()))) for p in sorted(folder.glob("*.json.gz"))]
    verify(rows)
    with (folder / "scores.csv").open() as f:
        old = list(csv.DictReader(f))
    if sorted([dict((k, str(v)) for k, v in r.items()) for r in rows], key=str) != sorted(old, key=str):
        raise ValueError("saved scores differ from spikes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(741, 757)))
    parser.add_argument("--workers", type=int, default=4)
    series = parser.add_mutually_exclusive_group()
    series.add_argument("--follow", action="store_true")
    series.add_argument("--branches", action="store_true")
    series.add_argument("--confirm", action="store_true")
    series.add_argument("--controls", action="store_true")
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    arms = ("compact", "compact_gain", "regulated", "frozen", "delayed", "delay_frozen") if args.follow else ARMS
    if args.branches:
        arms = ("branched", "branched_frozen", "repeated", "repeated_frozen", "repeated_fixed_eye", "repeated_no_gain")
    if args.confirm:
        arms = tuple("repeated"+a+b for a in ("", "_no_gain") for b in ("", "_frozen", "_fixed_eye"))
    if args.controls:
        arms = ("compact", "compact_gain", "regulated")
    if args.reference:
        if not args.follow:
            parser.error("--reference requires --follow")
        arms += ("original_dose",)
    run(args.archive, args.output, args.seeds, args.workers, arms, args.reference)
    replay(args.output)
