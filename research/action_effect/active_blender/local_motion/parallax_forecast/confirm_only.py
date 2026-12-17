"""Exploratory paired replay of the existing physical step forecast benchmark."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
from pathlib import Path
from subprocess import check_output

from action_effect.active_blender.debian_viewport.parallax import step_forecast as step
from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

ARCHIVE = "b1440113927f1415bd127d84e9c075fc0fb2d5b7312c2179ee3fb5cb5b0b348f"
LEGACY = "08a464203de0b25f3c0e25b44107a6a9b4558ba58c4be1f6b430e04dfb265de0"
ABLATION = "95fce9f06ae9cff1b1956d85900460fc5e112a7fdce932a66f8cd48948e30b50"
INVENTORY = ("cells", "contacts", "regions")


def check_defaults(legacy, binary):
    def frame(slow, fast):
        return [(500, (y * 32 + x) * 6) for y in range(5) for x in (slow, fast)]

    case = {"a": frame(4, 20), "b": frame(5, 22), "c": frame(6, 23), "motor": 0}
    default = {"training": [case] * 3, "probes": [case, case | {"c": None}]}
    digests = []
    for architecture, control in product(
        (None, "address", "cohort", "cohort_permuted"), ("intact", "frozen", "cut_receipt")
    ):
        job = default | {"control": control}
        if architecture is not None:
            job["architecture"] = architecture
        same_request = runner.encode(job)
        before, after = (check_output([path], input=same_request, timeout=60) for path in (legacy, binary))
        require(before == after, f"changed legacy output on {architecture}/{control}")
        digests.append({"architecture": architecture, "control": control, "stdout_sha256": sha256(after).hexdigest()})
    return digests


def summarize(heldout, record, dataset):
    size = len(heldout)
    probes = record["probes"]
    require(len(probes) == size * 2 and len(record["training"]) == 96, "incomplete recorded assays")
    apertures = step.anchors(heldout, dataset)
    rows = []
    for label, probe, withheld in zip(heldout, probes[:size], probes[size:], strict=True):
        require(probe["forecast"] == withheld["forecast"] and probe["early"] == withheld["early"]
                and not withheld["outcome"] and not any(withheld["late"].values()) and withheld["receipt_count"] == 0,
                "withholding C changed early prediction or left late evidence")
        require(probe["weight_changes"] == withheld["weight_changes"] == 0, "probe updated weights")
        require(all(spike["time_us"] <= step.forecast.EARLY_US
                    for group in probe["early"].values() for spike in group),
                "a native field spike escaped the blind interval")
        row = label | {"result": step.read(probe["early"], label, dataset, apertures[step.pair_key(label)])}
        rows.append(row | {"audit": probe["cohort_audit"]})
    short_left = [r for r in rows if step.PORTS[r["port2"]] == -2]
    require(len(short_left) == 8, "missing matched short left trajectories")
    pairs = step.pairs(rows)
    return {
        "short_left_both_active": sum(all(sum(v) for v in row["result"]["counts"].values()) for row in short_left),
        "short_left_cases": len(short_left),
        "pair_verdicts": dict(Counter(pair["verdict"] for pair in pairs)),
        "larger_by_depth": {scene: sum(p["verdict"] == "larger" and p["scene"] == scene for p in pairs)
                            for scene in step.DEPTHS},
        "larger_by_motor_direction": {str(sign): sum(p["verdict"] == "larger" and p["direction"] == sign for p in pairs)
                                      for sign in (-1, 1)},
        "active_carriers": sum(r["audit"]["active_carriers"] for r in rows),
        "multi_route_carriers": sum(r["audit"]["multi_route_carriers"] for r in rows),
        "native_sha256": runner.digest(record),
        "withheld_c_exact": size,
        "rows": rows,
        "pairs": pairs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--legacy", required=True, type=Path)
    parser.add_argument("--binary", required=True, type=Path)
    result = parser.add_mutually_exclusive_group(required=True)
    result.add_argument("--output", type=Path)
    result.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    require(not args.output or not args.output.exists(), "choose a fresh result path")
    sources = {"archive": (args.archive, ARCHIVE), "legacy": (args.legacy, LEGACY), "binary": (args.binary, ABLATION)}
    require(all(fingerprint(path) == digest for path, digest in sources.values()), "source fingerprint mismatch")
    cases = runner.load(args.archive)
    families = step.prepare(cases)
    training = step.training_cases(cases, families["source"])
    heldout = families["heldout"]
    prefix = [step.spec(case, cases) for case in heldout]
    probes = prefix + [request | {"c": None} for request in prefix]
    arms = {
        "legacy": (args.legacy, "cohort", "intact"),
        "unchanged": (args.binary, "cohort", "intact"),
        "confirm_only": (args.binary, "cohort_confirm_only", "intact"),
        "frozen": (args.binary, "cohort_confirm_only", "frozen"),
    }

    def run_arm(entry):
        label, command = entry
        return label, step.run_native(command[0].resolve(), *command[1:], training, probes)

    with ThreadPoolExecutor(max_workers=2) as workers:
        native = dict(workers.map(run_arm, arms.items()))
    require(native["legacy"] == native["unchanged"], "physical legacy result changed")
    unchanged = native.pop("unchanged")
    require(len({tuple(record[k] for k in INVENTORY) for record in native.values()}) == 1, "anatomy differs")
    output = {
        "sources": {name: digest for name, (_, digest) in sources.items()},
        "inventory": {k: unchanged[k] for k in INVENTORY},
        "unchanged_physical_sha256": runner.digest(unchanged),
        "unchanged_synthetic": check_defaults(args.legacy.resolve(), args.binary.resolve()),
        "arms": {name: summarize(heldout, record, cases) for name, record in native.items()},
    }
    require(all(fingerprint(path) == digest for path, digest in sources.values()), "source changed during replay")
    if args.verify_against:
        require(runner.encode(output) == runner.encode(runner.load(args.verify_against)), "different confirmation-only replay")
    if args.output:
        runner.save(args.output, output)
    for name, arm in output["arms"].items():
        print(name, {k: v for k, v in arm.items() if k not in ("rows", "pairs")}, flush=True)


if __name__ == "__main__":
    main()
