#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
module=action_effect.debian_goal_choice.write_read.analysis
manifest=action_effect/debian_goal_choice/write_read/Cargo.toml
python3 -B -m "$module" verify
if (( $# == 0 )); then exit 0; fi
if (( $# != 1 )) || [[ "$1" != --replay ]]; then
    echo "expected --replay or no argument" >&2
    exit 2
fi
cargo test --locked --offline --release --manifest-path "$manifest" --target-dir target -j 2
cargo build --locked --offline --release --manifest-path "$manifest" --target-dir target -j 2
python3 -B -m "$module" replay
