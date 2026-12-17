"""Probe the learned native history model at held-out camera positions."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from . import sensor
from .history_prediction import study as history

ARCHIVE = sensor.RESULTS / "history_transfer.json.gz"
SUMMARY = sensor.RESULTS / "history_transfer_summary.json"
TESTS = ("unseen_target", "unseen_current")


def stimuli(rendered):
    manifest = runner.load(rendered / "manifest.json")
    images = sensor.read_images(rendered, manifest)
    hashes = {(r["scene"], r["condition"], r["pose"]): r["rgb_sha256"] for r in runner.load(sensor.ARCHIVE)["frames"]}
    require(hashes == {key: value["rgb_sha256"] for key, value in images.items()}, "use the registered Blender images")
    seen = {hashes[scene, "translation", p] for scene, p in product(sensor.SCENES, (-1, 0, 1))}
    targets = []
    with TemporaryDirectory(prefix="nerva-blender-outer-") as temp:
        frames = Path(temp)
        for variant, scene, prior_action in product(TESTS, sensor.SCENES, ("left", "right")):
            delta = sensor.ACTIONS[prior_action]
            if variant == "unseen_target":
                previous_pose, current_pose, later_pose = 0, delta, 2 * delta
                action = prior_action
            else:
                previous_pose, current_pose, later_pose = delta, 2 * delta, delta
                action = "left" if prior_action == "right" else "right"
            previous, current, later = (images[scene, "translation", p] for p in (previous_pose, current_pose, later_pose))
            require((later if variant == "unseen_target" else current)["rgb_sha256"] not in seen,
                    "held-out image occurred during acquisition")
            key = sensor.desktop.keep_rgb(frames, current["rgb"])
            require(key == current["rgb_sha256"], "invalid camera identity")
            targets.append({"variant": variant, "scene": scene, "current_pose": current_pose, "target_pose": later_pose,
                            "prior_action": prior_action, "action": action, "current_sha256": key,
                            "later_sha256": later["rgb_sha256"], "tonic": sensor.canonical(sensor.room.tonic(frames, key, key)),
                            "prior": sensor.canonical(sensor.room.feedback(previous["rgb"], current["rgb"])["pulse"]),
                            "effect": sensor.canonical(sensor.room.feedback(current["rgb"], later["rgb"])["pulse"])})
    return targets


def inputs(table, targets, seed, arm):
    job, anchors = history.plan(table, seed, arm)
    bindings = {r["key"]: r["motor"] for r in anchors[:4]}
    extra = [{"tonic": r["tonic"], "prior": r["prior"], "effect": r["effect"],
              "motor": bindings[r["action"]], "prior_motor": bindings[r["prior_action"]], "onset": 25_000}
             for r in targets]
    job["probes"] = [*extra[:4], *job["probes"][:4], *extra[4:]]
    return job


def measure(binary, rendered):
    table = history.capture.load_capture(sensor.ARCHIVE)
    targets = stimuli(rendered)
    files = (binary, sensor.ARCHIVE, Path(history.__file__), history.ARCHIVE, Path(__file__), sensor.HERE / "TRANSFER_PLAN.md")
    hashes = {p.name: checksum(p) for p in files}

    def fit(case):
        seed, arm = case
        job = inputs(table, targets, seed, arm)
        native = history.capture.run_native(binary, job)
        return {"seed": seed, "arm": arm, "job_hash": runner.digest(job), "native": native}

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(fit, product(history.SEEDS, history.ARMS)))
    require(hashes == {p.name: checksum(p) for p in files}, "model or input changed")
    return {"sources": hashes, "targets": targets, "results": results}


def analyze(data):
    table = history.capture.load_capture(sensor.ARCHIVE)
    originals = {(r["seed"], r["arm"]): r["native"]["acquisition"] for r in runner.load(history.ARCHIVE)["histories"]}
    runs = []
    for run in data["results"]:
        seed, arm = run["seed"], run["arm"]
        job = inputs(table, data["targets"], seed, arm)
        require(runner.digest(job) == run["job_hash"], "unexpected acquisition or replay")
        native = run["native"]
        require(native["acquisition"] == originals[seed, arm], "native acquisitions differ from registered parent")
        controls = {}
        for kind in history.CONTROLS:
            for trace, episode in zip(native[kind], job["probes"][:4], strict=True):
                history.audit_probe(trace, episode, kind)
            controls[kind] = sum(len(trace["output"]) for trace in native[kind])
        responses = []
        for i, (episode, trial, reference) in enumerate(zip(job["probes"], native["after"], native["reference"], strict=True)):
            history.audit_probe(trial, episode)
            expected = history.capture.addresses(episode["effect"])
            actual = history.capture.addresses(trial["output"])
            require(history.capture.addresses(reference["output"]) == expected, "reference lost a measured sign")
            variant = "anchor" if 4 <= i < 8 else data["targets"][i if i < 4 else i - 4]["variant"]
            responses.append({"variant": variant,
                              "exact": actual == expected and bool(expected), "jaccard": len(actual & expected) / len(actual | expected),
                              "missing": len(expected - actual), "extra": len(actual - expected)})
        runs.append({"seed": seed, "arm": arm, "responses": responses, "control_spikes": controls})
    totals = {}
    for arm, variant in product(history.ARMS, ("anchor", *TESTS)):
        groups = [[r for r in fit["responses"] if r["variant"] == variant] for fit in runs if fit["arm"] == arm]
        require(len(groups) == len(history.SEEDS) and all(len(g) == 4 for g in groups), "unmatched held-out probe panel")
        rows = [r for g in groups for r in g]
        totals[arm, variant] = {"exact": sum(r["exact"] for r in rows), "n": len(rows),
                                "complete_starts": sum(all(r["exact"] for r in g) for g in groups),
                                "jaccard": mean(r["jaccard"] for r in rows)}
    gates = {variant: totals["chronological", variant]["complete_starts"] >= 2 and
             all(totals["chronological", variant]["complete_starts"] - totals[arm, variant]["complete_starts"] >= 2
                 for arm in history.ARMS if arm != "chronological") for variant in TESTS}
    return {"gates": gates, "totals": [{"arm": arm, "variant": variant, **r} for (arm, variant), r in sorted(totals.items())], "runs": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "verify", "replay"))
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--rendered", type=Path)
    args = parser.parse_args()
    if args.mode == "record":
        require(args.binary is not None and args.rendered is not None and not ARCHIVE.exists() and not SUMMARY.exists(),
                "record needs a fresh result and the isolated native host")
        data = measure(args.binary.resolve(), args.rendered.resolve())
        summary = analyze(data)
        runner.save(ARCHIVE, data)
        runner.save(SUMMARY, summary)
    else:
        data = runner.load(ARCHIVE)
        summary = analyze(data)
        require(summary == runner.load(SUMMARY), "held-out result changed")
        if args.mode == "replay":
            require(args.binary is not None and args.rendered is not None, "replay needs the same native host")
            require(measure(args.binary.resolve(), args.rendered.resolve()) == data, "native held-out probe changed")
    print(summary["gates"], summary["totals"])


if __name__ == "__main__":
    main()
