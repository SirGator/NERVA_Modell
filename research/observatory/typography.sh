#!/usr/bin/env bash
# Run from research in two separate isolated VM copies. Each uses its own desktop snapshot.
set -euo pipefail
umask 077
: "${STATE:?dedicated guest}" "${OUT:?private storage}" "${PANEL:?fixed clock reference}"
[[ -s "$PANEL" && ( "${1:-}" == 10 || "${1:-}" == 28 ) ]] || exit 2

probe() {
    local points="$1" arm="$2" word="$3" task="Type just the first letter of $3"
    local name="glyphsize${1}${2}${3}71" source="rest${arm}71" ref="glyphsize${1}F${3}71"
    local i log
    local args=(--match-panel "$PANEL")
    if [[ "$arm" != F ]]; then
        for i in {1..120}; do
            if grep -q '"completed":' "$OUT/$ref/meta.json" 2>/dev/null; then break; fi
            sleep 2
        done
        grep -q '"completed":' "$OUT/$ref/meta.json" || exit 1
        args+=(--match-start "$OUT/$ref/start.png")
    fi
    [[ ! -e "$OUT/$name" ]] || exit 1
    for i in {1..6}; do
        echo "$name #$i"
        log="$OUT/$name-$i.log"
        if python3 -m observatory.live "$STATE" "$OUT/$name" --name "$name" --task "$task" \
            --fixed-clock --preopened --steady-type "$points" --carry-model "$OUT/$source" \
            --mode tap --act-every 1 --steps 24 --delay 0.8 "${args[@]}" >"$log" 2>&1; then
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

for arm in F K Z; do
    size=$1
    if [[ "$arm" == K ]]; then size=$((38-size)); fi
    probe "$size" "$arm" a9
    probe "$size" "$arm" d9
done
