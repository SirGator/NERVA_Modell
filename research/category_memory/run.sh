#!/usr/bin/env bash
# New readers and the follow-up on unseen words use only the CPU.
set -euo pipefail
umask 077
if [[ $# != 5 ]]; then
    echo "category_memory/run.sh DATEN SEGMENTLAUF KONTEXTE NEUER_ORDNER REFERENZ_ODER_MINUS" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(realpath -e -- "$1")"
base="$(cd "$2" && pwd)"
context="$(cd "$3" && pwd)"
(cd "$base"; sha256sum --quiet -c SHA256SUMS ./*.sha256)
files=("$base/SHA256SUMS" "$context/contexts.json.gz")
if [[ -f "$data" ]]; then files+=("$data"); else files+=("$data"/*.parquet); fi
ref=()
if [[ "$5" != - ]]; then
    source_dir="$(cd "$5" && pwd)"
    files+=("$source_dir/reference.json.gz")
    ref=(--reference "$source_dir")
    if [[ -f "$data" ]]; then test -f "$base/joined/hybrid.json.gz"; fi
fi
bin="$(realpath -e -- "${NERVA_LAB:?Bitte den Pfad zu fast_memory setzen.}")"
test -x "$bin"
mkdir -- "$4"
out="$(cd "$4" && pwd)"
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 PYTHONPATH="$root"
cd "$out"
sha256sum "$bin" "${files[@]}" "$root"/{allocation,clarification,capability_lab,corroboration,role_memory,role_feedback,segment_memory,category_memory}/*.py \
    "$root"/category_memory/{*.md,*.sh} >inputs.sha256
run_study() {
    local module="$1"
    shift
    "${PYTHON:-python3}" -B -m "category_memory.$module" "$@"
}
seal_outputs() {
    local name="$1"
    shift
    sha256sum "$@" >"$name.sha256"
    sha256sum --quiet -c ./*.sha256
}
mkdir words readers development meter baseline blind grade stable local temporary contrast
run_study learn "$bin" "$data" words
seal_outputs groups words/*
run_study train "$bin" "$data" "$context" words readers
run_study currents "$bin" "$data" "$base" meter eval
run_study study select "$bin" "$data" meter words readers development
seal_outputs selection readers/* meter/* development/*
run_study currents "$bin" "$data" "$base" baseline test
run_study study predict "$bin" "$data" "$base" baseline words readers development blind
seal_outputs predictions baseline/* blind/*
run_study assess "$data" "$base" words development blind grade "${ref[@]}"
run_study stability "$bin" words stable
run_study index "$base" words readers development model
run_study context "$bin" "$data" "$base" model meter local
seal_outputs context grade/* stable/* model/* local/*
run_study context "$bin" "$data" "$base" model baseline temporary --policy local --blind blind
seal_outputs temporary temporary/*
run_study contrast "$data" words local temporary contrast
sha256sum ./*.sha256 */* >SHA256SUMS
sha256sum --quiet -c SHA256SUMS ./*.sha256
printf 'Wortgruppen in %s/model\n' "$out"
