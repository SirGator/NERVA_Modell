"""Context can switch a preference only if both isolated responses are distinguishable."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from generalization import native
from observatory import journal
from .inputs import BINARY, PAIRS, calibrate, read
from .study import cosine, experiment, fired, write

VIEWS = ("base", "move")
PAIRS2 = ("im", "mi", "cx", "xc", "wg", "gw")
ITEMS = [s for k in PAIRS for s in (k+" ", " "+k)] + list(PAIRS2)


def capture(guest, folder):
    from generalization import debian
    from observatory import classroom, file_choice as bench

    debian.require_branch(guest)
    meta = dict(snapshot=debian.lab.BASE, iso=(guest / "iso.sha256").read_text().split()[0],
                views={v: debian.VIEWS[v] for v in VIEWS})
    with bench.record(guest, folder, debian.lab.BLANK) as (device, _, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        rng = random.Random(773100)
        for v in VIEWS:
            debian.setup(device, v)
            for item in rng.sample(ITEMS, len(ITEMS)):
                frames = debian.stimulus(device, lambda: debian.snap(take, folder, tmp), item)
                print(journal.compact(dict(view=v, item=item, frames=frames)), file=log, flush=True)
    debian.finish(folder, meta)


def extract(folder, archive):
    from generalization import debian
    meta = debian.verify(folder)
    rows = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
    with TemporaryDirectory() as work, native.process(BINARY, folder, Path(work)) as send:
        for v in VIEWS:
            frames = [r["frames"] for r in rows if r["view"] == v]
            if len({a for a, _ in frames}) != 1 or len({b for _, b in frames}) != len(ITEMS):
                raise ValueError("unstable cursor or repeated effects")
        for r in rows:
            out = send("encode", frames=r["frames"])
            r["stimulus"] = out["stimulus"]
    journal.store(archive, dict(meta=meta, inputs=rows, size=dict(width=out["width"], height=out["height"])))


def run(archive, training, output, workers):
    size, data = read(training)
    doses = calibrate(size, data)
    bundle = json.loads(gzip.decompress(archive.read_bytes()))
    stimuli = {(r["view"], r["item"]): r["stimulus"] for r in bundle["inputs"]}
    if bundle["size"] != size or set(stimuli) != {(v, k) for v in VIEWS for k in ITEMS}:
        raise ValueError("unbalanced pairs")
    arms = ("compact", "compact_gain", "regulated", "rgb", "frozen", "swap", "cut", "matched")
    output.mkdir(parents=True, exist_ok=False)

    def one(case):
        seed, arm = case
        with native.process(BINARY, None, None) as send:
            r = experiment(send, seed, arm, size, data, doses)
            rng = random.Random(73588 + seed)
            results = []
            raw = []
            for v, pair in rng.sample([(v, p) for v in VIEWS for p in PAIRS2], len(VIEWS)*len(PAIRS2)):
                def trial(key, motor=None):
                    send("rest", consolidate=False)
                    w = send("step", stimulus=stimuli[v, key] if key else None, motor=motor, plastic=False)
                    raw.append(dict(view=v, pair=pair, item=key, motor=motor, response=w))
                    return fired(w)

                left, right = trial(pair[0]+" "), trial(" "+pair[1])
                tests = {}
                for mode, i in rng.sample([(m, i) for m in ("cue", "both") for i in (0, 1)], 4):
                    f = trial(pair if mode == "both" else None, PAIRS.index(pair[i]))
                    tests[mode, i] = cosine(f, left) - cosine(f, right)

                def flip(mode):
                    return tests[mode, 0] > 1e-10 and tests[mode, 1] < -1e-10

                results.append(dict(seed=seed, arm=arm, view=v, pair=pair,
                                    distinct=int(bool(left and right and left != right)),
                                    cue=int(flip("cue")), both=int(flip("both")),
                                    strict=int(flip("both") and not flip("cue") and bool(left and right)),
                                    left=round(tests["both", 0], 7), right=round(tests["both", 1], 7),
                                    pre=r["phases"][-1]["state"]["digest"], cut=r.get("lesion", {}).get("cut", 0)))
            if send("inspect") != r["end"]:
                raise ValueError("probe changed weights")
        journal.store(output / f"{seed}-{arm}.json.gz", raw)
        return results

    with ThreadPoolExecutor(workers) as pool:
        rows = [r for result in pool.map(one, [(s, a) for s in range(781, 793) for a in arms]) for r in result]
    for s in range(781, 793):
        group = [r for r in rows if r["seed"] == s and r["arm"] in ("regulated", "cut", "matched")]
        if len({r["pre"] for r in group}) != 1 or len({r["cut"] for r in group if r["arm"] != "regulated"}) != 1:
            raise ValueError("unmatched interruption")
    write(output / "attention.csv", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("training", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--guest", type=Path)
    parser.add_argument("--recording", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.guest:
        capture(args.guest.resolve(), args.recording.resolve())
    if args.recording:
        extract(args.recording, args.archive)
    run(args.archive, args.training, args.output, args.workers)
