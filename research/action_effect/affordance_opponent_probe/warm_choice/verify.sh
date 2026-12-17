#!/usr/bin/env bash
set -euo pipefail
if (( $# > 2 )); then
    echo "Usage: $0 [BINARY [SEED]]" >&2
    exit 2
fi
if (( $# )); then binary="$(realpath "$1")"; fi
cd "$(dirname "$0")/../../.."
m=action_effect.affordance_opponent_probe.warm_choice
python3 -B -m unittest "$m.test_study"
python3 -B -m "$m.analysis" verify
python3 -B -m "$m.forecast_audit" verify
if (( $# == 1 )); then python3 -B -m "$m.study" replay --binary "$binary"; fi
if (( $# == 2 )); then python3 -B -m "$m.study" replay --binary "$binary" --seed "$2"; fi
