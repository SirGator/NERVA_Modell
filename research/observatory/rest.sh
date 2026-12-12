#!/usr/bin/env bash
# Run from research with PRIVATE OUT, two isolated guests and the fixed observer.
set -euo pipefail
umask 077
: "${OUT:?private recording root}" "${CLASS:?classroom}" "${STATE:?isolated file guest}"
: "${PANEL:?reference clock.png}"
[[ -s "$PANEL" && "$CLASS" != "$STATE" ]] || exit 1
port=${PARTNER_PORT:-19872}

practice() {
    local name="rest${1}71" arm=free
    local args=()
    local scale
    scale=$(python3 - "${REPORT:?sweep report.json}" <<'PY'
import json, sys
from observatory import journal
data = json.load(open(sys.argv[1]))
if data["binary"] != journal.fingerprint() or not data["selected"]:
    raise SystemExit("observer mismatch or failed calibration")
print(data["selected"]/102)
PY
)
    if [[ "$1" == Z ]]; then args+=(--frozen); fi
    if [[ "$1" == K ]]; then
        arm=interactive
        args+=(--min-reply-ms 1200 --teaching correct)
        # Warm the isolated service. No conversation history is reused.
        python3 - "$port" <<'PY'
from observatory import partner as p
import sys
_, error = p.respond(p.MODEL, int(sys.argv[1]), [
    dict(role="system", content=p.SYSTEM), dict(role="user", content="aadd")])
if error:
    raise SystemExit(error)
PY
    fi
    echo "$name at $scale"
    python3 -m observatory.live "$CLASS" "$OUT/$name" --name "$name" --social "$arm" \
        --partner-port "$port" --mode tap --steps 96 --delay 1.05 --seed 71 --resolution 64 \
        --cells 256 --keyboard ad --distributed --verify --motor-scale "$scale" --rate-correction "${args[@]}"
}

probe() {
    local arm="$1" word="$2" task="Type only the first letter of $2"
    local name="rest${1}${2}71" prior="rest${1}71" i log
    local args=(--match-panel "$PANEL")
    if [[ "$arm" == R ]]; then
        prior=pacestartF71
    else
        args+=(--match-start "$OUT/restR${word}71/start.png")
    fi
    [[ ! -e "$OUT/$name" ]] || exit 1
    for i in {1..6}; do
        echo "$name #$i"
        log="$OUT/$name-$i.log"
        if python3 -m observatory.live "$STATE" "$OUT/$name" --name "$name" --task "$task" \
            --fixed-clock --preopened --carry-model "$OUT/$prior" --mode tap \
            --act-every 1 --steps 24 --delay 0.8 "${args[@]}" >"$log" 2>&1; then
            python3 -m observatory.audit_task "$OUT/$name"
            return
        fi
        if ! grep -q 'unmatched starting desktop, no handover' "$log" ||
            [[ -s "$OUT/$name/journal.jsonl" ]]; then
            cat "$log" >&2
            exit 1
        fi
        mv -T "$OUT/$name" "$OUT/precheck-$name-$i"
    done
    echo "No matched setup for $name" >&2
    exit 1
}

case ${1:-} in
    practice) practice F; practice K ;;
    frozen) practice Z ;;
    R|F|K|Z) probe "$1" a7; probe "$1" d7 ;;
    *) echo "Usage: bash observatory/rest.sh practice|frozen|R|F|K|Z" >&2; exit 2 ;;
esac
