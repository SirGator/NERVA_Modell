#!/usr/bin/env bash
# Vorbereitete Leser bleiben fest. Die Quellenprüfung lernt aus 1024 Fragen.
set -euo pipefail
umask 077
if (( $# != 3 )); then
    echo "Aufruf  $0 DATEN XQUAD_DE_JSON NEUES_ZIEL" >&2
    exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 TOKENIZERS_PARALLELISM=false
py="${PASSAGE_PYTHON:-python3}"
binary="$(realpath -e "${PASSAGE_BINARY:?Pfad zum gebauten fast_memory fehlt.}")"
weights="$(realpath -e "${PASSAGE_WEIGHTS:?Verzeichnis mit Lesern fehlt.}")"
base="$(realpath -e "$1")"
xquad="$(realpath -e "$2")"
mkdir "$3"
out="$(realpath -e "$3")"
mkdir "$out"/{data,index,fit,dev,xquad,test,results}
sha256sum "$binary" "$base"/{train,test}.parquet "$base"/representation/{tokenizer.json,*.onnx} \
    "$weights"/{own,semantic}/{training.json,reader.pt} "$xquad" \
    "$root"/{passage_memory,document_memory}/*.py "$root"/document_memory/*.{md,sh} >"$out/inputs.sha256"
previous=()
if [[ -d "$weights/cache" ]]; then
    previous=(--old "$weights/cache")
fi
"$py" -B -m document_memory.corpus "$base" "$xquad" "$out/data" "${previous[@]}"
"$py" -B -m document_memory.index "$out/data" "$out/index"
model=("$binary" "$weights" "$out/data" "$out/index")
"$py" -B -m document_memory.fit "${model[@]}" "$out/fit"
"$py" -B -m document_memory.develop "${model[@]}" "$out/fit/source.json" "$base" "$out/dev"
model+=("$out/dev/policy.json")
(cd "$out" && sha256sum data/*.json index/*.json fit/*.json dev/*.json >frozen.sha256)
for split in xquad test; do
    "$py" -B -m document_memory.run "${model[@]}" "$out/$split" "$split"
done
(cd "$out" && sha256sum xquad/*.json test/*.json >blind.sha256)
"$py" -B -m document_memory.score "${model[@]}" "$out" "$base" "$xquad" "$out/results"
(cd "$out" && sha256sum --quiet -c inputs.sha256 frozen.sha256 blind.sha256 &&
    sha256sum inputs.sha256 frozen.sha256 blind.sha256 results/*.json >SHA256SUMS)
if [[ "${DOCUMENT_EXTEND:-0}" == 1 ]]; then
    mkdir -p "$out"/more/{xquad,test,results}
    for split in xquad test; do
        "$py" -B -m document_memory.extend "${model[@]}" "$out" "$out/more/$split" "$split"
    done
    (cd "$out" && sha256sum more/{xquad,test}/*.json >more/blind.sha256)
    "$py" -B -m document_memory.compare "$out/data" "$out/index" "$out" \
        "$out/more" "$base" "$xquad" "$out/more/results"
    (cd "$out" && sha256sum --quiet -c SHA256SUMS inputs.sha256 frozen.sha256 blind.sha256 more/blind.sha256 &&
        sha256sum more/blind.sha256 more/results/*.json >more/SHA256SUMS)
fi
