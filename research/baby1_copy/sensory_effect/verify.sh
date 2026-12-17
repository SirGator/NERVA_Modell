#!/usr/bin/env bash
set -euo pipefail
umask 077
if (( $# == 2 )); then
    history="$(realpath "$1")"
    paired="$(realpath "$2")"
elif (( $# != 0 )); then
    echo 'Supply both H campaign and paired-guest roots or neither' >&2
    exit 2
fi
cd "$(dirname "$0")/../.."
module=baby1_copy.sensory_effect
python3 -B -m unittest "$module.test_analysis"
python3 -B -m "$module.analysis" --verify
if (( $# == 0 )); then exit 0; fi
cargo test --locked --offline --example baby1_sensor -j 3
cargo build --locked --offline --release --example baby1_sensor -j 3
python3 -B - "$history" "$paired" <<'PY'
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from baby1_copy.sensory_effect.capture import HERE, runner

with TemporaryDirectory() as work:
    output = Path(work) / "results"
    subprocess.run([sys.executable, "-B", "-m", "baby1_copy.sensory_effect.capture",
                    "--history", sys.argv[1], "--paired", sys.argv[2],
                    "--output", str(output)], check=True)
    old, new = (runner.load(p / "observations.json.gz") for p in (HERE / "results", output))
    if old.pop("binary") != new.pop("binary"):
        print("Different native binary, checking all receptor responses")
    if old != new:
        raise ValueError("sensor replay mismatch")
    print("All pulse times, addresses and physical counts match")
PY
