#!/usr/bin/env bash
# CPU reproduction. Use "-" for the reference to train without scoring the test set.
set -euo pipefail
umask 077
if [[ $# != 3 && $# != 4 ]]; then
    echo "role_feedback/run.sh MTOP_ZIP_ODER_MASSIVE REFERENZ_ODER_MINUS NEUER_ORDNER [ROLLENLAUF]" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(realpath -e -- "$1")"
src=()
previous=()
comparison=()
if [[ "$2" != - ]]; then
    reference="$(cd "$2" && pwd)"
    src+=("$reference/reference.json.gz")
fi
if [[ -d "$data" ]]; then
    [[ $# == 4 ]] || { echo "MASSIVE benötigt den früheren Rollenlauf." >&2; exit 2; }
    old="$(cd "$4" && pwd)"
    context="$old/contexts"
    base="$old/application"
    previous=(--previous "$old/trained")
    comparison=(--previous "$old/mixed")
    src+=("$data"/*.parquet "$base/best.json.gz" "$context/contexts.json.gz"
          "$old"/trained/{near,joint,sequence}.json.gz "$old/mixed/transfer.json.gz")
else
    [[ $# == 3 ]] || { echo "MTOP lernt alle Leser neu." >&2; exit 2; }
    src+=("$data")
fi
mkdir -- "$3"
out="$(cd "$3" && pwd)"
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
sha256sum "$NERVA_LAB" "${src[@]}" \
    "$root"/{allocation,clarification,capability_lab,corroboration,role_memory,role_feedback}/*.py \
    "$root"/role_feedback/{*.md,*.sh} >"$out/inputs.sha256"
run_study() {
    local module="$1"
    shift
    "$python_bin" -B -m "role_feedback.$module" "$@"
}
phases=(models development blind trajectory tuning predictions)
if [[ -f "$data" ]]; then
    context="$out/contexts"
    base="$context"
    phases+=(contexts)
    mkdir "$context"
    run_study context "$NERVA_LAB" "$data" "$context"
fi
mkdir "$out"/{models,development,blind,trajectory,tuning,predictions}
net=("$NERVA_LAB" "$data")
models="$out/models"
dev="$out/development"
run_study fit "${net[@]}" "$base" "$models" "${previous[@]}"
run_study selection "${net[@]}" "$models" "$dev"
sha256sum "$models"/* "$dev"/* >"$out/policy.sha256"
run_study selection "${net[@]}" "$models" "$out/blind" --selection "$dev"
sha256sum "$out"/blind/* >"$out/answers.sha256"
sha256sum --quiet -c "$out"/{inputs,policy,answers}.sha256
if [[ "$2" != - ]]; then
    phases+=(results)
    mkdir "$out/results"
    run_study assessment "$data" "$models" "$out/blind" "$reference" "$out/results" "${comparison[@]}"
fi

# Exploratory follow-up. Selection uses the development set only.
run_study trajectory "${net[@]}" "$context" "$models" "$out/trajectory"
paths=("${net[@]}" "$models" "$out/trajectory" "$dev")
run_study path_study predict "${paths[@]}" "$dev" "$out/tuning"
sha256sum "$out"/{trajectory,tuning}/* >"$out/choice.sha256"
run_study path_study predict "${paths[@]}" "$out/blind" "$out/predictions" --tuning "$out/tuning"
sha256sum "$out"/predictions/* >"$out/paths.sha256"
sha256sum --quiet -c "$out"/*.sha256
if [[ "$2" != - ]]; then
    phases+=(assessment)
    mkdir "$out/assessment"
    run_study path_study assess "$data" "$models" "$out/tuning" "$out/predictions" "$reference" "$out/assessment"
fi
cd "$out"
{
    sha256sum ./*.sha256
    for phase in "${phases[@]}"; do sha256sum "$phase"/*; done
} >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
printf 'Anwendung in %s\n' "$out"
