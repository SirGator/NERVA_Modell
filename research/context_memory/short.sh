#!/usr/bin/env bash
# Separate, nach der Hauptmessung geplante Prüfung zur Antwortlänge.
set -euo pipefail
umask 077
if (( $# != 6 )); then
    echo "Aufruf  $0 DATEN HAUPTLAUF MLQA_TEST MLQA_DEV MLQA_BEWERTUNG NEUES_ZIEL" >&2
    exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 TOKENIZERS_PARALLELISM=false
py="${PASSAGE_PYTHON:-python3}"
first="$(realpath -e "${PASSAGE_WEIGHTS:?Leser fehlt.}")/semantic"
original="$(realpath -e "${PASSAGE_BINARY:?fast_memory fehlt.}")"
binary="$(realpath -e "${CONTEXT_BINARY:?context_read fehlt.}")"
data="$(realpath -e "$1")"
main="$(realpath -e "$2")"
test="$(realpath -e "$3")"
extra="$(realpath -e "$4")"
official="$(realpath -e "$5")"
(cd "$main" && sha256sum --quiet -c SHA256SUMS inputs.sha256 frozen.sha256 blind.sha256)
mkdir "$6"
out="$(realpath -e "$6")"
mkdir "$out"/{style,external,paired,blind,results}
sha256sum "$data"/train.parquet "$data"/representation/{tokenizer.json,*.onnx} \
    "$binary" "$original" "$official" "$first"/{reader.pt,training.json} \
    "$main"/{SHA256SUMS,learned/{reader.pt,training.json},dev/{decision,decisions}.json} \
    "$root"/{context_memory,document_memory,passage_memory}/*.py \
    "$root"/context_memory/{short.sh,BRIEF.md} >"$out/inputs.sha256"
"$py" -B -m context_memory.brief "$binary" "$data" "$main/dev" "$out/style"
cp "$main/dev/decision.json" "$out/style/"
(cd "$out" && sha256sum style/*.json >frozen.sha256)
sha256sum "$test" "$extra" >>"$out/inputs.sha256"
"$py" -B -m context_memory.external "$extra" "$data" "$out/external" --extra
"$py" -B -m context_memory.pairs "$data" "$out/external" "$out/paired" mlqa
"$py" -B -m context_memory.fresh run "$binary" "$original" "$first" "$main/learned" \
    "$out/external/prompts.json" "$out/external/vectors" "$out/paired" \
    "$out/style/decision.json" "$out/style/brief.json" "$out/blind"
(cd "$out" && sha256sum blind/*.json blind/signals/*.npz external/prompts.json >blind.sha256 &&
    sha256sum --quiet -c inputs.sha256 frozen.sha256 blind.sha256)
"$py" -B -m context_memory.fresh evaluate "$extra" "$test" "$out/external/prompts.json" \
    "$out/blind" "$official" "$out/results"
"$py" -B -m context_memory.replay "$binary" "$out/blind" >"$out/replay.log"
(cd "$out" && sha256sum --quiet -c inputs.sha256 frozen.sha256 blind.sha256 &&
    sha256sum inputs.sha256 frozen.sha256 blind.sha256 results/*.json replay.log >SHA256SUMS)
