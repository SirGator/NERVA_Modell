"""Swap the named subject and check the effect of the additional conservative veto."""

import argparse
from pathlib import Path
import numpy as np
from passage_memory import corpus as c, measure
from document_memory import corpus as files
from context_memory import pairs
from . import background, care, corpus, encoding as enc, infer, native


def swaps(path, known):
    groups = corpus.load(path)
    alternatives = [enc.key(r["subject"]) for r in groups["fit"]]
    result = []
    for i, r in enumerate(groups["test"]):
        term = enc.key(r["subject"])
        src = enc.key(r["src"])
        if src.count(term) != 1:
            continue
        for offset in range(len(alternatives)):
            other = alternatives[(i + offset) % len(alternatives)]
            changed = enc.key(src.replace(term, other, 1))
            if changed not in known and changed != src:
                result.append(changed)
                break
        else:
            raise ValueError("no replacement")
    return result


def decide(binary, gate, threshold, model, bank, size, queries, items):
    rules = infer.gate(gate, binary)
    scores = native.score(binary, [e["x"] for e in items], rules["learned"]["weights"])
    careful = care.threshold(gate, threshold)
    result = []
    for q, event, value in zip(queries, items, scores, strict=True):
        idx = background.decide(event, value, "learned", careful, size)
        wide = background.decide(event, value, "learned", rules["learned"]["cut"], size)
        safe = idx if idx is not None and model.compatible(q, bank.keys[idx]) else None
        result.append(dict(care=idx, guarded=safe, wide=wide))
    return result


def run(binary, gate, threshold, path, folder, representation, reference, other, out):
    surround = background.Background(reference)
    keys = files.read(folder / "keys.json")
    vectors = np.load(folder / "vectors.npy", allow_pickle=False)
    info = files.read(folder / "test-inputs.json")
    learn = [k for k, _ in info["lessons"]]
    bank = surround.combine([keys[k] for k in learn], vectors[learn])
    probes = swaps(path, set(bank.keys))
    encoder = enc.Encoder(representation)
    x = np.stack([encoder(q) for q in probes])
    calls = (binary, gate, threshold, surround, bank, len(learn))
    counter = decide(*calls, probes, bank.retrieve(probes, x))
    q = [keys[i] for i in info["queries"]]
    real = decide(*calls, q, bank.retrieve(q, vectors[info["queries"]]))
    german = files.read(other / "lessons.json")
    qs = german["questions"]
    ids = german["indices"]
    z = np.load(other / "vectors.npy", allow_pickle=False)
    previous = surround.combine([qs[j] for j in ids], z[ids])
    old = decide(
        binary, gate, threshold, surround, previous, len(ids), qs, previous.retrieve(qs, z)
    )
    files.write(out, dict(swaps=counter, transfer=real, german=old, probes=probes))


def evaluate(folder, other, answers, slow, data, out):
    r = files.read(answers)
    labels = files.read(folder / "test-labels.json")
    readings = files.read(slow / "decisions.json")
    rule = files.read(slow / "audit.json")["modes"]["selected"]
    taught = files.read(other / "lessons.json")
    taught_set = set(taught["indices"])
    cases = c.read(data, "test", True)
    result = {}
    for mode in ("wide", "care", "guarded"):
        stats = {}
        for (target, role), entry in zip(labels, r["transfer"], strict=True):
            idx = entry[mode]
            group = stats.setdefault(role, dict(count=0, accepted=0, correct_address=0))
            group["count"] += 1
            group["accepted"] += int(idx is not None)
            group["correct_address"] += int(idx == target)
        switch = sum(int(k[mode] is not None) for k in r["swaps"])
        outcomes = []
        lost = gain = interventions = 0
        for i, (case, v, rec) in enumerate(zip(cases, readings, r["german"], strict=True)):
            c.check(pairs.address(case.prompt) == v["key"], "different GermanQuAD text")
            if i in taught_set:
                c.check(
                    v["outputs"][rule]["answer"] and taught["indices"][rec[mode]] == i,
                    "forgot an address",
                )
                continue
            base = v["outputs"][rule]["answer"]
            new = base
            if rec[mode] is not None:
                interventions += 1
                new = taught["responses"][rec[mode]]
            a = measure.credit(new, case.targets)
            b = measure.credit(base, case.targets)
            lost += int(a["exact"] < b["exact"])
            gain += int(a["exact"] > b["exact"])
            outcomes.append(a)
        result[mode] = dict(
            swap_count=len(r["swaps"]),
            adopted=switch,
            roles=stats,
            german=dict(
                n=len(outcomes),
                interventions=interventions,
                lost=lost,
                gain=gain,
                **measure.mean(outcomes),
            ),
        )
        print(
            mode,
            len(r["swaps"]),
            switch,
            stats["changed"],
            stats["related"]["accepted"],
            interventions,
            lost,
            gain,
            round(result[mode]["german"]["f1"], 4),
            flush=True,
        )
    files.write(out, result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for fn, fields in (
        (run, "binary gate threshold path folder representation reference other out"),
        (evaluate, "folder other answers slow data out"),
    ):
        s = subs.add_parser(fn.__name__)
        for field in fields.split():
            s.add_argument(field, type=Path)
    opt = vars(p.parse_args())
    {f.__name__: f for f in (run, evaluate)}[opt.pop("action")](**opt)
