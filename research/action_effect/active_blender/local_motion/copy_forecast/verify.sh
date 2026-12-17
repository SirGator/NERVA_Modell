#!/usr/bin/env bash
set -euo pipefail
if (( $# > 1 )); then
    echo "Usage: $0 [BINARY]" >&2
    exit 2
fi
if (( $# )); then binary="$(realpath "$1")"; fi
cd "$(dirname "$0")/../../../.."
m=action_effect.active_blender.local_motion.copy_forecast
python3 -B -m unittest "$m.test_study"
python3 -B -m "$m.analyze" verify
if (( $# )); then python3 -B -m "$m.study" replay --binary "$binary"; fi
