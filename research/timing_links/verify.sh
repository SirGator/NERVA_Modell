#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ $# == 0 ]]; then
    work=$(mktemp -d)
    trap 'rm -rf -- "$work"' EXIT
elif [[ $# == 1 ]]; then
    work=$(realpath -m "$1")
    mkdir "$work"
else
    echo "verify.sh [NEW_DIRECTORY]" >&2
    exit 2
fi
cargo build --offline --locked --release --example timing_links --example link_learning
"$py" -m unittest timing_links.test_protocol
"$py" -m timing_links.pilot "$work/pilot.json"
"$py" -m timing_links.study "$work/raw" --workers "${WORKERS:-6}"
"$py" -m timing_links.analysis "$work/raw" "$work/results"
"$py" -m timing_links.effects "$work/results"
"$py" -m timing_links.diagnosis "$work/results"
for table in runs cases probes windows; do
    cmp <(gzip -dc "timing_links/results/$table.csv.gz") <(gzip -dc "$work/results/$table.csv.gz")
done
for name in summary.csv effects.csv cuts.csv diagnosis.csv gates.json; do
    cmp "timing_links/results/$name" "$work/results/$name"
done
"$py" - "$work/pilot.json" <<'PY'
import json
import sys
from pathlib import Path
def stable(path):
    d=json.loads(Path(path).read_text())
    return d["original"],[r["output"] for r in d["data"]]
if stable(sys.argv[1]) != stable("timing_links/results/pilot.json"):
    raise ValueError("pilot mismatch")
PY
echo "Pilot and 640 sessions reproduced."
