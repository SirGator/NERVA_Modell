#!/usr/bin/env bash
# Replay from local archives. No download and no calls to external models.
set -euo pipefail
umask 077
if [[ $# != 4 || ! ${WORKERS:-2} =~ ^[1-8]$ ]]; then
    echo "Usage: PYTHON=python3 NERVA_LAB=... [WORKERS=1..8] bash $0 BANK GS QAMR NEW_DIR" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
export PYTHONPATH="$root" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
python=${PYTHON:-python3}
bin=$(realpath -e "${NERVA_LAB:-$root/target/release/examples/fast_memory}")
bank=$(realpath -e "$1")
gs=$(realpath -e "$2")
qamr=$(realpath -e "$3")
mkdir -- "$4"
cd -- "$4"
main=(blind wide hash bag small form grounded compact)
open=(plain group echo combined)
mkdir data loc groups policy scores table exchange bridge free store transfer "${main[@]}" "${open[@]}"
run_event() {
    local module=$1
    shift
    "$python" -B -m "event_memory.$module" "$@"
}
fit_event() {
    local mode=$1 part
    run_event course train "$bin" data groups "$mode" "$mode"
    for part in dev test gs; do
        run_event course predict "$bin" data groups loc "$mode" "$part" "$mode"
    done
}
fit_open() {
    local mode=$1 part
    run_event free train "$bin" free store "$mode" "$mode"
    for part in dev test; do
        run_event free predict "$bin" free store "$mode" "$part" "$mode"
    done
}
wait_all() {
    local pid failed=0
    for pid in "${jobs[@]}"; do wait "$pid" || failed=1; done
    jobs=()
    return "$failed"
}
workers() {
    local trainer=$1 mode
    shift
    local jobs=()
    for mode; do
        "$trainer" "$mode" >"$mode/train.log" 2>&1 &
        jobs+=("$!")
        if (( ${#jobs[@]} >= ${WORKERS:-2} )); then wait_all; fi
    done
    wait_all
}
run_event corpus "$bank" "$gs" data
run_event groups data groups
run_event network locate "$bin" data loc
for part in dev test gs; do run_event network find "$bin" data loc "$part" loc; done
workers fit_event "${main[@]}"
sha256sum loc/*.gz groups/*.gz */*_answers.json.gz */answer.json.gz >bank.sha256
run_event assessment select data groups policy "${main[@]}"
sha256sum policy/policy.json >>bank.sha256
sha256sum -c --quiet bank.sha256
run_event assessment inspect data groups loc policy scores "${main[@]}"
for test in table exchange; do
    run_event trial "$test" "$bin" data groups loc policy "$test" "${main[@]}"
done
run_event bridge "$bin" groups grounded data loc bridge
run_event open_data "$bank" "$gs" "$qamr" free
run_event free prepare "$bin" loc free store
workers fit_open "${open[@]}"
for part in dev test; do
    run_event transfer predictions "$bin" free store groups grounded form bridge transfer "$part" "${open[@]}"
done
sha256sum store/*.gz */*_free.json.gz transfer/*.gz >free.sha256
run_event transfer select free transfer transfer
sha256sum transfer/policy.json >>free.sha256
sha256sum -c --quiet bank.sha256 free.sha256
run_event transfer assess free transfer transfer transfer
sha256sum */*.json */*.gz table/*.txt *.sha256 >SHA256SUMS
