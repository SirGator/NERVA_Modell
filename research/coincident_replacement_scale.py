"""Run and archive the native coincident-replacement CPU profile."""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from run import HERE, atomic_text, measured_command

EXAMPLE = "coincident_replacement_profile"
CELLS_PER_DOMAIN = 17
STAGES = ("setup", "initial", "outlier_and_reaffirm", "switch", "return")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(profile, domains, seed):
    with profile.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if tuple(row["stage"] for row in rows) != STAGES:
        raise ValueError("native profile did not complete every required stage")
    for row, contacts, additions, removals, exact in zip(
        rows, (2, 18, 18, 18, 18), (0, 16, 0, 1, 1), (0, 0, 0, 1, 1), (0, 3, 2, 11, 11)
    ):
        expected = {
            "neurons": CELLS_PER_DOMAIN * domains, "domains": domains, "seed": seed,
            "contacts": contacts * domains, "additions": additions * domains,
            "removals": removals * domains, "exact": exact * domains,
        }
        if any(int(row[key]) != value for key, value in expected.items()):
            raise ValueError(f"unexpected native counts in {row['stage']}")
    return {
        "checked_probes": sum(int(row["exact"]) for row in rows),
        "replaced_contacts": sum(int(row["removals"]) for row in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("domains", type=int)
    parser.add_argument("seed", type=int)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    if args.domains <= 0 or not 0 <= args.seed < 2**64:
        parser.error("DOMAINS must be positive and SEED must fit in an unsigned 64-bit integer")
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error("the output directory must be empty")
    started_at = datetime.now(timezone.utc)
    started = time.perf_counter_ns()
    profile = args.output / "profile.csv"
    with profile.open("x", encoding="utf-8", newline="") as stream:
        build = None
        if args.binary is None:
            manifest = HERE.parent.parent / "NERVA" / "Cargo.toml"
            common = ["--manifest-path", str(manifest), "--locked"]
            build = measured_command(
                ["cargo", "build", *common, "--release", "--features", "development", "--example", EXAMPLE]
            )
            metadata = subprocess.check_output(
                ["cargo", "metadata", *common, "--format-version", "1", "--no-deps"], text=True
            )
            binary = Path(json.loads(metadata)["target_directory"]) / "release" / "examples" / EXAMPLE
        else:
            binary = args.binary.resolve(strict=True)
        binary_digest = sha256(binary)
        runner = measured_command([str(binary), str(args.domains), str(args.seed)], stdout=stream)
    if sha256(binary) != binary_digest:
        raise ValueError("profile executable changed during the run")
    counts = verify(profile, args.domains, args.seed)
    record = {
        "schema": "nerva-coincident-replacement-scale/1",
        "started_at_utc": started_at.isoformat(),
        "platform": sys.platform,
        "domains": args.domains,
        "neurons": CELLS_PER_DOMAIN * args.domains,
        "seed": args.seed,
        "binary_sha256": binary_digest,
        "profile_sha256": sha256(profile),
        "invocation_wall_seconds": (time.perf_counter_ns() - started) / 1e9,
        "build": build,
        "native_runner": runner,
        **counts,
    }
    atomic_text(args.output / "resource-usage.json", json.dumps(record, indent=2, sort_keys=True) + "\n")
    print("PROFILE", profile)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"nerva-research: {error}")
