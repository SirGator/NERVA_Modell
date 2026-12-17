#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
export OPENBLAS_NUM_THREADS=1
module=baby1_native.competition
reference=baby1_native/competition/results/screen
python3 -B -m unittest "$module.test_study"
python3 -B -m "$module.study" --output "$reference" --verify
if (( $# == 0 )); then exit 0; fi
if (( $# != 1 )); then echo 'Expected optional G guest-runs path' >&2; exit 2; fi
cargo test --locked --offline --example baby1_native -j 3
cargo build --locked --offline --release --example baby1_native -j 3
python3 -B -m "$module.legacy" --private "$1"
python3 -B - "$1" "$reference" <<'PY'
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from neural_scaling import runner

reference = Path(sys.argv[2])
with TemporaryDirectory() as work:
    output = Path(work) / "screen"
    subprocess.run([
        sys.executable, "-B", "-m", "baby1_native.competition.study",
        "--private", sys.argv[1], "--output", str(output),
    ], check=True)
    for name in ("sessions.csv", "gates.json", "summary.csv"):
        if (reference / name).read_bytes() != (output / name).read_bytes():
            raise ValueError(f"{name} differs")
    old, new = (runner.load(p / "observations.json.gz") for p in (reference, output))
    # A rebuild on another toolchain may change the binary fingerprint.
    if new.pop("binary") != old.pop("binary"):
        print("Different native binary, checking all observations")
    if old != new:
        raise ValueError("different competition replay")
    print("All recorded timings, actions and tables match")
PY
