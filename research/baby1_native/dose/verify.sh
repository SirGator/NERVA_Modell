#!/usr/bin/env bash
set -euo pipefail
umask 077
if (( $# > 1 )); then echo 'Expected optional H guest-runs path' >&2; exit 2; fi
if (( $# )); then private="$(realpath "$1")"; fi
cd "$(dirname "$0")/../.."
export OPENBLAS_NUM_THREADS=1
python3 -B -m unittest baby1_native.dose.test_study
python3 -B -m baby1_native.dose.study --verify
if (( $# == 0 )); then exit 0; fi
cargo test --locked --offline --example baby1_dose -j 3
cargo build --locked --offline --release --example baby1_dose -j 3
python3 -B - "$private" <<'PY'
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from baby1_native.dose.study import HERE, audit

with TemporaryDirectory() as work:
    output = Path(work) / "results"
    subprocess.run([sys.executable, "-B", "-m", "baby1_native.dose.study",
                    "--output", str(output), "--private", sys.argv[1]], check=True)
    reference, new = audit(HERE / "results"), audit(output)
    if reference.pop("binary") != new.pop("binary"):
        print("Different native binary, checking all recorded events")
    if reference != new:
        raise ValueError("dose replay mismatch")
    print("All recorded packets, actions, quorums and input states match")
PY
