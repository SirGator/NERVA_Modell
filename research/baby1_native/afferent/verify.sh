#!/usr/bin/env bash
set -euo pipefail
umask 077
if (( $# > 1 )); then echo 'Expected optional G guest-runs path' >&2; exit 2; fi
if (( $# )); then private="$(realpath "$1")"; fi
cd "$(dirname "$0")/../.."
export OPENBLAS_NUM_THREADS=1
module=baby1_native.afferent
base=baby1_native/afferent/results
python3 -B -m unittest "$module.test_metrics"
for stage in pilot holdout; do
    python3 -B -m "$module.study" --output "$base/$stage" --verify
done
if (( $# == 0 )); then exit 0; fi
cargo test --locked --offline --example baby1_afferent -j 3
cargo build --locked --offline --release --example baby1_afferent -j 3
python3 -B - "$private" <<'PY'
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from baby1_native.afferent.study import HERE, audit

with TemporaryDirectory() as work:
    for stage in ("pilot", "holdout"):
        out = Path(work) / stage
        command = [sys.executable, "-B", "-m", "baby1_native.afferent.study",
                   "--output", str(out), "--private", sys.argv[1]]
        if stage == "holdout":
            command.extend(["--after-pilot", str(Path(work) / "pilot")])
        subprocess.run(command, check=True)
        reference, new = audit(HERE / "results" / stage), audit(out)
        if reference.pop("binary") != new.pop("binary"):
            print("Different native binary, checking all recorded events")
        if reference != new:
            raise ValueError(f"{stage} events differ")
        print(stage, "live actions, quorums, checkpoints and all packets reproduced")
PY
