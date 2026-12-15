#!/usr/bin/env bash
# Independent, short, real-guest repetitions. Parent shell waits for every exit.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
dest=$(realpath -e -- "${1:?campaign directory}")
export BABY0_BINARY="$dest/ndm1" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
mkdir "$dest/replication"
fail=0
for start in 1 2 3; do
    pids=()
    for arm in joint frozen random; do
        directory="$dest/replication/$start-$arm"
        (
          python3 -m baby0.run "$directory" --batch --arm "$arm" \
              --seed "$((86400+start))" --sensor "$((8640+start))" \
              --steps 600 --every 600 --interval-ms 100
          python3 -m baby0.audit "$directory"
        ) > "$directory.log" 2>&1 &
        pids+=("$!")
    done
    for pid in "${pids[@]}"; do wait "$pid" || fail=1; done
done
exit "$fail"
