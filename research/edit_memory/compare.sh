#!/usr/bin/env bash
# Hold candidate search and learning labels constant when comparing linear readouts.
set -euo pipefail
umask 077
if (( $# != 5 )); then
    echo "Aufruf  $0 DATEN MZSRE_JSON GERMANQUAD_ANTWORTEN HAUPTVERSUCH NEUES_ZIEL" >&2
    exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
py="${PASSAGE_PYTHON:-python3}"
base="$(realpath -e "$1")"
source="$(realpath -e "$2")"
slow="$(realpath -e "$3")"
study="$(realpath -e "$4")"
mkdir "$5"
cd "$5"
mkdir model
(cd "$study" && sha256sum --quiet -c SHA256SUMS *.sha256 {change,regime,german}/*.sha256)
sha256sum "$study/SHA256SUMS" "$source" "$slow"/{audit,decisions}.json \
    "$base"/{test.parquet,representation/*.onnx,representation/tokenizer.json} \
    "$root"/{edit_memory,passage_memory,context_memory,document_memory}/*.py \
    "$root"/edit_memory/{CONTROLS.md,ONLINE.md,compare.sh} >inputs.sha256
run_module() {
    local module="$1"
    shift
    "$py" -B -m "edit_memory.$module" "$@"
}
run_module controls train "$study" rule.json
run_module online train "$study" model
cp "$study"/model/{edit_read,edit_trace,background.json,background.npy} model/
sha256sum rule.json model/* >frozen.sha256
run_module controls infer "$study" rule.json raw.json
run_module online predict "$study" .
run_module identity run model/edit_read model/gate.json model/care.json "$source" "$study/data" \
    "$base/representation" model "$study/german/input" replies.json
sha256sum raw.json predictions.json replies.json >blind.sha256
sha256sum --quiet -c inputs.sha256 frozen.sha256 blind.sha256
run_module controls assess "$study" raw.json controls.json
run_module online evaluate "$study" raw.json .
run_module identity evaluate "$study/data" "$study/german/input" replies.json "$slow" "$base" identity.json
sha256sum --quiet -c inputs.sha256 frozen.sha256 blind.sha256
sha256sum *.sha256 controls.json report.json identity.json >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
