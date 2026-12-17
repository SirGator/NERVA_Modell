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
module=action_effect.debian_goal_choice.saturation_live
python3 -B -m unittest "$module.test_analysis"
python3 -B -m "$module.analysis" verify
base=action_effect/debian_goal_choice
cargo build --offline --locked --release --manifest-path "$base/adaptive_motor/Cargo.toml" --target-dir target -j 2
if (( $# == 0 )); then
    python3 -B -m "$module.analysis" replay
else
    cargo build --offline --locked --release --manifest-path "$base/saturation_detail/Cargo.toml" --target-dir target -j 2
    cargo build --offline --locked --release --example baby1_sensor -j 2
    python3 -B -m "$module.analysis" replay --private "$root"
fi
