#!/usr/bin/env bash
# Lernt aus den mitgelieferten deutschen Beispielen. Kein Modellserver.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -z "${MODEL:-}" ]]; then
    export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/../../Messungen/Lernspeicher/target}"
    cargo build --quiet --offline --locked --release --example fast_memory
    MODEL="$CARGO_TARGET_DIR/release/examples/fast_memory"
fi
case "${1:---demo}" in
    --demo) exec 0< fast_memory/geschichte.txt ;;
    --lesen) ;;
    *) printf 'Aufruf  %s [--demo|--lesen]\n' "$0" >&2; exit 2 ;;
esac
python3 -B -c '
from pathlib import Path
import sys
from fast_memory.tutor import learn, answer_batch
try:
    binary = Path(sys.argv[1]).resolve()
    examples = Path("fast_memory/unterricht.txt").read_text().splitlines()
    model = learn(binary,examples)
    replies, = answer_batch(binary,model,[sys.stdin])
    for sentence in replies:
        print(sentence or "[unbekannt]")
except ValueError as exc:
    sys.exit(str(exc))
' "$MODEL"
