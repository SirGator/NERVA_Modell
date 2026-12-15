#!/usr/bin/env bash
# No guest launch and no modification of existing trials.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
bash -n baby0/boot.sh
"$py" -m unittest -v baby0.test_lab
"$py" -m baby0.technical
for folder in "$@"; do
  "$py" -m baby0.audit "$folder"
done
