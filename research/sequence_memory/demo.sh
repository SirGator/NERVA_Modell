#!/usr/bin/env bash
# Offene Eingabe oder mitgelieferte Beispiele. Unterricht benötigt zusätzlich PyTorch.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}"
: "${LESER:?Bitte LESER auf die trainierte model.json setzen.}"
if [[ -z "${MODEL:-}" ]]; then
    export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$root/../../Messungen/Lernspeicher/target}"
    (cd "$root"; cargo build --offline --quiet --locked --release --example fast_memory)
    MODEL="$CARGO_TARGET_DIR/release/examples/fast_memory"
fi
case "${1:-demo}" in
    demo)
        cat "$root/sequence_memory/demo.txt" <(printf '%s\n' '---') "$root/sequence_memory/pronouns.txt" |
            python3 -B -m sequence_memory.answer "$MODEL" "$LESER" --echo
        ;;
    lesen|spur)
        flags=()
        if [[ "$1" == spur ]]; then flags+=(--trace); fi
        exec python3 -B -m sequence_memory.answer "$MODEL" "${2:-$LESER}" "${flags[@]}"
        ;;
    lernen)
        if [[ $# -lt 4 ]]; then
            printf '%s\n' 'Aufruf  lernen Beispiele.jsonl neue.json Wort [Wort ...]' >&2
            exit 2
        fi
        shift
        exec "${TORCH_PYTHON:-python3}" -B -m sequence_memory.teach "$LESER" "$@"
        ;;
    *) printf 'Aufruf  %s [demo|lesen [Modell]|spur [Modell]|lernen Beispiele.jsonl neue.json Wort ...]\n' "$0" >&2
       exit 2 ;;
esac
