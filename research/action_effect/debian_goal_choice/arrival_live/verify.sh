#!/usr/bin/env bash
set -euo pipefail
umask 077
if (( $# == 1 )); then
    root="$(realpath "$1")"
elif (( $# != 0 )); then
    echo 'Supply one private session root or no arguments' >&2
    exit 2
fi
cd "$(dirname "$0")/../../.."
module=action_effect.debian_goal_choice.arrival_live
python3 -B -m unittest "$module.test_analysis"
python3 -B -m "$module.analysis" verify
if (( $# == 0 )); then exit 0; fi
manifest=action_effect/debian_goal_choice/arrival_live_native/Cargo.toml
cargo test --locked --offline --release --manifest-path "$manifest" --target-dir target -j 2
cargo build --locked --offline --release --manifest-path "$manifest" --target-dir target -j 2
cargo build --locked --offline --release --example baby1_sensor -j 2
python3 -B -m "$module.analysis" replay --private "$root"
