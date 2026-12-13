#!/usr/bin/env bash
# Repeat the gate, the two temporal studies and the interference measurements on CPU.
set -euo pipefail
umask 077
if (( $# != 5 )); then
    echo "Aufruf  $0 DATEN MZSRE_JSON WEITERE_TXT GERMANQUAD_ANTWORTEN NEUES_ZIEL" >&2
    exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
py="${PASSAGE_PYTHON:-python3}"
binary="$(realpath -e "${EDIT_BINARY:?edit_read fehlt.}")"
trace="$(realpath -e "${EDIT_TRACE:?edit_trace fehlt.}")"
base="$(realpath -e "$1")"
source="$(realpath -e "$2")"
other="$(realpath -e "$3")"
slow="$(realpath -e "$4")"
mkdir "$5"
out="$(realpath -e "$5")"
d="$out/data"
model="$out/model"
mkdir -p "$d" "$model" "$out"/{gate,blind,results,change/dev,change/test,regime,german/input,german/blind}
sha256sum "$binary" "$trace" "$base"/representation/{*.onnx,tokenizer.json} "$source" "$other" \
    "$root"/{edit_memory,passage_memory,context_memory,document_memory}/*.py \
    "$root"/edit_memory/{PLAN,FOLLOWUP,IDENTITY}.md "$root"/edit_memory/*.sh \
    "$root"/examples/edit_{read,trace}.rs >"$out/inputs.sha256"
run_module() {
    local module="$1"
    shift
    "$py" -B -m "edit_memory.$module" "$@"
}
run_module corpus "$source" "$other" "$d" "$base/representation"
(cd "$out" && sha256sum data/* >data.sha256)
for part in fit dev; do
    run_module bank "$d" "$part" "$out/gate/$part.json"
done
run_module fit "$binary" "$d" "$out/gate/fit.json" "$out/gate/dev.json" "$out/gate"
gate="$out/gate/gate.json"
(cd "$out" && sha256sum gate/*.json >frozen.sha256)
run_module bank "$d" test "$out/blind/large.json"
run_module bank "$d" test "$out/blind/small.json" --small
for part in large small; do
    run_module infer "$binary" "$gate" "$out/blind/$part.json" "$out/blind/$part-answers.json"
done
(cd "$out" && sha256sum blind/*.json >blind.sha256 &&
    sha256sum --quiet -c inputs.sha256 data.sha256 frozen.sha256 blind.sha256)
run_module evaluate "$d" "$out/blind" "$out/results"

for part in dev test; do
    dst="$out/change/$part"
    run_module change prepare "$d" "$part" "$dst"
    run_module change run "$binary" "$dst/streams.npy" "$dst/predictions.npy"
    (cd "$out" && sha256sum "change/$part"/{streams,predictions}.npy >>change/blind.sha256)
    if [[ "$part" == dev ]]; then
        run_module change select "$dst" "$out/change/rule.json"
        (cd "$out" && sha256sum change/rule.json >change/frozen.sha256)
    fi
done
run_module change evaluate "$out/change/test" "$out/change/rule.json" "$out/change/report.json"
run_module regime prepare "$d/test-inputs.json" "$out/regime"
run_module regime run "$binary" "$trace" "$out/regime/streams.npy" "$out/regime/predictions.npy"
(cd "$out" && sha256sum regime/{streams,predictions}.npy >regime/blind.sha256)
run_module regime evaluate "$out/regime" "$out/blind/large-answers.json" "$d/test-labels.json" "$out/regime/report.json"

cp "$binary" "$model/edit_read"
cp "$trace" "$model/edit_trace"
cp "$gate" "$model/gate.json"
care="$model/care.json"
run_module care "$binary" "$gate" "$d" "$out/gate/dev.json" "$care"
run_module background "$d" "$model"
(cd "$out" && sha256sum model/* >model.sha256)
sha256sum "$base/test.parquet" "$slow"/{audit,decisions}.json >>"$out/inputs.sha256"
g="$out/german"
run_module interference prepare "$base" "$g/input"
run_module interference run "$binary" "$gate" "$care" "$d" "$g/input" "$g/blind"
(cd "$out" && sha256sum german/input/* german/blind/* >german/blind.sha256)
run_module interference assess "$base" "$g/input" "$g/blind" "$slow" "$g/german.json"
run_module interference retrospective "$gate" "$care" "$d" "$out/blind" "$g/recall.json"
run_module sizes "$binary" "$gate" "$care" "$d" "$out/results/sizes.json"
run_module competition "$binary" "$gate" "$care" "$d" "$model" "$out/blind" "$out/results/competition.json"
run_module identity run "$binary" "$gate" "$care" "$source" "$d" "$base/representation" \
    "$model" "$g/input" "$g/replies.json"
(cd "$out" && sha256sum german/replies.json >german/identity.sha256)
run_module identity evaluate "$d" "$g/input" "$g/replies.json" "$slow" "$base" "$g/identity.json"
(cd "$out" && sha256sum --quiet -c *.sha256 {change,regime,german}/*.sha256 &&
    sha256sum *.sha256 {change,regime,german}/*.sha256 results/*.json german/*.json \
        change/*.json change/{dev,test}/*.{npy,json} regime/*.{npy,json} >SHA256SUMS &&
    sha256sum --quiet -c SHA256SUMS)
