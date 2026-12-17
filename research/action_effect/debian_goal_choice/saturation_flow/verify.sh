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
module=action_effect.debian_goal_choice.saturation_flow
python3 -B -m unittest "$module.test_analysis"
python3 -B -m "$module.analysis" verify
if (( $# == 0 )); then
    python3 -B -m "$module.replay"
else
    python3 -B -m "$module.replay" --private "$root"
fi
