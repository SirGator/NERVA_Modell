#!/usr/bin/env bash
# Lab orchestration only. The existing observer receives pixels and motor echoes.
# Run from NERVA_Modell/research with the guests running as described in PACED.md.
set -euo pipefail
umask 077
: "${OUT:?use a private directory outside the repositories}"
case ${1:-} in
  record) : "${STATE:?isolated file guest}" "${CLASS:?classroom guest}" "${PANEL:?clock.png reference}" ;;
  audit) ;;
  *) echo "Usage: bash observatory/paced.sh record|audit" >&2; exit 2 ;;
esac
mkdir -p "$OUT"
port=${PARTNER_PORT:-19872}

practice() {
    local name="pace${1}71" arm="$2" prior="$3" teaching="${4:-dialogue}"
    local args=(--seed 71 --resolution 64 --cells 256 --keyboard ad --distributed --verify
                --motor-scale 0.0784313725490196 --rate-correction)
    if [[ -n "$prior" ]]; then args=(--carry-model "$OUT/pace${prior}71"); fi
    if [[ "$arm" == interactive || "$arm" == mixed ]]; then
        args+=(--min-reply-ms 1200)
        if [[ "$teaching" != demo ]]; then
            # Warm the local server with a separate request. No history is reused.
            python3 - "$port" <<'PY'
from observatory import partner as p
import sys
_, error = p.respond(p.MODEL, int(sys.argv[1]), [
    dict(role="system", content=p.SYSTEM), dict(role="user", content="aadd")])
if error:
    raise SystemExit(error)
PY
        fi
    fi
    python3 -m observatory.live "$CLASS" "$OUT/$name" --name "$name" --social "$arm" \
        --partner-port "$port" --teaching "$teaching" --mode tap --steps 96 --delay 1.05 "${args[@]}"
}

probe() {
    local arm="$1" word="$2" name="pbl${1}${2}71" task="Write only the first letter of $2" every=8
    local args=(--match-panel "$PANEL")
    if [[ "$word" == count ]]; then
        task="Write four letters with equal numbers of each kind"
        every=4
    fi
    if [[ "$arm" != I ]]; then args+=(--match-start "$OUT/pblI${word}71/start.png"); fi
    local i log
    for i in {1..6}; do
        log="$OUT/$name-$i.log"
        if python3 -m observatory.live "$STATE" "$OUT/$name" --name "$name" --task "$task" \
            --fixed-clock --preopened --carry-model "$OUT/pace${arm}71" --mode tap \
            --act-every "$every" --steps 24 --delay 0.8 "${args[@]}" >"$log" 2>&1; then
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

if [[ "$1" == record ]]; then
    [[ -s "$PANEL" && "$STATE" != "$CLASS" ]] || exit 1
    mkdir "$OUT/record-started"
    practice startI interactive ''
    practice I interactive startI
    practice M free startI
    practice startF free ''
    practice F free startF
    practice startS static ''
    practice S static startS
    for arm in I M F S; do
        probe "$arm" aid
        probe "$arm" did
        if [[ "$arm" == I || "$arm" == M ]]; then probe "$arm" count; fi
    done
    practice K interactive startI correct
    practice X interactive startI conflict
    practice D interactive startI demo
    practice B mixed startI combined
    practice laterK free K
    practice laterX free X
    for arm in K X D B laterK laterX; do probe "$arm" count; done
fi
dest=$(mktemp -d "$OUT/review-XXXXXXXX")
echo "$dest"
python3 -m observatory.teaching_audit "$OUT"/pace{startI,I,M,startF,F,startS,S,K,X,D,B,laterK,laterX}71 > "$dest/teaching.json"
python3 -m observatory.reply_pixels "$OUT"/pace{startI,I,K,X,D,B}71 > "$dest/pixels.json"
python3 -m observatory.paced_test "$OUT"/pbl{F,S,I,M}{aid,did}71 > "$dest/words.json"
python3 -m observatory.sensory_test "$OUT"/pbl{M,D,K,I,B,X}count71 \
    --persistence "$OUT"/pbl{laterK,laterX}count71 > "$dest/counts.json"
