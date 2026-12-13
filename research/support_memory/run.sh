#!/usr/bin/env bash
# CPU-only training and prediction. No held-out answer keys passed to learners.
set -euo pipefail
umask 077
if [[ $# != 4 ]]; then
    echo "Usage: PYTHON=python3 NERVA_LAB=... bash $0 SECOND EXTRA SOURCES NEW_DIR" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
export PYTHONPATH="$root" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python=${PYTHON:-python3}
bin=$(realpath -e "${NERVA_LAB:-$root/target/release/examples/fast_memory}")
old=$(realpath -e "$1")
extra=$(realpath -e "$2")
src=$(realpath -e "$3")
(cd "$old" && sha256sum --quiet -c SHA256SUMS)
mkdir -- "$4"
cd -- "$4"
mkdir data old_values sensory main review wiki gate continued separate specialist decisions regions joint
sm() {
    local module=$1
    shift
    "$python" -B -m "support_memory.$module" "$@"
}
prepare_inputs() {
    sm readers "$bin" "$old" "$extra" data old_values "$@"
    sm encode "$old" "$extra" data old_values sensory "$@"
}
train_judge() {
    sm learning "$bin" "$old" "$extra" data old_values sensory "$@"
}
decide_support() {
    sm decide "$bin" "$old" "$extra" data old_values sensory main decisions "$@"
}
train_original() {
    train_judge main second selected internal context question first
    prepare_inputs cal test
    decide_support cal
    decide_support test --calibration decisions
}
train_transfer() {
    prepare_inputs reviews reviews_train wiki wiki_train
    train_judge review reviews_train selected
    train_judge wiki wiki_train selected
}
sm corpus "$src" data >corpus.log 2>&1
prepare_inputs second >folds.log 2>&1 &
first=$!
train_transfer >transfer.log 2>&1 &
second=$!
sm regions train "$bin" "$old" data continued continued >continued.log 2>&1 &
third=$!
sm regions train "$bin" "$old" data separate separate >separate.log 2>&1 &
fourth=$!
await_jobs() {
    local pid status=0
    for pid in "$@"; do wait "$pid" || status=1; done
    if (( status )); then tail -n 12 ./*.log >&2; exit 1; fi
}
await_jobs "$first" "$third" "$fourth"
train_original >original.log 2>&1 &
first=$!
sm regions teach_gate "$bin" "$old" data sensory gate >gate.log 2>&1 &
third=$!
sm specialist "$bin" "$old" data sensory specialist >specialist.log 2>&1 &
fourth=$!
decide_regions() {
    sm regions apply "$bin" "$old" "$extra" data old_values sensory continued separate gate "$1" regions
}
await_jobs "$third" "$second"
decide_regions reviews >reviews.log 2>&1 &
third=$!
await_jobs "$first"
decide_regions test >test.log 2>&1 &
first=$!
decide_support reviews --calibration decisions --adapted review >review.log 2>&1
decide_support wiki --calibration decisions --adapted wiki >wiki.log 2>&1
await_jobs "$first" "$third" "$fourth"
run_joint() {
    sm joint "$bin" "$old" "$extra" data sensory main gate continued specialist decisions regions "$1" joint
}
run_joint reviews >joint_reviews.log 2>&1 &
first=$!
run_joint test >joint_test.log 2>&1 &
second=$!
await_jobs "$first" "$second"
sha256sum */* ./*.log >SHA256SUMS
