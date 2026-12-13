#!/usr/bin/env bash
# CPU reproduction. A separate GPU procedure creates the optional reference outputs.
set -euo pipefail
umask 077
if [[ $# != 3 && $# != 5 ]]; then
    echo "role_memory/run.sh DE BASIS NEUER_ORDNER [GELECTRA_1 GELECTRA_10]" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(cd "$1" && pwd)"
base="$(cd "$2" && pwd)"
references=()
reference=()
sources=()
if [[ $# == 5 ]]; then
    references=(--references "$(cd "$4" && pwd)" "$(cd "$5" && pwd)")
    for path in "${references[@]:1}"; do
        sources+=("$path/development.json" "$path/reference.json.gz")
    done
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
sha256sum "$NERVA_LAB" "$data"/*.parquet "$base/best.json.gz" "${sources[@]}" \
    "$root"/{allocation,clarification,capability_lab,corroboration,role_memory}/*.py \
    "$root"/role_memory/{*.md,*.sh} >"$out/inputs.sha256"
mkdir "$out"/{contexts,trained,blind,revision,transfer,primary,calibration,mixed,application}
run_study() {
    local module="$1"
    shift
    "$python_bin" -B -m "role_memory.$module" "$@"
}
model=("$NERVA_LAB" "$data" "$base" "$out/trained")
run_study contexts "$NERVA_LAB" "$data" "$out/contexts"
run_study train "$NERVA_LAB" "$data" "$base" "$out/contexts" "$out/trained"
sha256sum "$out"/{contexts,trained}/* >"$out/selection.sha256"
run_study blind "${model[@]}" "$out/blind"
run_study revision "$NERVA_LAB" "$data" "$out/contexts" "$out/revision"
run_study transfer "${model[@]}" "$out/blind" "$out/transfer"
sha256sum "$out"/{blind,transfer,revision}/* >"$out/answers.sha256"
sha256sum --quiet -c "$out"/{inputs,selection,answers}.sha256
run_study assessment "$data" "$out/trained" "$out/blind" "$out/primary" \
    --updates "$out/transfer" "${references[@]}"

# Follow-up arose after the primary evaluation. Calibration uses validation only.
run_study integration "${model[@]}" "$out/calibration"
sha256sum "$out"/calibration/* >"$out/calibration.sha256"
run_study integration "${model[@]}" "$out/mixed" --calibration "$out/calibration"
sha256sum "$out"/mixed/* >"$out/mixed.sha256"
run_study assessment "$data" "$out/trained" "$out/blind" "$out/mixed" \
    --updates "$out/mixed" "${references[@]}"
if [[ $# == 5 ]]; then
    idx="$("$python_bin" -B -c 'import json,sys
print(int(json.load(open(sys.argv[1]))["reference"].removeprefix("gelectra")))' "$out/primary/report.json")"
    reference=(--reference "${references[idx]}")
fi
run_study contrasts "$data" "$out/mixed" "$out/mixed" "${reference[@]}"
cp "$base/best.json.gz" "$out"/trained/{joint.json.gz,sequence.json.gz,selection.json} \
    "$out/calibration/integration.json" "$out/application/"
(cd "$out/application" && sha256sum ./*.gz ./*.json >SHA256SUMS)
mkdir "$out/personal"
run_study application predict "$NERVA_LAB" "$data" "$out/application" "$out/mixed" "$out/personal"
sha256sum "$out"/personal/application.json.gz >"$out/personal.sha256"
run_study application assess "$data" "$out/personal" "$out/personal"
cd "$out"
sha256sum --quiet -c ./*.sha256
sha256sum ./*.sha256 {contexts,trained,blind,revision,transfer,primary,calibration,mixed,application,personal}/* >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
printf 'Anwendung in %s/application\n' "$out"
