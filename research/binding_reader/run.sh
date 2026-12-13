#!/usr/bin/env bash
# Matched training and locked textual evaluations. Supply local inputs as absolute paths.
set -euo pipefail
umask 077
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
: "${BINDING_MODEL:?GELECTRA base folder}"
: "${BINDING_GERMAN:?GermanQuAD parquet folder}"
: "${BINDING_XQUAD:?xquad.de.json}"
: "${BINDING_MLQA:?de.json}"
: "${BINDING_BINARY:?compiled binding_read}"
: "${BINDING_WORK:?new or empty private experiment folder}"
python="${BINDING_PYTHON:-python3}"
device="${BINDING_DEVICE:-cuda}"
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1 TOKENIZERS_PARALLELISM=false
export CUBLAS_WORKSPACE_CONFIG=:4096:8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
for path in "$BINDING_MODEL" "$BINDING_GERMAN" "$BINDING_XQUAD" "$BINDING_MLQA" "$BINDING_BINARY" "$BINDING_WORK"
do
    [[ "$path" = /* ]] || { echo "Absolute Pfade erforderlich" >&2; exit 2; }
done
mkdir -p "$BINDING_WORK"
cd "$BINDING_WORK"
[[ -z "$(ls -A)" ]] || { echo "Leeres Arbeitsverzeichnis erforderlich" >&2; exit 2; }
for package in binding_reader visual_reader context_memory passage_memory document_memory fast_memory
do
    mkdir "$package"
    cp "$root/$package/"*.py "$package/"
done
cp "$root/visual_reader/fonts.sha256" visual_reader/
cp "$root/binding_reader/"*.md "$root/binding_reader/run.sh" binding_reader/
export PYTHONPATH="$PWD${BINDING_DEPS:+:$BINDING_DEPS}"
sha256sum */* "$BINDING_MODEL/"{model.safetensors,vocab.txt} "$BINDING_GERMAN/"{train,test}.parquet \
    "$BINDING_XQUAD" "$BINDING_MLQA" "$BINDING_BINARY" >inputs.sha256
run_reader() {
    local mod="$1"
    shift
    nice -n 13 "$python" -B -m "binding_reader.$mod" "$@"
}
nice -n 13 "$python" -B -m unittest binding_reader.test_binding
conditions=(paired additive)
if [[ "${BINDING_WITH_HELD:-1}" == 1 ]]; then conditions+=(held); fi
for mode in "${conditions[@]}"; do
    mkdir "$mode"
    run_reader learn "$BINDING_GERMAN" "$BINDING_MODEL" "$mode" "$mode" --device "$device" --micro 6
    sha256sum "$mode/"{fit.json,reader.safetensors} >"$mode/frozen.sha256"
done
for mode in "${conditions[@]}"; do
    sha256sum --quiet -c "$mode/frozen.sha256" inputs.sha256
    flags=()
    if [[ "$mode" == held ]]; then flags+=(--trained-held); fi
    for part in xquad test mlqa; do
        case "$part" in
            xquad) path="$BINDING_XQUAD" ;;
            test) path="$BINDING_GERMAN" ;;
            mlqa) path="$BINDING_MLQA" ;;
        esac
        target="$mode/$part"
        mkdir "$target"
        run_reader infer "$BINDING_MODEL" "$mode" "$BINDING_BINARY" "$path" "$part" "$target" \
            --device "$device" --batch 8 "${flags[@]}"
        sha256sum "$target/"{currents.bin,answers.json} >"$target/blind.sha256"
        run_reader audit "$BINDING_MODEL" "$BINDING_BINARY" "$path" "$part" "$target" "$target/audit.json"
        sha256sum --quiet -c "$target/blind.sha256"
    done
done
mkdir result
run_reader interaction "$BINDING_MODEL" "$BINDING_XQUAD" paired/xquad result
"$python" -B - <<'PY'
import os
from pathlib import Path
from binding_reader import data
cfg={k:os.environ["BINDING_"+k.upper()] for k in ("xquad","german","mlqa")}
cfg.update({m:str(Path(m).resolve()) for m in ("paired","additive")})
data.write("config.json",cfg)
PY
mkdir core
run_reader score config.json core --core
run_reader robustness config.json core/cases.json core/metrics.json
if [[ -d held ]]; then
    mkdir full
    run_reader held_score config.json held core/report.json full
fi
sha256sum --quiet -c inputs.sha256 */frozen.sha256 */*/blind.sha256
sha256sum inputs.sha256 */frozen.sha256 */*/blind.sha256 */*/audit.json config.json result/*.json core/*.json >SHA256SUMS
if [[ -d full ]]; then sha256sum full/*.json >>SHA256SUMS; fi
sha256sum --quiet -c SHA256SUMS
echo "Ergebnisse in $PWD"
