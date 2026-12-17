#!/usr/bin/env bash
set -euo pipefail
umask 077
if (( $# == 2 )); then
    root="$(realpath "$1")"
    reference="$(realpath "$2")"
elif (( $# != 0 )); then
    echo 'Supply both private guest roots or no arguments' >&2
    exit 2
fi
cd "$(dirname "$0")/../.."
module=action_effect.affordance_transfer
python3 -B -m unittest "$module.test_analysis"
python3 -B -m "$module.analysis" verify
if (( $# == 2 )); then
    python3 -B -m "$module.analysis" replay --private "$root" --reference "$reference"
fi
