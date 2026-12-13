#!/usr/bin/env bash
# Die Quellen müssen bereits vorliegen. Das Ziel muss neu sein.
set -euo pipefail
umask 077
if [[ $# != 2 ]]; then
    echo "Aufruf  $0 QUELLEN NEUES_ZIEL" >&2
    exit 2
fi
: "${PASSAGE_BINARY:?Pfad zum gebauten fast_memory fehlt.}"
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 TOKENIZERS_PARALLELISM=false
py="${PASSAGE_PYTHON:-python3}"
data="$(cd "$1" && pwd)"
binary="$(realpath -e "$PASSAGE_BINARY")"
mkdir "$2"
out="$(cd "$2" && pwd)"
mkdir "$out"/{own,semantic,reader,gate,locations}
"$py" -B -m passage_memory.sources "$data" --check-only >"$out/data.sha256"
sha256sum "$binary" "$root"/passage_memory/*.{py,sh,md} >"$out/inputs.sha256"
"$py" -B -m passage_memory.encode "$data" "$out/cache"
"$py" -B -m passage_memory.train "$data" "$out/cache" "$out/own"
"$py" -B -m passage_memory.train "$data" "$out/cache" "$out/semantic" --semantic
sha256sum "$out"/{own,semantic}/{reader.pt,training.json} >"$out/weights.sha256"
"$py" -B -m passage_memory.assess "$binary" "$data" "$out/cache" "$out" "$out/reader"
"$py" -B -m passage_memory.integreat "$data/dataset.json" "$data/representation" "$out/other"
"$py" -B -m passage_memory.evidence "$binary" "$out/semantic" "$out/other" "$data/dataset.json" \
    "$out/reader/semantic-development.json" "$out/gate"
"$py" -B -m passage_memory.location "$binary" "$out/semantic" "$out/other" "$data/dataset.json" \
    "$out/gate" "$out/locations"
"$py" -B -m passage_memory.replay "$binary" "$data" "$out/reader" "$out/gate"
cp "$out"/reader/*-development.json "$out"/gate/gate.json "$out/"
(cd "$data" && sha256sum --quiet -c "$out/data.sha256")
(cd "$out" && sha256sum --quiet -c inputs.sha256 weights.sha256 &&
    sha256sum *.sha256 *-development.json gate.json reader/* gate/* locations/* >SHA256SUMS)
