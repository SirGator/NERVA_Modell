#!/usr/bin/env bash
# Post-hoc checks with unchanged readers. No reference encoder needed.
set -euo pipefail
umask 077
if [[ $# != 3 ]]; then
    echo "role_feedback/followup.sh DATEN LAUF NEUER_ORDNER" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(realpath -e -- "$1")"
study="$(cd "$2" && pwd)"
bin="${NERVA_LAB:-$study/target/release/examples/fast_memory}"
test -x "$bin"
(cd "$study" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
mkdir -- "$3"
out="$(cd "$3" && pwd)"
cd "$root"
export PYTHONPATH="$root" PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
python_bin="${PYTHON:-python3}"
src=("$data")
if [[ -d "$data" ]]; then src=("$data"/*.parquet); fi
sha256sum "$bin" "$study/SHA256SUMS" "${src[@]}" \
    "$root"/{allocation,clarification,capability_lab,corroboration,role_memory,role_feedback}/*.py \
    "$root"/role_feedback/{*.md,*.sh} >"$out/inputs.sha256"
run_study() {
    local module="$1"
    shift
    "$python_bin" -B -m "role_feedback.$module" "$@"
}
model=("$bin" "$data" "$study")
for task in application offers; do
    run_study "$task" predict "${model[@]}" "$study/predictions" "$out"
    sha256sum "$out/$task.json.gz" >"$out/$task.sha256"
    run_study "$task" assess "$data" "$out" "$out"
done
run_study choice predict "${model[@]}" "$out"
sha256sum "$out/second.json" >"$out/selection.sha256"
run_study choice predict "${model[@]}" "$out" --settings "$out"
sha256sum "$out/second.json.gz" >"$out/predictions.sha256"
sha256sum --quiet -c "$out"/*.sha256
run_study choice assess "$data" "$out" "$out" "$study/predictions" "$out"
cd "$out"
sha256sum ./*.sha256 ./*.json ./*.gz >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
