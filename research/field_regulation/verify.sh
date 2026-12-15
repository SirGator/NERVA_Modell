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
cargo test --locked --offline --release --example field_regulation
cargo build --locked --offline --release --example field_regulation
"$py" -m field_regulation.pilot "$work/pilot" "$work/results/pilot" --workers "${WORKERS:-6}"
cmp field_regulation/results/pilot/calibration.json "$work/results/pilot/calibration.json"
"$py" - "$work/results/pilot" <<'PY'
import csv
from pathlib import Path
import sys
def canonical(folder,name):
    with (folder/(name+".csv")).open() as fp:
        return [{k:v for k,v in row.items() if k not in ("cpu_us","wall_us","peak_kib")} for row in csv.DictReader(fp)]
for name in ("anchors","rates","static"):
    if canonical(Path("field_regulation/results/pilot"),name)!=canonical(Path(sys.argv[1]),name):
        raise ValueError(f"{name} mismatch")
PY
"$py" -m field_regulation.main "$work/main" "$work/results/pilot/calibration.json" --workers "${WORKERS:-6}"
"$py" -m field_regulation.analysis "$work/main" "$work/results"
"$py" -m field_regulation.effects "$work/results"
for name in runs windows responses scores; do
    cmp <(gzip -dc "field_regulation/results/$name.csv.gz") <(gzip -dc "$work/results/$name.csv.gz")
done
for name in summary.csv effects.csv matching.csv transfer.csv cuts.csv gates.json; do
    cmp "field_regulation/results/$name" "$work/results/$name"
done
echo "8 anchors, 208 pilots and 928 validation sessions reproduced."
