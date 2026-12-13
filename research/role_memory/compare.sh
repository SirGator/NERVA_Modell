#!/usr/bin/env bash
# Additional sensitivity analysis after the original reference evaluation.
set -euo pipefail
umask 077
if [[ $# != 6 ]]; then
    echo "role_memory/compare.sh DE ENCODER GELECTRA_1 GELECTRA_10 CPU_LAUF NEUER_ORDNER" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(cd "$1" && pwd)"
encoder="$(cd "$2" && pwd)"
first="$(cd "$3" && pwd)"
second="$(cd "$4" && pwd)"
study="$(cd "$5" && pwd)"
mkdir -- "$6"
out="$(cd "$6" && pwd)"
cd "$root"
export PYTHONPATH="${ENCODER_EXTRA:+$ENCODER_EXTRA:}$root" PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
export CUBLAS_WORKSPACE_CONFIG=:4096:8 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1
python_bin="${ENCODER_PYTHON:-python3}"
(cd "$study" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
sha256sum "$data"/*.parquet "$encoder"/{config.json,vocab.txt,revision} \
    "$first"/{development.json,joint.safetensors,reference.json.gz} \
    "$second"/{development.json,joint.safetensors,reference.json.gz} \
    "$study/SHA256SUMS" "$root"/{allocation,clarification,capability_lab,corroboration,role_memory}/*.py \
    "$root"/role_memory/{DECODER.md,compare.sh} >"$out/inputs.sha256"
mkdir "$out"/{choice,answers,results}
run_check() {
    local module="$1"
    shift
    "$python_bin" -B -m "role_memory.$module" "$@"
}
model=("$data" "$encoder" "$first" "$second" "$study/mixed")
run_check decoder "${model[@]}" "$out/choice" --device "${DEVICE:-cuda}"
sha256sum "$out"/choice/* >"$out/choice.sha256"
run_check decoder "${model[@]}" "$out/answers" --device "${DEVICE:-cuda}" --calibration "$out/choice"
sha256sum "$out"/answers/* >"$out/answers.sha256"
sha256sum --quiet -c "$out"/{inputs,choice,answers}.sha256
run_check assessment "$data" "$study/trained" "$study/blind" "$out/results" \
    --references "$out/answers" --updates "$out/answers"
run_check contrasts "$data" "$study/mixed" "$out/results" --reference "$out/answers"
run_check overlap "$data" "$study/mixed" "$out/answers" "$out/results"
cd "$out"
sha256sum --quiet -c ./*.sha256
sha256sum ./*.sha256 {choice,answers,results}/* >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
