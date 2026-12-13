#!/usr/bin/env bash
# The previous GermanQuAD experiment supplies frozen vectors, the first reader and ranked passages.
set -euo pipefail
umask 077
if (( $# != 5 )); then
    echo "Aufruf  $0 DATEN SUCHE MLQA_JSON MLQA_BEWERTUNG NEUES_ZIEL" >&2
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
search="$(realpath -e "$2")"
mlqa="$(realpath -e "$3")"
official="$(realpath -e "$4")"
mkdir "$5"
out="$(realpath -e "$5")"
mkdir "$out"/{external,learned,dev,paired,held,extra,mlqa,test,found}
mkdir -p "$out"/results/{mlqa,test,found}
sha256sum "$data"/{train,test}.parquet "$data"/representation/{tokenizer.json,*.onnx} \
    "$binary" "$original" "$mlqa" "$official" "$first"/{reader.pt,training.json} \
    "$search"/{frozen.sha256,blind.sha256,data/mixed-bank.json,test/{live,decisions}.json} \
    "$root"/{context_memory,document_memory,passage_memory}/*.py \
    "$root"/examples/context_read.rs "$root"/context_memory/{run.sh,PLAN.md} >"$out/inputs.sha256"
(cd "$search" && sha256sum --quiet -c frozen.sha256 blind.sha256)
pairs=("$py" -B -m context_memory.pairs "$data" "$out/external")
if [[ -n "${CONTEXT_LEARNED:-}" ]]; then
    learned="$(realpath -e "$CONTEXT_LEARNED")"
    sha256sum "$learned"/{reader.pt,training.json} >>"$out/inputs.sha256"
    cp "$learned"/{reader.pt,training.json} "$out/learned/"
else
    "${pairs[@]}" "$out/paired" fit
fi
"${pairs[@]}" "$out/paired" dev
if [[ -z "${CONTEXT_LEARNED:-}" ]]; then
    "$py" -B -m context_memory.fit "$data" "$search/data/vectors" "$out/paired" "$out/learned"
fi
both=("$binary" "$original" "$first" "$out/learned")
"$py" -B -m context_memory.develop "${both[@]}" "$data" "$search/data/vectors" "$out/paired" "$out/dev"
(cd "$out" && sha256sum learned/{reader.pt,training.json} dev/*.json >frozen.sha256)
"$py" -B -m context_memory.external "$mlqa" "$data" "$out/external"
"${pairs[@]}" "$out/held" mlqa
"${pairs[@]}" "$out/held" test
"$py" -B -m context_memory.questions "$data" "$out/given.json"
"$py" -B -m context_memory.questions "$data" "$out/found.json" \
    --live "$search" --bank "$search/data/mixed-bank.json"
"$py" -B -m context_memory.additional "$data" "$out/found.json" "$out/held" "$out/extra"
blind=("$py" -B -m context_memory.blind "${both[@]}")
decision="$out/dev/decision.json"
"${blind[@]}" "$out/external/prompts.json" "$out/external/vectors" "$out/held" "$decision" "$out/mlqa"
"${blind[@]}" "$out/given.json" "$search/data/vectors" "$out/held" "$decision" "$out/test"
"${blind[@]}" "$out/found.json" "$search/data/vectors" "$out/extra" "$decision" "$out/found"
(cd "$out" && sha256sum {mlqa,test,found}/*.json {dev,mlqa,test,found}/signals/*.npz \
    given.json found.json external/prompts.json >blind.sha256)
for part in mlqa test found; do
    case "$part" in
        mlqa) questions="$out/external/prompts.json" ;;
        test) questions="$out/given.json" ;;
        found) questions="$out/found.json" ;;
    esac
    "$py" -B -m context_memory.score "$data" "$questions" "$out/$part" "$decision" \
        "$out/results/$part" "$part" --source "$mlqa" --script "$official"
done
"$py" -B -m context_memory.replay "$binary" "$out"/{dev,mlqa,test,found} >"$out/replay.log"
(cd "$out" && sha256sum --quiet -c inputs.sha256 frozen.sha256 blind.sha256 &&
    sha256sum inputs.sha256 frozen.sha256 blind.sha256 results/*/*.json replay.log >SHA256SUMS)
