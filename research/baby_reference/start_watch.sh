#!/usr/bin/env bash
# One local user service. It never writes to the live directory.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
source_dir=$(realpath -e -- "${1:?live Baby-0 folder}")
dest=$(realpath -e -- "${2:?reference root}")
systemd-run --user --unit=nerva-baby0-lr0087-reference --collect \
    --working-directory="$PWD" --property=Type=exec --property=UMask=0077 \
    --property=NoNewPrivileges=yes --setenv=OPENBLAS_NUM_THREADS=1 \
    /usr/bin/python3 -B -m baby_reference.watch "$source_dir" "$dest"
