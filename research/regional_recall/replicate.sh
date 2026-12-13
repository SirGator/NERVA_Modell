#!/usr/bin/env bash
# Recreate all four disjoint seed panels in a fresh directory.
set -euo pipefail
umask 077
if [[ $# != 1 ]]; then
    echo "Expected a new output directory." >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir -- "$1"
out=$(realpath -e -- "$1")
cd "$root"
export PYTHONPATH="$root" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
p=${PYTHON:-python3}
workers=${WORKERS:-3}
if [[ -z "${NERVA_RECALL:-}" ]];then
    cargo build --locked --release --example regional_recall
fi
bin=$(realpath -e "${NERVA_RECALL:-${CARGO_TARGET_DIR:-target}/release/examples/regional_recall}")
"$p" -B -m unittest regional_recall.test_recall
mkdir "$out"/{main,long,third,budget,tables}
run_series() {
    "$p" -B -m "regional_recall.$1" "$2" "$3" --workers "$workers" "${@:4}"
}
run_series trial "$bin" "$out/main"
run_series intervene "$out/main" "$out/main"
run_series paths "$out/main" "$out/tables"
run_series calibrate "$bin" "$out/long"
run_series long_delay "$out/long" "$out/long"
"$p" -B -m regional_recall.report "$out/main" "$out/long" "$out/tables"
run_series calibrate "$bin" "$out/third" --disturbance
run_series disturbance "$out/third" "$out/tables"
run_series matched "$out/third" "$out/tables"
run_series trial "$bin" "$out/budget" --budget
run_series budget "$out/budget" "$out/tables"
cd "$out"
sha256sum */*.json */*.gz */*.txt tables/*.csv >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
