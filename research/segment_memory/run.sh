#!/usr/bin/env bash
# Portable CPU study. Keep the previous reader, the inputs and the destination separate.
set -euo pipefail
umask 077
if [[ $# != 4 && $# != 5 ]]; then
    echo "segment_memory/run.sh DATEN RUECKWEG NEUER_ORDNER REFERENZ_ODER_MINUS [KONTEXTE]" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(realpath -e -- "$1")"
base="$(cd "$2" && pwd)"
files=("$base/SHA256SUMS")
(cd "$base" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
if [[ -f "$data" ]]; then
    [[ $# == 4 ]] || { echo "MTOP verwendet die eigenen Kontexte." >&2; exit 2; }
    contexts="$base/contexts"
    files+=("$data")
else
    [[ $# == 5 ]] || { echo "Für MASSIVE bitte den Ordner contexts angeben." >&2; exit 2; }
    contexts="$(cd "$5" && pwd)"
    files+=("$data"/*.parquet)
fi
refs=()
if [[ "$4" != - ]]; then
    ref="$(cd "$4" && pwd)"
    refs=(--reference "$ref")
    files+=("$ref/reference.json.gz")
fi
bin="${NERVA_LAB:-$base/target/release/examples/fast_memory}"
test -x "$bin" || { echo "Bitte NERVA_LAB auf das Programm fast_memory setzen." >&2; exit 2; }
mkdir -- "$3"
out="$(cd "$3" && pwd)"
cd "$root"
export PYTHONPATH="$root" PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
python_bin="${PYTHON:-python3}"
sha256sum "$bin" "${files[@]}" "$contexts/contexts.json.gz" \
    "$root"/{allocation,clarification,capability_lab,corroboration,role_memory,role_feedback,segment_memory}/*.py \
    "$root"/segment_memory/{*.md,*.sh} >"$out/inputs.sha256"
run_study() {
    local module="$1"
    shift
    "$python_bin" -B -m "segment_memory.$module" "$@"
}
seal_outputs() {
    local name="$1"
    shift
    sha256sum "$@" >"$out/$name.sha256"
    sha256sum --quiet -c "$out"/*.sha256
}
cd "$out"
mkdir readers development blind results application
forward=("$bin" "$data" "$base" readers)
run_study fit "$bin" "$data" "$contexts" "$base" readers
run_study trial predict "${forward[@]}" development
seal_outputs readers readers/* development/*
run_study trial predict "${forward[@]}" blind --settings development
seal_outputs answers blind/*
run_study trial assess "$data" development blind results "${refs[@]}"
extra=()
bound=()
if [[ -f "$data" ]]; then
    mkdir inner policy trees links decision joined
    run_study teach "$bin" "$data" inner
    run_study study select "${forward[@]}" development inner policy
    seal_outputs inner inner/* policy/*
    run_study study predict "$bin" "$data" development blind inner policy trees
    external=()
    if [[ "$4" != - ]]; then
        run_study study compare "$bin" "$data" inner policy "$ref" trees
        external=(--reference trees)
    fi
    seal_outputs trees trees/*
    run_study assessment "$data" policy trees results "${external[@]}"

    # Discontinuous spans were explored after the first tree comparison.
    run_study joining "$bin" "$data" links
    run_study bind select "${forward[@]}" development inner policy links decision
    seal_outputs links links/* decision/*
    binding=("$bin" "$data" development inner policy links decision)
    run_study bind predict "${binding[@]}" blind joined
    if [[ "$4" != - ]]; then
        run_study bind predict "${binding[@]}" "$ref" joined --reference
        external=(--reference joined)
    fi
    seal_outputs joined joined/*
    run_study limits "$data" decision joined trees results "${external[@]}"
    extra=(--inner inner policy links decision)
    bound=(--bound joined)
fi
run_study pack "$base" readers development model "${extra[@]}"
seal_outputs index model/*
run_study application predict "$bin" "$data" model blind application "${bound[@]}"
seal_outputs app application/application.json.gz
if [[ -f "$data" ]]; then
    run_study application assess "$data" application application
fi
sha256sum ./*.sha256 */* >SHA256SUMS
sha256sum --quiet -c SHA256SUMS ./*.sha256
printf 'Anwendung in %s/model\n' "$out"
