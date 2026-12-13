#!/usr/bin/env bash
# Run only NERVA and the count controls. No model server or GPU required.
set -euo pipefail
umask 077
if [[ $# != 2 ]]; then
    echo "Aufruf: bash allocation/run.sh DATENORDNER NEUER_ERGEBNISORDNER" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(cd "$1" && pwd)"
mkdir -- "$2"
out="$(cd "$2" && pwd)"
cd "$root"
export PYTHONPATH="$root" PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
python_bin="${PYTHON:-python3}"
"$python_bin" -B -c "from allocation.corpus import partition;import sys;from pathlib import Path;[partition(Path(sys.argv[1]),s) for s in ('train','validation','test')]" "$data"
if [[ -z "${NERVA_LAB:-}" ]]; then
    export CARGO_TARGET_DIR="$out/target"
    cargo test --release --example fast_memory --locked
    cargo build --release --example fast_memory --locked
    export NERVA_LAB="$CARGO_TARGET_DIR/release/examples/fast_memory"
fi
test -x "$NERVA_LAB"
export MASSIVE_DE="$data" NERVA_INTENT="$out/base/best.json.gz"
mkdir "$out"/{dev,base,score,worlds,peaks,german,regulation,folds,ambiguity}
run_allocation() {
    local module="$1"
    shift
    "$python_bin" -B -m "allocation.$module" "$@"
}
run_allocation tune "$NERVA_LAB" "$data" "$out/dev"
run_allocation freeze "$NERVA_LAB" "$data" "$out/dev" "$out/base"
sha256sum "$out"/base/* >"$out/base.sha256"
run_allocation assessment "$data" "$out/base" "$out/score"
run_allocation storage synthetic "$NERVA_LAB" "$out/worlds"
run_allocation peaks "$NERVA_LAB" "$out/worlds" "$out/peaks"
run_allocation storage language "$NERVA_LAB" "$out/german" --root "$data" --blind "$out/base"
run_allocation regulation "$data" "$out/base" "$out/german" "$NERVA_LAB" "$out/regulation"
run_allocation folds "$data" "$NERVA_LAB" "$out/folds" --workers 2
run_allocation ambiguity "$data" "$out/folds" "$out/ambiguity"
"$python_bin" -B -m unittest -v allocation.test_study
run_allocation ask "Wie wird das Wetter morgen in Berlin?"
sha256sum --quiet -c "$out/base.sha256"
cd "$out"
sha256sum "$NERVA_LAB" "$data"/*.parquet "$root"/allocation/*.py "$root"/allocation/run.sh >inputs.sha256
find dev base score worlds peaks german regulation folds ambiguity -type f -print0 | sort -z | xargs -0 sha256sum >results.sha256
sha256sum base.sha256 inputs.sha256 results.sha256 >SHA256SUMS
