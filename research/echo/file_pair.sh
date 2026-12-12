#!/usr/bin/env bash
# Facilitator only. Paired file exposure in an offline, disposable live guest.
set -euo pipefail
umask 077
state=$(realpath "$1")
out=$(realpath -m "$2")
cd -- "$(dirname "$0")/.."
for condition in closed open; do
    extra=()
    if [[ $condition == open ]]; then extra+=(--preopened); fi
    for word in contents location; do
        python3 -m observatory.live "$state" "$out/$condition-$word" \
            --task "Show the $word of the current folder in the terminal." \
            --name FilePair --seed 7171 --cells 512 --resolution 64 --distributed \
            --mode desktop-peak --keyboard full --verify --steps 120 --delay .30 "${extra[@]}"
    done
done
