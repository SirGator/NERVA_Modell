#!/usr/bin/env bash
set -euo pipefail
if (( $# > 1 )); then
    echo 'Supply one optional protected native binary' >&2
    exit 2
fi
if (( $# )); then binary="$(realpath "$1")"; fi
cd "$(dirname "$0")/../.."
module=action_effect.affordance_visual_reuse
python3 -B -m unittest "$module.test_analysis"
python3 -B -m "$module.analysis" verify
if (( $# )); then python3 -B -m "$module.study" replay --binary "$binary"; fi
