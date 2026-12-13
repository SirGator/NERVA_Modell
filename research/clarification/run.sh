#!/usr/bin/env bash
# Reproduce NERVA on CPU, optionally compare an already sealed reference pair.
set -euo pipefail
umask 077
if [[ $# != 4 && $# != 6 ]]; then
    echo "bash clarification/run.sh DE ZUSATZ BASIS NEUER_ORDNER [REFERENZ_A REFERENZ_B]" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(cd "$1" && pwd)"
extra="$(cd "$2" && pwd)"
base="$(cd "$3" && pwd)"
reference=()
sources=()
if [[ $# == 6 ]]; then
    reference=(--reference "$(cd "$5" && pwd)" "$(cd "$6" && pwd)")
    sources=("${reference[1]}/first.json.gz" "${reference[2]}/later.json.gz")
fi
mkdir -- "$4"
out="$(cd "$4" && pwd)"
cd "$root"
export PYTHONPATH="$root" PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
python_bin="${PYTHON:-python3}"
if [[ -z "${NERVA_LAB:-}" ]]; then
    export CARGO_TARGET_DIR="$out/target"
    cargo test --release --example fast_memory --locked
    cargo build --release --example fast_memory --locked
    export NERVA_LAB="$CARGO_TARGET_DIR/release/examples/fast_memory"
fi
test -x "$NERVA_LAB"
sha256sum "$NERVA_LAB" "$data"/*.parquet "$extra"/{*.parquet,train.csv.gz} "$base/best.json.gz" \
    "${sources[@]}" "$root"/clarification/{*.py,*.sh} "$root"/allocation/*.py >"$out/inputs.sha256"
mkdir "$out"/{views,cross,train,early,later,develop,blind,assess,challenge,context,capacity}
run_clarification() {
    local module="$1"
    shift
    "$python_bin" -B -m "clarification.$module" "$@"
}
run_clarification sources "$data" "$extra" "$out/views"
run_clarification crossfit "$data" "$out/views" "$NERVA_LAB" "$out/cross" --workers 2
run_clarification train "$NERVA_LAB" "$data" "$out/views" "$base" "$out/cross" "$out/train"
run_clarification challenge develop "$NERVA_LAB" "$data" "$out/views" "$base" "$out/train" "$out/develop"
sha256sum "$out"/{train,develop}/* >"$out/policy.sha256"
run_clarification dispatch "$NERVA_LAB" "$out/views" "$base" "$out/train" "$out/early"
sha256sum "$out/early/first.json.gz" >"$out/early.sha256"
run_clarification dispatch "$NERVA_LAB" "$out/views" "$base" "$out/train" "$out/later" --first "$out/early"
run_clarification challenge blind "$NERVA_LAB" "$out/views" "$out/early" "$out/later" "$out/develop" "$out/blind"
sha256sum "$out"/{later,blind}/* >"$out/later.sha256"
sha256sum --quiet -c "$out"/{policy,early,later}.sha256
run_clarification assessment "$data" "$out/views" "$out/early" "$out/later" "$out/assess" "${reference[@]}"
run_clarification challenge assess "$data" "$out/develop" "$out/blind" "$out/challenge"
run_clarification context_eval "$NERVA_LAB" "$data" "$extra" "$base" "$out/train" "$out/develop" "$out/views" "$out/early" "$out/later" "$out/context"
run_clarification capacity "$NERVA_LAB" "$data" "$extra" "$out/context" "$out/capacity"

# Post-hoc sensitivity check on the raw English column used for translation.
strict="$out/origin"
mkdir "$strict"
mkdir "$strict"/{views,cross,train,early,later,ref,capacity,assess}
run_clarification origin prepare "$data" "$extra" "$out/views" "$strict/views"
run_clarification origin filter_folds "$strict/views" "$out/cross" "$strict/cross"
run_clarification train "$NERVA_LAB" "$data" "$strict/views" "$base" "$strict/cross" "$strict/train"
run_clarification dispatch "$NERVA_LAB" "$strict/views" "$base" "$strict/train" "$strict/early"
sha256sum "$strict"/{train,early}/* >"$out/origin.sha256"
run_clarification dispatch "$NERVA_LAB" "$strict/views" "$base" "$strict/train" "$strict/later" --first "$strict/early"
filtered=()
if (( ${#reference[@]} )); then
    run_clarification origin reference "$out/views" "$strict/views" "${reference[1]}" "${reference[2]}" "$strict/ref"
    filtered=(--reference "$strict/ref" "$strict/ref")
fi
sha256sum "$strict/later/later.json.gz" >>"$out/origin.sha256"
run_clarification assessment "$data" "$strict/views" "$strict/early" "$strict/later" "$strict/assess" "${filtered[@]}"
run_clarification origin capacity "$NERVA_LAB" "$data" "$extra" "$strict/capacity"

export NERVA_DIALOG_STUDY="$out" NERVA_INTENT="$base/best.json.gz" NERVA_DIALOG="$out/application"
mkdir "$NERVA_DIALOG"
cp "$NERVA_INTENT" "$out/train/gate.json.gz" "$out/develop/development.json" "$NERVA_DIALOG/"
(cd "$NERVA_DIALOG" && sha256sum best.json.gz gate.json.gz development.json >SHA256SUMS)
export NERVA_DIALOG_CLI="${NERVA_DIALOG_CLI:-$root/clarification/ask.sh}"
"$python_bin" -B -m unittest -v clarification.test_study
cd "$out"
sha256sum --quiet -c inputs.sha256 policy.sha256 early.sha256 later.sha256 origin.sha256
find views cross train early later develop blind assess challenge context capacity origin application -type f -print0 | sort -z | xargs -0 sha256sum >results.sha256
sha256sum inputs.sha256 policy.sha256 early.sha256 later.sha256 origin.sha256 results.sha256 >SHA256SUMS
