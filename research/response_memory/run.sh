#!/usr/bin/env bash
# Rebuild the writer from pinned archives. No download and no network calls.
set -euo pipefail
umask 077
if [[ $# != 4 ]]; then
    echo 'run.sh GEM_ZIP MTOP_ZIP QWEN_ORDNER_ODER_- NEUER_ORDNER' >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
sg="$(realpath -e -- "$1")"
mtop="$(realpath -e -- "$2")"
external="$3"
bin="$(realpath -e -- "${NERVA_LAB:?Bitte den Pfad zu fast_memory setzen.}")"
test -x "$bin"
if [[ "$external" != - ]]; then
    external="$(cd "$external" && pwd)"
fi
mkdir -- "$4"
cd "$4"
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
export PYTHONPATH="$root${NERVA_SCORES:+:$NERVA_SCORES}"
mkdir data static history study scores
sha256sum "$sg" "$mtop" "$bin" "$root/response_memory/run.sh" \
    "$root"/{fast_memory,passage_memory,capability_lab,corroboration,allocation,clarification,role_memory,role_feedback,segment_memory,category_memory,continual_reader,response_memory}/*.py >inputs.sha256
if [[ "$external" != - ]]; then
    sha256sum "$external"/{0*.json,settings.json,qwen.json} >>inputs.sha256
fi
run_module() {
    local module="$1"
    shift
    "${PYTHON:-python3}" -B -m "response_memory.$module" "$@"
}
run_module corpus "$sg" "$mtop" data
sha256sum data/* >sealed.sha256
for mode in static history; do
    run_module order train "$bin" data "$mode" "$mode"
    sha256sum "$mode"/{training.json,plan.json.gz} >>sealed.sha256
    for part in eval test; do
        run_module order predict "$bin" data "$mode" "$part" "$mode"
        sha256sum "$mode/${part}_orders.json.gz" >>sealed.sha256
    done
done
run_module study forms data study
sha256sum study/{forms.json,words.json.gz} >>sealed.sha256
run_module study predict data static history study eval study
sha256sum study/eval_responses.json.gz >>sealed.sha256
run_module study select "$sg" "$mtop" data static history study study
sha256sum study/policy.json >>sealed.sha256
run_module study predict data static history study test study --policy study
sha256sum study/test_responses.json.gz >>sealed.sha256
run_module verify data static history scores/turns.txt
sha256sum --quiet -c inputs.sha256 sealed.sha256
run_module assessment "$sg" "$mtop" data static history study "$external" scores
sha256sum --quiet -c inputs.sha256 sealed.sha256
sha256sum inputs.sha256 sealed.sha256 scores/* >SHA256SUMS
