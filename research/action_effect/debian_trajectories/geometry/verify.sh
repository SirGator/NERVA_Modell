#!/usr/bin/env bash
set -euo pipefail
umask 077
if (( $# == 1 )); then
    source_path="$(realpath "$1")"
elif (( $# != 0 )); then
    echo 'Supply one trajectory root or no arguments' >&2
    exit 2
fi
cd "$(dirname "$0")/../../.."
module=action_effect.debian_trajectories.geometry
python3 -B -m unittest "$module.test_analysis"
python3 -B -m "$module.analysis" --verify
if (( $# == 0 )); then exit 0; fi
cargo test --locked --offline --example baby1_sensor -j 3
cargo build --locked --offline --release --example baby1_sensor -j 3
python3 -B -m action_effect.debian_trajectories.sensor replay --private "$source_path"
python3 -B - "$source_path" <<'PY'
from pathlib import Path
import sys

from action_effect.debian_trajectories.geometry.capture import RESULTS, measure, runner

saved = runner.load(RESULTS / "observations.json.gz")
repeated = measure(Path(sys.argv[1]))
if saved.pop("binary") != repeated.pop("binary"):
    print("Different native binary, checking every response")
if saved != repeated:
    raise ValueError("geometry replay mismatch")
print("All 800 trajectory replays and their repeat controls match")
PY
