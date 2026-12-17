#!/usr/bin/env bash
set -euo pipefail
umask 077
if (( $# == 1 )); then
    paired="$(realpath "$1")"
elif (( $# != 0 )); then
    echo 'Supply one paired recording root or no arguments' >&2
    exit 2
fi
cd "$(dirname "$0")/../.."
module=baby1_copy.temporal_transport
python3 -B -m unittest "$module.test_analysis"
python3 -B -m "$module.analysis" --verify
if (( $# == 0 )); then exit 0; fi
if [[ ! -x target/release/examples/baby1_copy ]]; then
    cargo build --locked --offline --release --example baby1_copy -j 3
fi
cargo test --locked --offline --example baby1_transport -j 3
cargo build --locked --offline --release --example baby1_transport -j 3
python3 -B - "$paired" <<'PY'
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from baby1_copy.temporal_transport.capture import HERE, runner

with TemporaryDirectory() as work:
    output = Path(work) / "results"
    subprocess.run([sys.executable, "-B", "-m", "baby1_copy.temporal_transport.capture",
                    "--private", sys.argv[1], "--output", str(output)], check=True)
    old, new = (runner.load(p / "observations.json.gz") for p in (HERE / "results", output))
    if old.pop("binaries") != new.pop("binaries"):
        print("Different native binaries, checking all responses")
    if old != new:
        raise ValueError("transport replay mismatch")
    print("All frozen states, legacy controls, spike trains and integration events match")
PY
