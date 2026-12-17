"""Compare a cold native forecast restart with the uninterrupted camera replay."""

import argparse
import json
from pathlib import Path
from subprocess import run

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import step_forecast as study


def native(binary, training, probes, *flags):
    payload = {"architecture": "cohort", "control": "intact", "training": training, "probes": probes}
    child = run([binary, *flags], input=json.dumps(payload), text=True, capture_output=True, timeout=600)
    require(child.returncode == 0, f"restart assay failed: {child.stderr}")
    return json.loads(child.stdout)


def assay(binary, dataset, folder, reference):
    families = study.prepare(dataset)
    training = study.training_cases(dataset, families["source"])
    probes = [study.spec(row, dataset) for row in families["heldout"]]
    middle = len(training) // 2
    continuous_file, boundary, resumed_file = (folder / f"{name}.nerva" for name in ("continuous", "middle", "resumed"))
    continuous = native(binary, training, probes, "--checkpoint-out", continuous_file)
    before = native(binary, training[:middle], [], "--checkpoint-out", boundary)
    require(before["checkpoint"]["completed"] == middle, "wrong saved episode")
    resumed = native(binary, training[middle:], probes, "--resume", boundary, "--expect-completed", str(middle),
                     "--expect-hash", before["checkpoint"]["hash"], "--checkpoint-out", resumed_file)
    require(continuous["training"] == before["training"] + resumed["training"] and
            continuous["probes"] == resumed["probes"], "restart changed native traces")
    require(resumed["training"][0]["weight_changes"] > 0, "no learning update across restart boundary")
    require(continuous["checkpoint"] == resumed["checkpoint"] and
            fingerprint(continuous_file) == fingerprint(resumed_file), "restart changed final simulator state")
    result = {k: v for k, v in continuous.items() if k != "checkpoint"}
    require(runner.digest(result) == reference["assays"]["cohort"]["native_sha256"],
            "checkpoint-enabled host differs from published uninterrupted host")
    return {"completed_before_restart": middle, "acquisition_episodes": len(training),
            "probes": len(probes), "native_replies_sha256": runner.digest(result),
            "continued_first_weight_changes": resumed["training"][0]["weight_changes"],
            "middle_checkpoint_sha256": fingerprint(boundary), "final_checkpoint_sha256": fingerprint(resumed_file),
            "middle_checkpoint": before["checkpoint"], "final_checkpoint": resumed["checkpoint"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("archive", "binary", "reference", "work"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    parser.add_argument("--binary-sha256", required=True)
    args = parser.parse_args()
    ref = runner.load(args.reference)
    binary = args.binary.resolve()
    require(len(args.binary_sha256) == 64 and fingerprint(binary) == args.binary_sha256 and
            fingerprint(args.archive) == ref["archive"], "changed archive or checkpoint host")
    folder = args.work.resolve()
    folder.mkdir(mode=0o700, parents=True)
    report = assay(binary, runner.load(args.archive), folder, ref) | {
        "archive": ref["archive"], "binary": args.binary_sha256}
    require(fingerprint(binary) == args.binary_sha256, "binary changed during restart check")
    runner.save(folder / "summary.json", report)
    print(report, flush=True)


if __name__ == "__main__":
    main()
