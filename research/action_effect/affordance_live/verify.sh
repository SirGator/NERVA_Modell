#!/usr/bin/env bash
set -euo pipefail
umask 077
if (( $# > 2 )); then
    echo 'Supply optional indexed binary and optional private session directory' >&2
    exit 2
fi
if (( $# >= 1 )); then binary="$(realpath "$1")"; fi
private=()
if (( $# == 2 )); then private=(--private "$(realpath "$2")"); fi
cd "$(dirname "$0")/../.."
module=action_effect.affordance_live
python3 -B -m unittest "$module.test_analysis"
python3 -B -m "$module.analysis" verify
if (( $# >= 1 )); then
    python3 -B -m "$module.replay" --binary "$binary" --compare-table "${private[@]}"
fi
