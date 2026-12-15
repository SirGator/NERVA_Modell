#!/usr/bin/env bash
# Isolated LR-0077/78 checkout. Use only local Git objects, even for dependencies.
set -euo pipefail
if [[ $# != 1 ]]; then echo "archive.sh NEW_DIRECTORY" >&2; exit 2; fi
out=$(realpath -m "$1")
cd "$(dirname "$0")/../../.."
mkdir "$out"
extract(){
    local project=$1 commit=$2
    git -C "$project" cat-file -e "$commit^{commit}"
    git clone --quiet --local --no-checkout "$project" "$out/$project"
    git -C "$out/$project" checkout -q --detach "$commit"
    git -C "$out/$project" rev-parse HEAD
}
extract NERVA 9e2a88fac41fdf9ca448ffda0b512b10578aa93d
extract NERVA_Modell 11740bb0ae221ee5d192e41c73080da8b2d3f7e6
extract NERVA_Math f2145cc23cdc168c79dd8448b6c4bc010047a014
