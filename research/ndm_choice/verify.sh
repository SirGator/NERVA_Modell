#!/usr/bin/env bash
# Read-only verification by default. FULL=1 repeats native raster histories.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
for f in ndm_choice/*.sh; do bash -n "$f"; done
cargo build --offline --locked --release --example ndm0 --example ndm1 --example ndm_probe --jobs 3
python3 -m unittest -v ndm_choice.test_choice
python3 -m ndm_choice.analysis
python3 -m ndm_choice.transfer ndm_choice/results
python3 -m ndm_choice.desktop
python3 -m ndm_choice.diagnosis
bash baby0/verify.sh
proof=research/validation/CheckChoiceData.lean
if [[ -f "../../NERVA_Math/$proof" ]]; then
    python3 -m ndm_choice.evidence "../../NERVA_Math/$proof"
    (cd ../../NERVA_Math && lake env lean -DwarningAsError=true "$proof")
fi
if [[ ${FULL:-0} == 1 ]]; then
    root=${1:-$(mktemp -d)}
    echo "Native replays in $root"
    python3 -m ndm_choice.study "$root/main" --workers "${WORKERS:-8}"
    python3 -m ndm_choice.analysis --repeat "$root/main"
    python3 -m ndm_choice.transfer "$root/transfer" --workers "${WORKERS:-8}"
    python3 - "$root/transfer" <<'PY'
import sys
from pathlib import Path
from neural_scaling.runner import load
first, second = [load(p / "transfer.json.gz")["data"] for p in (Path("ndm_choice/results"), Path(sys.argv[1]))]
for a,b in zip(first,second,strict=True):
    for k in ("job","checkpoint","prefix","results"):
        if a[k]!=b[k]:
            raise ValueError((k,a["job"]))
print("36 identical prefixes and 72 identical continuations")
PY
fi
