#!/usr/bin/env bash
# Score the two complete held-out partitions and compare to the pinned public DROP evaluator.
set -euo pipefail
umask 077
if [[ $# != 4 ]]; then
    echo "Usage: PYTHON=python3 bash $0 RAW PROPOSALS MODEL NEW_DIR" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
export PYTHONPATH="$root" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python=${PYTHON:-python3}
raw=$(realpath -e "$1")
proposals=$(realpath -e "$2")
model=$(realpath -e "$3")
(cd "$proposals" && sha256sum --quiet -c SHA256SUMS)
(cd "$model" && sha256sum --quiet -c SHA256SUMS)
(cd "$raw" && printf '%s  external.py\n' 589abfbb8a85760cdb3d30381068acb4545c82076311c2da5a112e283193e0a2 | sha256sum --quiet -c -)
mkdir "$4"
cd "$4"
unzip -p "$raw/drop.zip" drop_dataset/drop_dataset_dev.json >dev.json
for part in contrast dev; do
    "$python" -B -m quantity_memory.assess run "$raw" "$proposals/data" \
        "$model/answers" "$model/answers" "$part" "$PWD"
    gold="$raw/contrast.json"
    if [[ $part == dev ]]; then gold="$PWD/dev.json"; fi
    "$python" -B "$raw/external.py" --gold_path "$gold" --prediction_path "${part}_answers.json" \
        --output_path "${part}_official.json" >"$part.log"
    "$python" -B - "$part" <<'PY'
import sys
from pathlib import Path
from corroboration.evaluate import read
from capability_lab.experiment import check
name = sys.argv[1]
a = read(Path(name + "_stats.json"))["stats"]["latent"]
b = read(Path(name + "_official.json"))
check(abs(a["exact"] / a["n"] - b["global_em"]) < 1e-10, "different exact score")
check(abs(a["f1"] - b["global_f1"]) < 1e-10, "different F1 score")
PY
done
sha256sum ./*.gz ./*.json ./*.log >SHA256SUMS
