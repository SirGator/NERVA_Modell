#!/usr/bin/env bash
# Replay the published scores into a new workspace without a guest.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
jobs="${WORKERS:-4}"
dest="${1:?pass a fresh output directory}"
mkdir "$dest"
q="sensory_field/results"
cargo build --offline --locked --release --example sensory_field --example generalization --jobs 4
run_series() {
    local name="$1" file="$2" first="$3" last="$4"
    shift 4
    "$py" -m sensory_field.study "$q/$file.json.gz" "$dest/$name" --workers "$jobs" \
        --seeds $(seq "$first" "$last") "$@"
    cmp "$dest/$name/scores.csv" "$q/$name.csv"
    echo "$name OK"
}
"$py" -m sensory_field.episode "$q/episode.json.gz" "$dest/episode.csv"
cmp "$dest/episode.csv" "$q/episode.csv"
"$py" -m sensory_field.observer "$q/stimuli.json.gz" "$dest/observer.csv"
"$py" -m sensory_field.observer "$q/still.json.gz" "$dest/observer_still.csv"
for name in observer observer_still; do cmp "$dest/$name.csv" "$q/$name.csv"; done
run_series main stimuli 741 756
run_series moving stimuli 761 772 --follow
run_series fixed still 761 772 --follow --reference "$q/stimuli.json.gz"
run_series branches still 801 812 --branches
for file in still stimuli; do
    run_series "check_$file" "$file" 821 832 --confirm
    run_series "control_$file" "$file" 821 832 --controls
done
"$py" -m sensory_field.attention "$q/pairs.json.gz" "$q/still.json.gz" "$dest/pairs" --workers "$jobs"
cmp "$dest/pairs/attention.csv" "$q/attention.csv"
"$py" -m sensory_field.report "$dest/summary.csv"
cmp "$dest/summary.csv" "$q/summary.csv"
echo "LR-0073 OK"
