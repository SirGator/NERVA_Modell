"""Causal downstream transfer and held-out relative-speed contrast."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from subprocess import check_output, run

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..native import study as front

HERE = Path(__file__).resolve().parent
RESEARCH = front.RESEARCH
BINARY = RESEARCH / "target/release/nerva-active-blender-motion-downstream"
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SUMMARY = RESULTS / "summary.json"
MODES = ("intact", "cut_to_pools", "cut_fast", "cut_slow", "cut_after")
UPSTREAM_FIELDS = ("before", "after", "paired", "evidence")


def measure(binary, stimuli, observer, native_archive):
    corpus = front.load_corpus(stimuli, observer)
    sources = (Path(__file__), HERE / "PLAN.md", HERE / "Cargo.toml", HERE / "Cargo.lock",
               *sorted((HERE / "src").glob("*.rs")), Path(front.__file__), front.HERE / "src/graph.rs")
    hashes = {str(path.relative_to(RESEARCH)): checksum(path) for path in sources}
    artifact = {"binary": checksum(binary), "stimuli": checksum(stimuli), "observer": checksum(observer),
                "native_archive": checksum(native_archive),
                "model": check_output(["git", "rev-parse", "HEAD"], cwd=HERE, text=True).strip(),
                "core": check_output(["git", "rev-parse", "HEAD"], cwd=RESEARCH.parents[1] / "NERVA", text=True).strip()}
    pairs = [{"before": row["before"], "after": row["after"]} for row, _ in corpus]

    def evaluate(mode):
        payload = {"mode": mode, "pairs": pairs}
        process = run([binary], input=json.dumps(payload), capture_output=True, text=True, timeout=360)
        require(process.returncode == 0, f"{mode}: {process.stderr}")
        return mode, json.loads(process.stdout)

    with ThreadPoolExecutor(max_workers=2) as pool:
        native = dict(pool.map(evaluate, MODES))
    require(all(artifact[key] == checksum(path) for key, path in
                (("binary", binary), ("stimuli", stimuli), ("observer", observer), ("native_archive", native_archive))),
            "source artifact changed during run")
    require(hashes == {str(path.relative_to(RESEARCH)): checksum(path) for path in sources}, "code changed during run")
    return {"build": artifact, "sources": hashes, "keys": [list(front.index(row)) for row, _ in corpus],
            "native": native}


def audit_timing(trial):
    def flags(field, at):
        signal = trial[field]
        require(all(time == at and sign in (-1, 1) for time, sign in signal), "unexpected downstream spike time")
        return {sign for _, sign in signal}
    fields = {}
    for kind in ("fast", "slow"):
        require(all(spike["time_us"] == 13_100 for spike in trial[kind]), "wrong regional arrival time")
        fields[kind] = {(spike["x"], spike["y"], spike["direction"]) for spike in trial[kind]}
    require(not (fields["fast"] & fields["slow"]), "same region activated mutually exclusive speeds")
    fast = flags("fast_flags", 13_300)
    slow = flags("slow_flags", 13_300)
    mixed = flags("mixed", 13_500)
    require(fast <= {spot[2] for spot in fields["fast"]} and slow <= {spot[2] for spot in fields["slow"]},
            "readout lacks native regional witness")
    require(mixed == fast & slow, "native coincidence differs from its arrived flags")
    return mixed


def summarize(bundle, corpus, upstream):
    keys = [list(front.index(row)) for row, _ in corpus]
    require(bundle["keys"] == upstream["keys"] == keys, "capture order mismatch")
    native = bundle["native"]
    require(set(native) == set(MODES), "missing intervention")
    sizes = {tuple(run[key] for key in ("cells", "contacts", "regions")) for run in native.values()}
    require(len(sizes) == 1, "intervention changed native budgets")
    require(all(len(run["trials"]) == len(corpus) for run in native.values()), "incomplete downstream trials")
    cells, contacts, regions = next(iter(sizes))
    groups = {}
    controls = Counter()
    paired = {}
    rows = []
    for i, (row, observed) in enumerate(corpus):
        responses = {}
        for mode, run in native.items():
            trial = run["trials"][i]
            reference_mode = "cut_after" if mode == "cut_after" else "intact"
            reference = upstream["native"][reference_mode]["trials"][i]
            require(all(trial[field] == reference[field] for field in UPSTREAM_FIELDS),
                    "downstream extension changed a native motion raster")
            responses[mode] = audit_timing(trial)
        intact = native["intact"]["trials"][i]
        pools = native["cut_to_pools"]["trials"][i]
        require(not pools["slow"] and not pools["fast"], "fields active without incoming motion contacts")
        for cut, retained in (("fast", "slow"), ("slow", "fast")):
            branch = native[f"cut_{cut}"]["trials"][i]
            require(all(intact[kind] == branch[kind] for kind in ("fast", "slow"))
                    and branch[f"{retained}_flags"] == intact[f"{retained}_flags"]
                    and not branch[f"{cut}_flags"], "selective downstream cut altered its parent fields")
        controls["upstream_unchanged"] += 1
        controls["all_cuts_silent"] += all(not responses[mode] for mode in MODES[1:])
        controls["native_mixed"] += bool(responses["intact"])
        controls["native_mixed_lost_under_cuts"] += bool(responses["intact"]) and all(
            not responses[mode] for mode in MODES[1:]
        )
        truth = observed["retinal_direction"]
        if row["key"] == "wait":
            controls["wait"] += 1
            controls["wait_silent"] += not responses["intact"]
        else:
            group = groups.setdefault((row["split"], row["condition"]), Counter())
            group["trials"] += 1
            group["any_mixed"] += bool(responses["intact"])
            group["correct_mixed"] += responses["intact"] == {truth}
            if row["split"] == "holdout":
                pair_key = row["scene"], row["pose"], row["key"]
                paired.setdefault(pair_key, {})[row["condition"]] = truth
        rows.append({"key": list(front.index(row)), "split": row["split"], "truth": truth,
                     "mixed": {mode: sorted(output) for mode, output in responses.items()},
                     "fast_fields": len(intact["fast"]), "slow_fields": len(intact["slow"])})
    require(len(paired) == 16 and all(
        set(pair) == {"translation", "rotation"} and pair["translation"] == pair["rotation"] != 0
        for pair in paired.values()
    ), "heldout translation and yaw are not matched by key and physical direction")
    translation = groups["holdout", "translation"]
    rotation = groups["holdout", "rotation"]
    passed = (translation["correct_mixed"] >= 12 and rotation["any_mixed"] <= 4
              and controls["all_cuts_silent"] == len(rows) and controls["wait_silent"] == controls["wait"])
    return {"passed": passed, "cells": cells, "contacts": contacts, "regions": regions, "controls": controls,
            "groups": {" / ".join(key): value for key, value in groups.items()}, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("record", "verify", "replay"))
    parser.add_argument("--stimuli", type=Path, default=front.STIMULI)
    parser.add_argument("--observer", type=Path, default=front.OBSERVER)
    parser.add_argument("--upstream", type=Path, default=front.ARCHIVE)
    parser.add_argument("--binary", type=Path, default=BINARY)
    options = parser.parse_args()
    stimuli, observer, upstream_path = (getattr(options, arg).resolve() for arg in ("stimuli", "observer", "upstream"))
    corpus = front.load_corpus(stimuli, observer)
    upstream = runner.load(upstream_path)
    require(upstream["build"]["stimuli"] == checksum(stimuli) and upstream["build"]["observer"] == checksum(observer),
            "past native event record belongs to a different source")
    if options.op == "record":
        require(not ARCHIVE.exists() and not SUMMARY.exists(), "preserve first native measurements")
        bundle = measure(options.binary.resolve(), stimuli, observer, upstream_path)
        report = summarize(bundle, corpus, upstream)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, bundle)
        runner.save(SUMMARY, report)
    else:
        bundle = runner.load(ARCHIVE)
        require(all(bundle["build"][key] == checksum(path) for key, path in
                    (("stimuli", stimuli), ("observer", observer), ("native_archive", upstream_path))),
                "different exact sensor and motion results")
        report = summarize(bundle, corpus, upstream)
        require(report == runner.load(SUMMARY), "archived evaluation differs")
        if options.op == "replay":
            rerun = measure(options.binary.resolve(), stimuli, observer, upstream_path)
            require(all(rerun[k] == bundle[k] for k in ("sources", "keys", "native")), "native downstream replay changed")
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}, indent=2))


if __name__ == "__main__":
    main()
