#!/usr/bin/env bash
# One order per new output directory. Both languages are queried without routing.
set -euo pipefail
umask 077
if [[ $# != 6 || ( "$5" != de && "$5" != en ) ]]; then
    echo "run.sh MTOP_ZIP DE_KONTEXTE DE_WORTGRUPPEN ENGLISCH {de|en} NEUER_ORDNER" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(realpath -e -- "$1")"
gc="$(cd "$2" && pwd)"
de="$(cd "$3" && pwd)"
en="$(cd "$4" && pwd)"
lang="$5"
bin="$(realpath -e -- "${NERVA_LAB:?Bitte den Pfad zu fast_memory setzen.}")"
workers="${WORKERS:-1}"
[[ "$workers" =~ ^[1-6]$ ]] || { echo "WORKERS muss zwischen 1 und 6 liegen." >&2; exit 2; }
test -x "$bin"
for folder in "$de" "$en"; do
    (cd "$folder"; sha256sum --quiet -c SHA256SUMS ./*.sha256)
done
if [[ "$lang" == de ]]; then
    old="$de"; first="$gc"; fresh="$en"; next="$en/contexts"
else
    old="$en"; first="$en/contexts"; fresh="$de"; next="$gc"
fi
mkdir -- "$6"
cd "$6"
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 PYTHONPATH="$root"
sha256sum "$data" "$bin" "$gc"/{best,contexts}.json.gz "$de/SHA256SUMS" "$en/SHA256SUMS" \
    "$root"/{allocation,clarification,capability_lab,corroboration,role_memory,role_feedback,segment_memory,category_memory,continual_reader}/*.py \
    "$root/continual_reader/run.sh" >inputs.sha256
run_module() {
    local module="$1"
    shift
    "${PYTHON:-python3}" -B -m "continual_reader.$module" "$@"
}
mkdir course original expanded other scores app check
run_module prepare consolidate "$data" "$lang" "$first" "$old/words" "$old/readers" course
run_module prepare arrange "$data" "$lang" course "$old/words" "$fresh/words" "$next" "$first" "$old/readers" course
sha256sum course/* >course.sha256
methods=(direct uniform local locked direct_replay local_replay)
training=()
answers=(original expanded other)
run_variant() {
    local method="$1"
    case "$method" in
        original) run_module inference "$bin" "$data" original "$first" "$old/words" "$old/readers" original ;;
        other) run_module inference "$bin" "$data" original "$next" "$fresh/words" "$fresh/readers" other ;;
        expanded) run_module inference "$bin" "$data" expanded course "$first" "$old/readers" expanded ;;
        *)
            run_module fit "$bin" course "$first" "$old/readers" "$method" "$method/fit"
            run_module inference "$bin" "$data" resumed course "$method/fit" "$method/blind" ;;
    esac
}
for method in "${methods[@]}"; do
    mkdir -p "$method/fit" "$method/blind"
    training+=("$method/fit")
    answers+=("$method/blind")
done
pids=()
failed=0
finish_variant() {
    wait "${pids[0]}" || failed=1
    pids=("${pids[@]:1}")
}
for method in "${methods[@]}" original other expanded; do
    run_variant "$method" >"$method/steps.log" 2>&1 &
    pids+=("$!")
    if (( ${#pids[@]} >= workers )); then finish_variant; fi
    if (( failed )); then break; fi
done
while (( ${#pids[@]} )); do finish_variant; done
if (( failed )); then echo "Fehler in einer Variante. Siehe deren steps.log." >&2; exit 1; fi
sha256sum */fit/* */blind/* {original,expanded,other}/answers.json.gz >blind.sha256
run_module assessment select "$data" "$lang" scores "${answers[@]}"
sha256sum scores/policy.json >policy.sha256
sha256sum --quiet -c ./*.sha256
run_module assessment assess "$data" "$lang" scores course scores "${answers[@]}"
run_module verify "$data" scores check "${answers[@]}"
run_module index course "$first" "$old/words" "$old/readers" scores model "${training[@]}"
choice="$("${PYTHON:-python3}" -B -c 'import json; print(json.load(open("scores/policy.json"))["choice"])')"
run_module boundaries train "$bin" "$data" "$lang" model
sha256sum model/*.json model/*.gz model/*/* >model.sha256
if (( workers > 1 )); then
    run_module boundaries predict "$bin" "$data" model model app &
    pid=$!
    if ! run_module application run "$bin" "$data" model original "$choice/blind" scores app; then
        wait "$pid" || true
        exit 1
    fi
    wait "$pid"
else
    run_module application run "$bin" "$data" model original "$choice/blind" scores app
    run_module boundaries predict "$bin" "$data" model model app
fi
sha256sum app/app.json.gz >app.sha256
sha256sum app/words_test.json.gz >words.sha256
run_module application evaluate "$data" app
run_module boundaries score "$data" app app
sha256sum --quiet -c ./*.sha256
find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
printf 'Leser in %s/model\n' "$PWD"
