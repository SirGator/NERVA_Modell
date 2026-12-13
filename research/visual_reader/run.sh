#!/usr/bin/env bash
# One stage per call. Each stage writes into a new directory.
set -euo pipefail
umask 077
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
py="${PASSAGE_PYTHON:-python3}"
: "${VISUAL_DATA:?Absoluter Pfad zu GermanQuAD}"
: "${VISUAL_WORK:?Absolutes privates Arbeitsverzeichnis}"
: "${VISUAL_BINARY:?Absoluter Pfad zu visual_read}"
cd "$root"
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$root${VISUAL_DEPS:+:$VISUAL_DEPS}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false
base="$VISUAL_WORK"
data="$VISUAL_DATA"
fit="$base/lernen"
pages="$base/seiten"
testpages="$pages/test"
questions="$testpages/questions.json"
answers="$base/fragen"
aux="$base/zusatz"
mode="${1:-}"
case "$mode" in
    lernen|seiten|fragen|zusatz|kanaele|transfer|werten) ;;
    *) echo "Aufruf: $0 lernen|seiten|fragen|zusatz|kanaele|transfer|werten" >&2; exit 2 ;;
esac
out="$base/$mode"
mkdir "$out"
run_visual() {
    local task="$1"
    shift
    "$py" -B -m "visual_reader.$task" "$@"
}
check_stage() {
    (cd "$1" && sha256sum --quiet -c SHA256SUMS)
}
mkdir "$out/visual_reader"
cp "$root"/visual_reader/*.{py,sh,md,sha256} "$out/visual_reader/"
export PYTHONPATH="$out:$PYTHONPATH"
sha256sum "$out"/visual_reader/* "$VISUAL_BINARY" "$data"/*.parquet >"$out/inputs.sha256"
case "$mode" in
    lernen)
        (cd /usr/share/fonts && sha256sum --quiet -c "$root/visual_reader/fonts.sha256")
        mkdir "$fit/strips"
        run_visual teach "$data" "$fit/strips"
        run_visual train "$fit/strips" "$fit"
        run_visual native "$fit" "$fit/projection.json"
        ;;
    seiten)
        : "${VISUAL_TESSDATA:?Verzeichnis mit deu.traineddata}"
        check_stage "$fit"
        mkdir "$out/dev" "$testpages" "$out/original"
        run_visual pages "$data" dev "$out/dev"
        run_visual contrast "$VISUAL_BINARY" "$fit" "$fit/projection.json" "$out/dev" "$out"
        gamma="$("$py" -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["chosen"]["gamma"])' "$out/response.json")"
        run_visual pages "$data" test "$testpages"
        cp "$testpages/original.json" "$out/original/text.json"
        for i in 0 4 11; do
            mkdir "$out"/{visual,gamma,reference}_"$i"
            run_visual scan "$VISUAL_BINARY" "$fit" "$fit/projection.json" "$testpages/$i" "$out/visual_$i/text.json"
            run_visual certify "$VISUAL_BINARY" "$fit" "$fit/projection.json" "$testpages/$i" "$out/visual_$i/text.json" "$out/visual_$i/certificate.json"
            run_visual scan "$VISUAL_BINARY" "$fit" "$fit/projection.json" "$testpages/$i" "$out/gamma_$i/text.json" --gamma "$gamma"
            run_visual reference "$VISUAL_TESSDATA" "$testpages/$i" "$out/reference_$i/text.json"
        done
        ;;
    fragen)
        : "${VISUAL_READER:?Verzeichnis mit beiden Fragenlesern}"
        check_stage "$pages"
        for key in original {reference,visual,gamma}_{0,4,11}; do
            mkdir "$out/$key"
            cp "$pages/$key/text.json" "$out/$key/text.json"
            run_visual parts "$VISUAL_READER" "$data/representation" "$questions" "$out/$key/text.json" "$out/$key"
        done
        "$py" -B - "$out" <<'PY'
from pathlib import Path
import sys
from visual_reader.image import write
folder = Path(sys.argv[1])
write(folder/"paths.json", {p.parent.name:str(p.parent) for p in sorted(folder.glob("*/answers.json"))})
PY
        ;;
    zusatz)
        : "${VISUAL_READER:?Verzeichnis mit beiden Fragenlesern}"
        : "${VISUAL_QWEN:?Lokales Modellverzeichnis für Ollama}"
        check_stage "$pages"
        "$py" -B - "$questions" "$out/queries.json" <<'PY'
import random,sys
from visual_reader.image import read, write
rows = [dict(id=r["id"], question=r["question"]) for r in read(sys.argv[1])]
random.Random(10143).shuffle(rows)
write(sys.argv[2],rows)
PY
        mkdir "$out/qwen"
        for key in original visual_11; do
            mkdir "$out/$key"
            run_visual locate "$VISUAL_READER" "$data/representation" "$out/queries.json" "$pages/$key/text.json" "$out/$key"
        done
        run_visual compare "$data" "$questions" "$pages/visual_11/text.json" "$VISUAL_QWEN" "$out/qwen"
        ;;
    kanaele)
        check_stage "$fit"
        check_stage "$pages"
        for signals in level change; do
            dest="$out/$signals"
            mkdir "$dest"
            run_visual train "$fit/strips" "$dest" --signals "$signals"
            run_visual native "$dest" "$dest/projection.json"
            for i in 0 4 11; do
                run_visual scan "$VISUAL_BINARY" "$dest" "$dest/projection.json" "$testpages/$i" "$dest/face-$i.json" --threads 1
            done
        done
        ;;
    transfer)
        : "${VISUAL_READER:?Verzeichnis mit beiden Fragenlesern}"
        : "${VISUAL_MLQA:?Deutsche MLQA-Entwicklungsdatei}"
        check_stage "$fit"
        check_stage "$pages"
        check_stage "$answers"
        check_stage "$base/kanaele"
        sha256sum "$VISUAL_MLQA" >>"$out/inputs.sha256"
        mkdir "$out"/{mlqa,original,visual_12,level_12}
        run_visual pages "$VISUAL_MLQA" mlqa "$out/mlqa"
        cp "$out/mlqa/original.json" "$out/original/text.json"
        for key in visual_12 level_12; do
            dest="$fit"
            if [[ "$key" == level_12 ]]; then dest="$base/kanaele/level"; fi
            run_visual scan "$VISUAL_BINARY" "$dest" "$dest/projection.json" "$out/mlqa/12" "$out/$key/text.json" --threads 1
        done
        for key in original visual_12 level_12; do
            run_visual parts "$VISUAL_READER" "$data/representation" "$out/mlqa/questions.json" "$out/$key/text.json" "$out/$key"
        done
        for i in 0 4 11; do
            dest="$out/level_$i"
            mkdir "$dest"
            cp "$base/kanaele/level/face-$i.json" "$dest/text.json"
            run_visual parts "$VISUAL_READER" "$data/representation" "$questions" "$dest/text.json" "$dest"
        done
        ;;
    werten)
        check_stage "$pages"
        check_stage "$answers"
        run_visual score "$data" "$testpages" "$answers/paths.json" "$out"
        if [[ -d "$aux" ]]; then
            check_stage "$aux"
            run_visual followup "$data" "$testpages" "$pages/visual_11/text.json" "$out/cases.json" \
                "$aux/visual_11" "$aux/original" "$aux/qwen" "$out"
        fi
        if [[ -d "$base/kanaele" ]]; then
            check_stage "$fit"
            check_stage "$base/kanaele"
            run_visual channels "$data" "$testpages" "$answers/paths.json" "$fit" \
                "$base/kanaele/level" "$base/kanaele/change" "$out/channels.json"
        fi
        if [[ -d "$base/transfer" ]]; then
            : "${VISUAL_MLQA:?Deutsche MLQA-Entwicklungsdatei}"
            check_stage "$base/transfer"
            mkdir "$out/level" "$out/inter"
            "$py" -B - "$base/transfer" "$answers/paths.json" "$out" <<'PY'
from pathlib import Path
import sys
from visual_reader.image import read, write
folder, paths, out = map(Path,sys.argv[1:])
original = read(paths)
write(out/"inter/paths.json",{k:str(folder/k) for k in ("original","visual_12","level_12")})
both = {k:v for k,v in original.items() if k=="original" or k.startswith("visual_")}
both.update({k:str(folder/k) for k in ("level_0","level_4","level_11")})
write(out/"level/paths.json",both)
PY
            run_visual score "$VISUAL_MLQA" "$base/transfer/mlqa" "$out/inter/paths.json" "$out/inter" --part mlqa
            run_visual score "$data" "$testpages" "$out/level/paths.json" "$out/level"
            run_visual diagnostics "$out" "$out/diagnostics.json"
        fi
        ;;
esac
sha256sum --quiet -c "$out/inputs.sha256"
(cd "$out" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
echo "Ergebnisse in $out"
