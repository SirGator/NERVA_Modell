"""Fresh seeds for the temporal readout and extension of the native tissue."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path

from observatory import journal
from generalization import native
from .study import BINARY, PAIRS, TEST, develop, read, margin

ARMS = ("left", "swap", "local", "centered", "born", "interrupt")


def run(seed, arm, bursts, output):
    with native.process(BINARY, None, None) as send:
        record, step = develop(send, seed, arm, bursts, follow=True)
        record["after"] = [step(motor=i, plastic=False) for i in range(4)]
        record["visual"] = {v: [step(visual=bursts[v, k], plastic=False)["electrodes"]
                                for k in PAIRS] for v in ("base", *TEST)}
    journal.store(output / f"{seed}-{arm}.json.gz", record)
    return score(seed, arm, record)


def score(seed, arm, record):
    end = record["end"]
    if end["edges"] != end["cells"] * 16:
        raise ValueError("budget changed")
    if "birth" in record:
        birth = record["birth"]
        if birth["return"] or birth["stocks"] != record["mid"]["stocks"]:
            raise ValueError("non-local change at birth")
    if record.get("cut", {}).get("return", 0):
        raise ValueError("return path still enabled")
    row = dict(seed=seed, arm=arm, initial=record["initial"], cells=end["cells"],
               connected=int(all(record[k]["connected"] for k in ("start", "mid", "end"))),
               feed=end["feed"], back=end["return"], spent=sum(s[0] for s in end["stocks"]),
               late_cells=len({i for w in record["b"] for _, i in w["spikes"] if i >= 512}),
               late_probe=len({i for w in record["after"] for _, i in w["spikes"] if i >= 512}))
    for phase in ("before", "after"):
        for gate, limit in (("first", 2101), ("full", 16000)):
            predictions = [{i for t, i in w["spikes"] if 64 <= i < 192 and t < limit}
                           for w in record[phase]]
            row[f"{phase}_{gate}_active"] = sum(map(len, predictions))
            for v, electrodes in record["visual"].items():
                gaps = [margin([len(set(e) & p) for e in electrodes], i)
                        for i, p in enumerate(predictions)]
                row[f"{phase}_{gate}_{v}"] = "".join("1" if g > 0 else "0" for g in gaps)
    return row


def study(folder, output):
    bursts = read(folder)
    seeds = range(201, 217)
    keys = [(seed, arm) for seed in seeds for arm in ARMS]
    output.mkdir(mode=0o700)
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(lambda p: run(*p, bursts, output), keys))
    for seed in seeds:
        arms = {r["arm"]: r for r in rows if r["seed"] == seed}
        if len({r["initial"] for r in arms.values()}) != 1:
            raise ValueError("unmatched start")
        for key in ("feed", "back", "spent", "late_cells"):
            if arms["born"][key] != arms["interrupt"][key]:
                raise ValueError("unmatched continuation")
    with (output / "timing.csv").open("x") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    files = (BINARY, native.BINARY, Path(__file__), folder if folder.is_file() else folder / "meta.json", output / "timing.csv")
    journal.store(output / "meta.json", dict(seeds=list(seeds),
                  hashes={p.name: journal.fingerprint(p) for p in files}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    study(args.folder, args.output)
