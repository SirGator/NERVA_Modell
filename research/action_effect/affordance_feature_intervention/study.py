"""Isolate the feature paths of native motor inhibition at identical trained states."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_visual_reuse import study as visual

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
ARMS = ("local_reserve", "standard", "frozen")
CUTS = {"direct": {"cut_features": "direct"}, "coincidence": {"cut_features": "coincidence"},
        "motor": {"cut_brakes": True}}


def intervene(source, binary, fixtures, maps):
    seed, arm = source["seed"], source["arm"]
    mode = "local" if arm in visual.LEARNERS else arm
    _, original, original_effect = fixtures["original"]
    rows = []
    with TemporaryDirectory(prefix="nerva-feature-cut-") as temp, Popen(
        [binary], stdin=PIPE, stdout=PIPE, cwd=temp
    ) as proc:
        def request(kind, **kwargs):
            if kind == "init":
                kwargs["effect_protection"] = arm if arm == "local_reserve" else "standard"
            reply = exchange(proc, {"op": kind, **kwargs})
            require(reply["op"] == kind, f"unexpected {kind} response")
            return reply

        init, motor = visual.base.native_policy(request, seed, mode)
        require(init == source["init"] and motor.groups == source["groups"], "different initialization")
        for expected in source["exposures"]:
            image, key, step = expected["image"], expected["delivered"], expected["n"]
            proposed, _ = motor.propose(original[image], step)
            receipt = motor.feedback(visual.base.ACTIONS.index(key), original_effect[image, key][1], step)
            require(runner.digest(proposed) == expected["proposal_digest"] and
                    runner.digest(receipt) == expected["receipt_digest"], "changed acquisition history")
        for appearance in visual.APPEARANCES:
            _, tonal, _ = fixtures[appearance]
            for image in sorted(maps[appearance].values()):
                intact = request("probe", tonic=tonal[image])
                require(intact == source["after"][image], "source probe changed")
                variants = {}
                for cut, options in CUTS.items():
                    result = request("probe", tonic=tonal[image], **options)
                    require(result["opportunity"] == intact["opportunity"] and
                            result["features"] == intact["features"], "intervention changed sensory activity")
                    require(arm != "frozen" or result["action"] == intact["action"], "inactive control changed action")
                    variants[cut] = result
                rows.append({"appearance": appearance, "image": image, "intact": intact, **variants})
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native intervention process did not exit")
    return {"seed": seed, "arm": arm, "rows": rows}


def measure(binary):
    fixtures, maps, _ = visual.fixtures()
    source = runner.load(visual.ARCHIVE)
    paths = (binary, visual.ARCHIVE, Path(visual.__file__), Path(__file__), HERE / "PLAN.md")
    hashes = {p.name: checksum(p) for p in paths}
    require(source["sources"] == visual.sources(), "source inputs changed")
    selected = [run for run in source["histories"] if run["arm"] in ARMS]
    with ThreadPoolExecutor(max_workers=8) as pool:
        histories = list(pool.map(lambda row: intervene(row, binary, fixtures, maps), selected))
    require(hashes == {p.name: checksum(p) for p in paths}, "intervention inputs changed")
    return {"sources": hashes, "histories": histories}


def analyze(bundle):
    fixtures, maps, _ = visual.fixtures()
    counts = defaultdict(Counter)
    totals = defaultdict(Counter)
    for run in bundle["histories"]:
        arm, seed = run["arm"], run["seed"]
        require(len(run["rows"]) == 63, "incomplete intervention probes")
        for row in run["rows"]:
            view, image = row["appearance"], row["image"]
            require(image in maps[view].values(), "invalid physical target")
            transitions = fixtures[view][2]
            for cut in ("intact", *CUTS):
                reply = row[cut]
                action = visual.protection.key_for(reply["action"])
                after, _ = visual.protection.outcome(transitions, image, action)
                observed = {"probes": 1, "effective": int(after != image), "wait": int(action == "wait"),
                            "changed": int(reply["action"] != row["intact"]["action"])}
                counts[arm, seed, view, cut].update(observed)
                totals[arm, view, cut].update(observed)
    diffs = [counts["local_reserve", seed, "shift", "coincidence"]["effective"] -
             counts["local_reserve", seed, "shift", "intact"]["effective"] for seed in visual.SEEDS]
    original_loss = totals["local_reserve", "original", "intact"]["effective"] - totals[
        "local_reserve", "original", "coincidence"]["effective"]
    wins = sum(d > 0 for d in diffs)
    return {"passed": wins >= 5 and sum(diffs) >= 12 and original_loss <= 6,
            "positional_wins": wins, "positional_gain": sum(diffs), "original_loss": original_loss,
            "totals": [{"arm": arm, "appearance": view, "cut": cut, **c}
                       for (arm, view, cut), c in sorted(totals.items())],
            "by_seed": [{"arm": arm, "seed": seed, "appearance": view, "cut": cut, **c}
                        for (arm, seed, view, cut), c in sorted(counts.items())]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    summary = RESULTS / "summary.json"
    if args.mode == "record":
        require(args.binary is not None, "provide the validated feature intervention host")
        require(not ARCHIVE.exists() and not summary.exists(), "record would replace an earlier result")
        bundle = measure(args.binary.resolve())
        result = analyze(bundle)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, bundle)
        runner.save(summary, result)
    else:
        bundle = runner.load(ARCHIVE)
        result = analyze(bundle)
        require(result == runner.load(summary), "analysis differs")
        if args.mode == "replay":
            require(args.binary is not None, "provide the validated feature intervention host")
            require(measure(args.binary.resolve()) == bundle, "native intervention history differs")
    print({k: v for k, v in result.items() if k not in ("totals", "by_seed")})


if __name__ == "__main__":
    main()
