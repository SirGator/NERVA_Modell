#!/usr/bin/env bash
# Ausgabe in einem neuen privaten Verzeichnis. Standardlauf baut und lernt.
set -euo pipefail
umask 077
mode="${1:-lernen}"
case "$mode" in
    lernen|pruefen|gross) ;;
    *) printf '%s\n' "Aufruf $0 [lernen|pruefen|gross]" >&2; exit 2 ;;
esac
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
out="$(mktemp -d "${TMPDIR:-/tmp}/nerva-gedaechtnis-XXXXXXXX")"
out="$(cd "$out" && pwd)"
printf 'Ausgabe %s\n' "$out"
cd "$root"
function working_memory_module {
    local module="$1"
    shift
    nice -n 13 /usr/bin/python3 -B -m "working_memory.$module" "$@"
}
sha256sum working_memory/*.{py,rs,sh} >"$out/source.sha256"
working_memory_module build "$out/bin" --focus
bin="$out/bin"
model="$out/first"
next="$out/second"
vision="$out/focus"
mkdir "$model" "$next" "$vision" "$out/checkpoint"
for part in fit tune teach dev test font large audit lesson old new; do
    mkdir "$out/$part"
    working_memory_module stimuli "$part" "$out/$part/plan.json"
done
for part in fit tune teach dev lesson; do
    working_memory_module capture stream "$bin/observe_memory" "$out/$part/plan.json" "$out/$part/observed.jsonl"
done
working_memory_module model "$out" "$model"
working_memory_module capture audit "$bin/hundred" "$bin/recall_memory" "$out/audit/plan.json" "$out/audit" --policy "$model/policy.json"
working_memory_module restart "$bin/recall_memory" "$out/dev" "$model/policy.json" "$out/checkpoint"
working_memory_module adapt prepare "$out/fit" "$model/policy.json" "$next/prior.npz"
working_memory_module adapt adapt "$next/prior.npz" "$out/lesson" "$model/policy.json" "$next"
working_memory_module adapt verify "$out/fit" "$out/lesson" "$next"
working_memory_module focus prepare "$next" "$out/lesson" "$vision"
export RING_BINARY="$bin/recall_memory" RING_POLICY="$next/policy.json"
export FOCUS_BINARY="$bin/focus_memory" FOCUS_POLICY="$vision"
sha256sum "$model/policy.json" "$next"/{*.npz,*.json} "$vision"/{plan,division}.json >"$out/frozen.sha256"
/usr/bin/python3 -B -m unittest working_memory.test_memory
working_memory/demo.sh --wort NERVA
working_memory/demo.sh --wort NERVA --zweiter-blick
if [[ "$mode" != lernen ]]; then
    for part in test font old new large; do
        weights="$model/policy.json"
        if [[ "$part" == old || "$part" == new ]]; then weights="$next/policy.json"; fi
        current="$out/$part"
        if [[ "$part" == large ]]; then
            if [[ "$mode" != gross ]]; then continue; fi
            systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 -p CPUWeight=10 /usr/bin/nice -n 14 /usr/bin/python3 -B -m working_memory.capture stream "$bin/recall_memory" "$current/plan.json" "$current/observed.jsonl" --policy "$weights"
        else
            working_memory_module capture stream "$bin/recall_memory" "$current/plan.json" "$current/observed.jsonl" --policy "$weights"
        fi
        sha256sum "$current/observed.jsonl" >"$current/blind.sha256"
        working_memory_module score "$current" "$weights" "$current"
        working_memory_module audit margins "$current" "$weights" "$current/margins.json"
    done
    working_memory_module audit compare_fonts "$next/alternatives.json" "$out/old" "$out/new" "$out/comparison.json"
    working_memory_module focus observe "$bin/focus_memory" "$vision" "$vision/observed.jsonl"
    working_memory_module focus controls "$bin/observe_memory" "$vision" "$vision/observed.jsonl" "$vision"
    sha256sum "$vision"/*.jsonl >"$vision/blind.sha256"
    working_memory_module score_focus "$vision" "$vision" "$RING_POLICY" "$out/fit" "$out/lesson" "$vision"
    working_memory_module replication check_thresholds "$vision" "$RING_POLICY"
    for core in 1001 1003 1005; do
        current="$out/$core"
        mkdir "$current"
        cp "$vision/division.json" "$current/"
        /usr/bin/python3 -B -c 'import sys;from working_memory.focus import protocol,write;write(sys.argv[1],protocol(int(sys.argv[2])))' "$current/plan.json" "$core"
        working_memory_module focus observe "$bin/focus_memory" "$current" "$current/observed.jsonl"
        working_memory_module replication probes "$bin/observe_memory" "$current" "$RING_POLICY" "$current"
        sha256sum "$current"/*.jsonl >"$current/blind.sha256"
        working_memory_module replication score "$current" "$current" "$RING_POLICY" "$out/fit" "$out/lesson" "$current"
    done
    working_memory_module replication combine "$out/1001" "$out/1003" "$out/1005" "$out/replication.json"
fi
sha256sum --quiet -c "$out/source.sha256" "$out/frozen.sha256"
find "$out" -name blind.sha256 -exec sha256sum --quiet -c {} +
printf 'Ergebnisse %s\n' "$out"
