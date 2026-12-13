#!/usr/bin/env bash
# Aufruf aus beliebigen Verzeichnissen. Ohne Dateinamen läuft das Beispiel.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
mode=semantic
gate=1
args=()
for arg in "$@"; do
    case "$arg" in
        --eigen) mode=own; gate=0 ;;
        --ohne-pruefung) gate=0 ;;
        -h|--help)
            echo "Aufruf  $0 [--eigen] [--ohne-pruefung] [--details] [--json] [DATEI [--frage TEXT] ...]"
            echo "Ohne Argumente läuft das Beispiel. Bei eigener Datei stehen Fragen auf der Standardeingabe oder hinter --frage."
            echo "--eigen verwendet ausschließlich eigene Wortmerkmale. Die Belegprüfung benötigt den Leser mit MiniLM."
            exit 0 ;;
        *) args+=("$arg") ;;
    esac
done
: "${PASSAGE_BINARY:?Pfad zum gebauten fast_memory fehlt.}"
: "${PASSAGE_WEIGHTS:?Verzeichnis mit Lesern und Entwicklungswerten fehlt.}"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 TOKENIZERS_PARALLELISM=false
py="${PASSAGE_PYTHON:-python3}"
threshold="$("$py" -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["threshold"])' "$PASSAGE_WEIGHTS/$mode-development.json")"
cmd=("$py" -B -m passage_memory.ask --binary "$PASSAGE_BINARY" --weights "$PASSAGE_WEIGHTS/$mode" --threshold "$threshold")
if [[ "$mode" == semantic ]]; then
    : "${PASSAGE_REPRESENTATION:?Verzeichnis mit MiniLM und Tokenizer fehlt.}"
    cmd+=(--representation "$PASSAGE_REPRESENTATION")
fi
if ((gate)); then cmd+=(--gate "$PASSAGE_WEIGHTS/gate.json"); fi
example=1
for arg in "${args[@]}"; do
    case "$arg" in
        --json|--details|--echo) ;;
        *) example=0 ;;
    esac
done
if ((example)); then
    exec "${cmd[@]}" --echo "${args[@]}" "$root/passage_memory/beispiel.txt" <"$root/passage_memory/fragen.txt"
fi
exec "${cmd[@]}" "${args[@]}"
