"""Paired causal motion assay on actual captured Blender receptor pairs."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from subprocess import check_output, run

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[3]
RESULTS = HERE / "results"
STIMULI = HERE.parent / "results/stimuli.json"
OBSERVER = HERE.parent / "results/observer.json"
ARCHIVE = RESULTS / "observations.json.gz"
SUMMARY = RESULTS / "summary.json"
BINARY = RESEARCH / "target/release/nerva-active-blender-motion"
MODES = ("intact", "cut_before", "cut_after", "delayed_after", "permuted_after", "reversed")
QUIET = ("cut_before", "cut_after", "delayed_after")
KEY_FIELDS = ("scene", "condition", "pose", "key")
WIDTH, HEIGHT, CHANNELS = 32, 20, 6


def index(row):
    return tuple(row[key] for key in KEY_FIELDS)


def load_corpus(stimuli, observer):
    stimulus = runner.load(stimuli)
    gold = runner.load(observer)
    require(stimulus["grid"] == {"width": WIDTH, "height": HEIGHT, "channels": CHANNELS},
            "different retinal geometry")
    picked = {index(row): row for row in stimulus["rows"]}
    observed = {index(row): row for row in gold["rows"]}
    require(len(picked) == len(stimulus["rows"]) and len(observed) == len(gold["rows"])
            and set(picked) == set(observed), "physical pairs do not match external observations")
    require(gold["camera"]["resolution"] == [1280, 800], "wrong physical marker pixel resolution")
    rows = []
    for key in sorted(picked):
        row, target = picked[key], observed[key]
        require(all(row[k] == target[k] for k in ("split", "before_sha256", "after_sha256")),
                "frames do not match observed marker measurements")
        require(target["retinal_direction"] in (-1, 0, 1), "invalid physical signed motion")
        if row["condition"] == "translation":
            expected = {"left": 1, "right": -1, "wait": 0}[row["key"]]
            require(target["retinal_direction"] == expected, "marker direction disagrees with camera motion")
        rows.append((row, target))
    scenes, poses, hashes = ({} for _ in range(3))
    for split in ("pilot", "holdout"):
        group = [row for row, _ in rows if row["split"] == split]
        require(group, "missing spatial holdout or pilot")
        scenes[split] = {row["scene"] for row in group}
        poses[split] = {row["pose"] for row in group}
        hashes[split] = {row["before_sha256"] for row in group}
    separated = all(not (table["pilot"] & table["holdout"]) for table in (scenes, poses, hashes))
    require(separated, "retinal presentation is not independently held out")
    return rows


def measure(binary, stimuli, observer):
    corpus = load_corpus(stimuli, observer)
    sources = (Path(__file__), HERE / "PLAN.md", HERE / "Cargo.toml", HERE / "Cargo.lock",
               *sorted((HERE / "src").glob("*.rs")))
    manifest = {str(path.relative_to(RESEARCH)): checksum(path) for path in sources}
    artifact = {"binary": checksum(binary), "stimuli": checksum(stimuli), "observer": checksum(observer),
                "model": check_output(["git", "rev-parse", "HEAD"], cwd=RESEARCH, text=True).strip(),
                "core": check_output(["git", "rev-parse", "HEAD"], cwd=RESEARCH.parents[1] / "NERVA", text=True).strip()}

    def evaluate(mode):
        swapped = mode == "reversed"
        before, after = ("after", "before") if swapped else ("before", "after")
        pairs = [{"before": row[before], "after": row[after]} for row, _ in corpus]
        payload = {"mode": "intact" if swapped else mode, "pairs": pairs}
        process = run([binary], input=json.dumps(payload), capture_output=True, text=True, timeout=360)
        require(process.returncode == 0, f"{mode} native measurement failed: {process.stderr}")
        return mode, json.loads(process.stdout)

    with ThreadPoolExecutor(max_workers=2) as pool:
        native = dict(pool.map(evaluate, MODES))
    require(all(artifact[key] == checksum(path) for key, path in
                (("binary", binary), ("stimuli", stimuli), ("observer", observer))), "artifact changed during run")
    require(manifest == {str(path.relative_to(RESEARCH)): checksum(path) for path in sources},
            "native or external analysis source changed")
    return {"build": artifact, "sources": manifest, "keys": [list(index(row)) for row, _ in corpus],
            "native": native}


def carriers(pulses):
    return {address for _, address in pulses}


def local_event(spike):
    x, y, colour, dx = (spike[key] for key in ("x", "y", "channel", "dx"))
    require(0 <= x < WIDTH and 0 <= x + dx < WIDTH and 0 <= y < HEIGHT
            and 0 <= colour < CHANNELS and abs(dx) in (1, 2), "invalid native pair identity")
    return x, y, colour, dx


def reverse(event):
    x, y, colour, dx = event
    return x + dx, y, colour, -dx


def evidence(trial, before, after):
    require(trial["before"] == [[3500, i] for i in sorted(carriers(before))]
            and trial["after"] == [[11500, i] for i in sorted(carriers(after))],
            "native temporal sampling lost signed receptor addresses")
    pairs = {local_event(spike) for spike in trial["paired"]}
    output = {local_event(spike) for spike in trial["evidence"]}
    require(len(pairs) == len(trial["paired"]) and len(output) == len(trial["evidence"]),
            "multiple spikes in a one-shot directional pair")
    require(all(spike["time_us"] == 12_100 for spike in trial["paired"])
            and all(spike["time_us"] == 12_500 for spike in trial["evidence"]),
            "unexpected local pairing or veto timestamp")
    require(output == {event for event in pairs if reverse(event) not in pairs},
            "native local veto differs from its paired spikes")
    return output


def direction(predicted):
    signed = sum(1 if event[3] > 0 else -1 for event in predicted)
    return (1 if signed > 0 else -1) if predicted and abs(signed) * 10 >= len(predicted) else 0


def regional(predicted, marker, truth):
    before_x, before_y = marker["before_px"]
    after_x, after_y = marker["after_px"]
    emitted = Counter()
    for x, y, _, dx in predicted:
        if dx * truth <= 0:
            continue
        sx, sy, tx = 40 * (x + .5), 40 * (y + .5), 40 * (x + dx + .5)
        if max(abs(sx - before_x), abs(sy - before_y), abs(tx - after_x), abs(sy - after_y)) <= 100:
            emitted[abs(dx)] += 1
    total = sum(emitted.values())
    return {"by_offset": {str(i): emitted[i] for i in (1, 2)}, "large_fraction": emitted[2] / total if total else None,
            "physical_dx_cells": abs(marker["dx_px"]) / 40.}


def summarize(bundle, corpus):
    require(bundle["keys"] == [list(index(row)) for row, _ in corpus], "recorded stimulus order differs")
    native = bundle["native"]
    require(set(native) == set(MODES), "missing paired mode")
    inventory = {tuple(run[key] for key in ("cells", "contacts", "width", "height", "channels"))
                 for run in native.values()}
    require(len(inventory) == 1, "intervention changed cell, synapse or receptor budget")
    cells, contacts, *_ = inventory.pop()
    require(all(len(run["trials"]) == len(corpus) for run in native.values()), "missing native trial")
    rows = []
    counts = Counter()
    groups = {}
    near_faster, regional_cases = 0, 0
    for i, (row, observed) in enumerate(corpus):
        modes = {}
        for mode, run in native.items():
            reverse_order = mode == "reversed"
            before, after = ("after", "before") if reverse_order else ("before", "after")
            modes[mode] = evidence(run["trials"][i], row[before], row[after])
        predicted = {mode: direction(output) for mode, output in modes.items()}
        quiet = all(not modes[mode] for mode in QUIET)
        reversed_exact = {reverse(event) for event in modes["intact"]} == modes["reversed"]
        counts["temporal_controls_silent"] += quiet
        counts["reversed_exact"] += reversed_exact
        truth = observed["retinal_direction"]
        if row["key"] == "wait":
            counts["physically_unchanged"] += 1
            counts["unchanged_byte_equal"] += row["before_sha256"] == row["after_sha256"]
            counts["unchanged_silent"] += not modes["intact"]
        else:
            group = groups.setdefault((row["split"], row["condition"]), Counter())
            group["trials"] += 1
            for mode in ("intact", "permuted_after"):
                group[mode] += predicted[mode] == truth and truth != 0
        record = {"key": list(index(row)), "split": row["split"], "truth": truth, "direction": predicted,
                  "counts": {mode: len(output) for mode, output in modes.items()},
                  "intact_by_dx": {str(d): sum(event[3] == d for event in modes["intact"]) for d in (-2, -1, 1, 2)},
                  "temporal_controls_silent": quiet, "reversed_exact": reversed_exact}
        if row["split"] == "holdout" and row["condition"] == "translation" and truth:
            record["markers"] = {name: regional(modes["intact"], marker, truth)
                                 for name, marker in observed["markers"].items()}
            fractions = {name: region["large_fraction"] for name, region in record["markers"].items()}
            if len(fractions) == 2 and all(value is not None for value in fractions.values()):
                regional_cases += 1
                near = observed["near"]
                far = next(name for name in fractions if name != near)
                near_faster += fractions[near] > fractions[far]
        rows.append(record)
    heldout = groups["holdout", "translation"]
    passed = (5 * heldout["intact"] >= 4 * heldout["trials"]
              and 5 * (heldout["intact"] - heldout["permuted_after"]) >= heldout["trials"]
              and counts["temporal_controls_silent"] == counts["reversed_exact"] == len(rows)
              and counts["physically_unchanged"] == counts["unchanged_silent"])
    return {"passed": passed, "cells": cells, "contacts": contacts, "controls": counts,
            "groups": {" / ".join(key): value for key, value in groups.items()},
            "regional_near_larger": {"cases": regional_cases, "near_larger": near_faster}, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("record", "verify", "replay"))
    parser.add_argument("--stimuli", type=Path, default=STIMULI)
    parser.add_argument("--observer", type=Path, default=OBSERVER)
    parser.add_argument("--binary", type=Path, default=BINARY)
    options = parser.parse_args()
    stimuli = options.stimuli.resolve()
    observer = options.observer.resolve()
    corpus = load_corpus(stimuli, observer)
    if options.op == "record":
        require(not ARCHIVE.exists() and not SUMMARY.exists(), "preserve the first native assay")
        bundle = measure(options.binary.resolve(), stimuli, observer)
        report = summarize(bundle, corpus)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, bundle)
        runner.save(SUMMARY, report)
    else:
        bundle = runner.load(ARCHIVE)
        require(bundle["build"]["stimuli"] == checksum(stimuli)
                and bundle["build"]["observer"] == checksum(observer), "different independent physical evidence")
        report = summarize(bundle, corpus)
        require(report == runner.load(SUMMARY), "archived counts differ")
        if options.op == "replay":
            rerun = measure(options.binary.resolve(), stimuli, observer)
            require(all(rerun[k] == bundle[k] for k in ("sources", "keys", "native")), "native replay changed")
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}, indent=2))


if __name__ == "__main__":
    main()
