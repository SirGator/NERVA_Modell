#!/usr/bin/env bash
# Run from any directory. The long replay must use the current build for all three series.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
unset CARGO_TARGET_DIR
if [[ $# == 2 && $1 == --full ]]; then
    output="$(realpath -m "$2")"
    mkdir "$output"
elif [[ $# != 0 ]]; then
    echo "verify.sh [--full NEW_DIRECTORY]" >&2
    exit 2
fi
cargo test --manifest-path ../../NERVA/Cargo.toml --offline --locked --test framework --test regional_relations --jobs 4
cargo test --offline --locked --jobs 4 --test framework --example framework_plan --example morphogenesis \
    --example sensory_field --example neural_scaling
cargo build --offline --locked --jobs 4 --release --example morphogenesis \
    --example sensory_field --example neural_scaling --example generalization
"$py" -m framework.smoke
if [[ $# == 2 ]]; then
    cargo test --manifest-path ../Modell/Cargo.toml --offline --locked --jobs 4
    bash framework/cross_revision.sh "$output/compatibility"
    for repo in ../../NERVA ../ ../../NERVA_Math; do
        git -C "$repo" rev-parse HEAD
        git -C "$repo" status --porcelain
    done > "$output/revisions.txt"
    sha256sum target/release/examples/{morphogenesis,sensory_field,neural_scaling,generalization} > "$output/executables.sha256"
    "$py" -m morphogenesis.replay "$output/lr72"
    bash sensory_field/verify.sh "$output/lr73"
    "$py" -m neural_scaling.replay "$output/lr74" --workers "${WORKERS:-6}"
    "$py" -m neural_scaling.validate --reference "$output/lr73" --replay "$output/lr74"
    "$py" -m framework.validate "$output"
    sha256sum -c "$output/executables.sha256"
fi
