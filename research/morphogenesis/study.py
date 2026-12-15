"""One continuous native graph per arm. Full-frame bursts are identical on replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from generalization import native
from observatory import journal
from .capture import KEYS, VIEWS

BINARY = native.BINARY.with_name("morphogenesis")
ARMS = ("frozen", "fixed", "open", "uniform", "left", "right", "swap", "cut", "matched", "thin_new", "thin_old")
TRAIN = ("base", "move", "zoom", "font")
TEST = ("joint", "zoom2")
PAIRS = KEYS[:4]


def read(folder):
    if folder.is_file():
        bundle = json.loads(folder.read_text())
        data = {(r["view"], r["key"]): r["burst"] for r in bundle["inputs"]}
        expected = {(v, k) for v in VIEWS for k in KEYS + "-"}
        if set(data) != expected or len(bundle["inputs"]) != len(expected):
            raise ValueError("unbalanced archived inputs")
        if any(bool(counts) != (k != "-") for (_, k), counts in data.items()):
            raise ValueError("unexpected activity in archived inputs")
        return data
    # The full guest laboratory has additional dependencies. Keep replay
    # of the compact recordings independent of the experiment environment.
    from generalization import debian
    debian.verify(folder)
    rows = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
    frames = {(r["view"], r["key"]): r["frames"] for r in rows}
    keys = {(v, k) for v in VIEWS for k in KEYS + "-"}
    if set(frames) != keys or len(rows) != len(keys):
        raise ValueError("unbalanced capture")
    actions = map(json.loads, (folder / "actions.jsonl").read_text().splitlines())
    taps = [a["values"] for a in actions if a["origin"] == "demonstrator" and a["values"]]
    if taps != [[r["key"]] for r in rows if r["key"] != "-"]:
        raise ValueError("keystrokes differ from recording")
    for v in VIEWS:
        pre, post = zip(*(frames[v, k] for k in KEYS + "-"))
        if len(set(pre)) != 1 or len(set(post)) != len(KEYS)+1 or frames[v, "-"][0] != frames[v, "-"][1]:
            raise ValueError("unstable screen or missing effect")
    with TemporaryDirectory() as work, native.process(native.BINARY, folder, Path(work)) as send:
        return {(v, k): send("encode", frames=pair)["burst"] for (v, k), pair in frames.items()}


def develop(send, seed, arm, bursts, fast=False, follow=False, *, reverse=False, freeze_second=False):
    """Advance one graph through B. A probe changes activity, but cannot change synapses."""
    born = arm in ("born", "interrupt")
    layout = "local" if born else arm
    if layout not in ("fixed", "open", "uniform", "right", "local", "centered"):
        layout = "left"
    rng = random.Random(seed + 192583)
    initial = send("start", seed=seed, layout=layout, fast=fast)
    record = (dict(initial=initial["digest"], start=send("topology")) if follow
              else dict(initial=initial))

    def step(**kwargs):
        return send("window", plastic=kwargs.pop("plastic", arm != "frozen"), **kwargs)

    def block(indices, plastic):
        return [step(visual=bursts[view, PAIRS[m]], motor=m ^ int(arm == "swap"), plastic=plastic)
                for _ in range(3) for view in TRAIN for m in rng.sample(indices, 2)]

    record["noise"] = [step(noise=rng.sample(range(512), 48)) for _ in range(6)]
    first, second = ([2, 3], [0, 1]) if reverse else ([0, 1], [2, 3])
    record["sensory"] = [step(visual=bursts["base", PAIRS[m]]) for m in first]
    record["a"] = block(first, arm != "frozen")
    if not follow:
        record["middle"] = send("inspect")
    record["before"] = [step(motor=i, plastic=False) for i in range(4)]
    if follow:
        record["mid"] = send("topology")
    if born:
        record["birth"] = send("extend")
    record["b"] = block(second, arm != "frozen" and not freeze_second)
    record["end"] = send("topology" if follow else "inspect")
    if arm == "interrupt":
        record["cut"] = send("interrupt_return")
    if arm in ("cut", "matched", "thin_new", "thin_old"):
        record["lesion"] = send("cut", grown=arm in ("cut", "thin_new"),
                                equal_mass=arm.startswith("thin"))
    return record, step


def run(seed, arm, bursts, output, fast):
    with native.process(BINARY, None, None) as send:
        record, step = develop(send, seed, arm, bursts, fast)
        record["after"] = [step(motor=i, plastic=False) for i in range(4)]
        record["quiet"] = step(visual=bursts["base", "-"], plastic=False)
        record["visual"] = {v: {k: step(visual=bursts[v, k], plastic=False)
                                for k in KEYS} for v in VIEWS}
    journal.store(output / f"{seed}-{arm}.json.gz", record)
    return score(seed, arm, record)


def fired(trial, low=0, high=512):
    return {i for t, i in trial["spikes"] if low <= i < high and t < 16_000}


def margin(overlaps, i):
    return overlaps[i] - max(n for j, n in enumerate(overlaps) if i != j)


def score(seed, arm, record):
    start, mid, end = [record[k] for k in ("initial", "middle", "end")]
    if any(s["count"] != 8192 for s in (start, mid, end)) or start["grown"]:
        raise ValueError("unexpected fan-in")
    stocks, grown = end["stocks"], end["grown"]
    spent = sum(s["spent"] for s in stocks)
    if stocks:
        if sum(s["remaining"] - s["refilled"] for s in stocks) + spent != 12:
            raise ValueError("supply imbalance")
        if spent < len(grown):
            raise ValueError("unfunded contacts")
    lesion = record.get("lesion", {})
    trials = record["noise"] + record["sensory"] + record["a"] + record["b"]
    row = dict(seed=seed, arm=arm, initial=start["digest"], final=end["digest"],
               spent=spent, denied=sum(s["denied"] for s in stocks), missed=end["missed"],
               grown=len(grown), left=sum(post % 8 < 4 for _, _, post, _ in grown),
               survived=len({e[0] for e in mid["grown"]} & {e[0] for e in grown}),
               cut=lesion.get("count", 0), mass=round(lesion.get("mass", 0.), 4),
               spikes=sum(len(t["spikes"]) for t in trials),
               late=sum(t >= 56_000 for w in trials for t, _ in w["spikes"]),
               quiet=len(record["quiet"]["spikes"]))
    visual = record["visual"]
    measured = {v: [fired(visual[v][k], 192) for k in KEYS] for v in VIEWS}
    electrodes = {v: [set(visual[v][k]["electrodes"]) for k in KEYS] for v in VIEWS}
    if any(len(x) != 24 for sets in electrodes.values() for x in sets):
        raise ValueError("unequal sensory doses")
    for phase in ("before", "after"):
        predictions = [fired(w, 64, 192) for w in record[phase]]
        row[phase + "_active"] = sum(map(len, predictions))
        for v in ("base", *TEST):
            gaps = [margin([len(p & target) for target in electrodes[v][:4]], i)
                    for i, p in enumerate(predictions)]
            row[phase + "_" + v] = "".join("1" if g > 0 else "0" for g in gaps)
            row[phase + "_" + v + "_gap"] = sum(gaps)
            if v == "base":
                row[phase + "_reversed"] = "".join(
                    "1" if margin([len(p & target) for target in electrodes[v][:4]], i ^ 1) > 0 else "0"
                    for i, p in enumerate(predictions))
    for v in TEST:
        for name, responses in (("fixed", electrodes), ("internal", measured)):
            gaps = [margin([len(target & old)**2 / max(1, len(old)) for old in responses["base"]], i)
                    for i, target in enumerate(responses[v])]
            row[name + "_" + v] = "".join("1" if g > 0 else "0" for g in gaps)
        row["responsive_" + v] = len(set.union(*measured[v]))
    # Unique preferred stimulus on the base view must survive both unseen transformations.
    stable = []
    for group in zip(measured["base"], measured["joint"], measured["zoom2"]):
        i = len(stable)
        stable.append(set.intersection(*group).difference(
            *(s for v in ("base", *TEST) for j, s in enumerate(measured[v]) if i != j)))
    row["selective"] = sum(map(len, stable))
    row["selective_keys"] = sum(bool(g) for g in stable)
    return row


def verify(rows):
    for seed in sorted({r["seed"] for r in rows}):
        arms = {r["arm"]: r for r in rows if r["seed"] == seed}
        if len({r["initial"] for r in arms.values()}) != 1:
            raise ValueError("unmatched start")
        if arms["frozen"]["initial"] != arms["frozen"]["final"] or arms["fixed"]["grown"]:
            raise ValueError("unexpected learning")
        if len({arms[a]["final"] for a in ("left", "cut", "matched", "thin_new", "thin_old")}) != 1:
            raise ValueError("different pre-intervention graphs")
        if abs(arms["thin_new"]["mass"] - arms["thin_old"]["mass"]) > .00011:
            raise ValueError("unequal mass")
        if len({arms[a]["cut"] for a in ("cut", "matched", "thin_new", "thin_old")}) != 1:
            raise ValueError("unequal cut")


def write(path, rows):
    verify(rows)
    with path.open("x") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def study(folder, output, seeds, fast=False):
    bursts = read(folder)
    output.mkdir(mode=0o700)
    keys = [(seed, arm) for seed in seeds for arm in ARMS]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(lambda p: run(*p, bursts, output, fast), keys))
    write(output / "tissue.csv", rows)
    files = (BINARY, native.BINARY, Path(__file__), folder if folder.is_file() else folder / "meta.json", output / "tissue.csv")
    journal.store(output / "meta.json", dict(fast=fast, seeds=list(seeds),
                  hashes={p.name: journal.fingerprint(p) for p in files}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--fast", action="store_true")
    args = parser.parse_args()
    study(args.folder, args.output, range(1, 4) if args.pilot else range(101, 117), args.fast)
