"""E6d. Matched offline order and continuation measurements."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import tempfile

from observatory import journal
from .audit import require
from .context_order import fragments, probe, assess
from .context_scale import (PRACTICE, WIRING, WIDTHS, calibration, initialize, recording,
                            replay, retained, screens)
from .sequence import pulses


def pairs(binary, learned, triples, inputs, table):
    records = []
    with pulses(binary, learned, freeze=True, context=True, block="normalize") as (query, _):
        for a,x,c in triples:
            item = dict(third=c["sent"], rows=[a["i"], x["i"]])
            for gap in (600,1200):
                item[gap] = dict(original=probe(query, (a,x), inputs, table, gap),
                                 swapped=probe(query, (x,a), inputs, table, gap))
            records.append(item)
    return records


def measure(parent, folder, binary, dest, jobs):
    # The binary used for the recordings and the one under test are distinct.
    root = folder.parent
    meta, table, rows, _ = recording(parent, folder, root/"echo-c")
    seed = meta["seed"]
    require(meta.get("normalize") and seed in (7621,7623), "expected E6c material")
    base = json.loads((root/f"scale-{seed}"/"results.json").read_text())
    require(base["journal"] == meta["hashes"]["journal.jsonl"], "E6c journal changed")
    by_key = {(r["width"],r["seed"]): r for r in base["measurements"] if r["tau"] == 300}
    train = calibration(parent)
    old = list(journal.entries(parent))[208:]
    triples = fragments(rows)
    with tempfile.TemporaryDirectory() as work:
        here = Path(work)
        previous = screens(parent, train+old, here/"prior")
        inputs = screens(folder, rows, here/"current")

        def experiment(params):
            width, wiring, asymmetric = params
            name = f"{seed}-n{width}-s{wiring}-"+("unequal" if asymmetric else "equal")
            initial, learned = [here/(name+f"-{s}.nvm") for s in ("initial","learned")]
            before = initialize(binary, initial, width, wiring, 300, train, previous,
                                asymmetric=asymmetric)
            practice = []
            with pulses(binary, initial, save=learned, context=True) as (query, _):
                for r in rows[:PRACTICE]:
                    frame = query(inputs[r["before"]], inputs[r["after"]], r["copy"],
                                  r["net"]["end"]-r["net"]["start"]+1)
                    practice.append(frame)
            checkpoint = journal.fingerprint(learned)
            tests, traces, _ = replay(binary, learned, table, rows[PRACTICE:], inputs, block="normalize")
            blocked, cuts, _ = replay(binary, learned, table, rows[PRACTICE:], inputs, block="context")
            prior = retained(binary, learned, table, old, previous, block="normalize")
            reference = by_key[width,wiring]
            if not asymmetric:
                require(before == reference["sha_initial"] and checkpoint == reference["sha_learned"]
                        and tests == reference["scores"] and prior == reference["retained"],
                        "symmetric E6c reference changed")
            require(blocked == reference["blocked"], "blocked trajectories changed")
            records = pairs(binary, learned, triples, inputs, table)
            order = assess(records)
            result = dict(name=name, material=seed, wiring=wiring, width=width, asymmetric=asymmetric,
                          initial=before, checkpoint=checkpoint, scores=tests, blocked=blocked,
                          retained=prior, order=order, context_edges=practice[-1]["context_edges"])
            raw = dest/(name+".json.gz")
            journal.store(raw,dict(measurements=result, training=practice, tests=traces,
                                   blocked=cuts, pairs=records))
            result["sha256"] = journal.fingerprint(raw)
            print(name, [r["prefix6"] for r in tests.values()], order[600]["same_choice"],flush=True)
            return result

        plan = [(width,wiring,asym) for width in reversed(WIDTHS[1:])
                for wiring in WIRING for asym in (True,False)]
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            measurements = list(pool.map(experiment, plan))
        journal.store(dest/f"results-{seed}.json",
                      dict(measurements=measurements, binary=journal.fingerprint(binary),
                           journal=base["journal"], material=seed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    os.umask(0o077)
    args.dest.mkdir(parents=True, exist_ok=True)
    measure(args.parent, args.folder, args.binary.resolve(), args.dest, args.jobs)
