#!/usr/bin/env bash
# Run from a transient user unit. The adapter checks both snapshots before resuming.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
root=$(realpath -e -- "${1:?private campaign directory}")
arm=${2:?joint, frozen or random}
case "$arm" in
  joint) ticks=864000 ;;
  frozen|random) ticks=6000 ;;
  *) exit 2 ;;
esac
export BABY0_BINARY="$root/ndm1"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
args=()
if [[ ${3:-} == --resume ]]; then args+=(--resume); fi
exec >>"$root/$arm.log" 2>&1
date -Is
python3 -m baby0.run "$root/$arm" --batch --arm "$arm" --steps "$ticks" --seed 86010 \
    --sensor 8610 --every 6000 --interval-ms 100 "${args[@]}"
date -Is
python3 -m baby0.audit "$root/$arm"
python3 -m ndm_choice.timeline "$root/$arm" --complete "$ticks"
