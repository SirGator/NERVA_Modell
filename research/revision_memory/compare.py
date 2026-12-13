"""Paired reference checks on one question per preselected paragraph."""

import argparse
from pathlib import Path
from capability_lab.experiment import read, signature, check
from corroboration.evaluate import write, read as load
from event_memory.audit import paired
from .reference import DIGEST, OPTIONS, verify, open_sample
from .passages import answers
from .assessment import load_choices, materialize, summarize, text_score
from .course import digest


def run(root, tips, policy, extra, other, raw, out):
    x, t, picks = load_choices(root, tips, policy, "test")
    y = answers(root, "test", x, raw)
    q = open_sample(root)
    meta = load(other / "settings.json")
    check(
        meta["items"] == signature(q) and meta["options"] == OPTIONS and meta["digest"] == DIGEST,
        "changed control",
    )
    reference = [verify(item, load(other / f"{i:04d}.json")) for i, item in enumerate(q)]
    check(
        reference == load(other / "qwen.json") and len(set(v["group"] for v in q)) == 192,
        "bad sample",
    )
    index = {r["key"]: i for i, r in enumerate(x)}
    indices = [index[v["key"]] for v in q]
    doc = read(extra / "actions.json.gz")
    info = load(extra / "strategy.json")
    check(
        doc["strategy"] == signature(info)
        and doc["digest"] == digest(x)
        and doc["tips"] == signature(t),
        "changed extra policy",
    )
    picks["exploratory"] = doc["choices"][info["choice"] + "_best"]
    systems = {
        k: [texts[i] for i in indices]
        for k in ("first", "selected", "evidence", "silent", "exploratory")
        for texts in [materialize(x, t, picks[k])]
    }
    systems["reference"] = [None if v == "NO_ANSWER" else v for v in reference]
    targets = [y[i] for i in indices]
    stat = {k: summarize(v, targets) for k, v in systems.items()}
    for k, item in stat.items():
        print(k, item, flush=True)
    by_model = {
        k: [bool(text_score(p, a)[0]) for p, a in zip(v, targets, strict=True)]
        for k, v in systems.items()
    }
    diffs = {k: paired(v, by_model["reference"]) for k, v in by_model.items() if k != "reference"}
    write(
        out / "control.json",
        dict(stats=stat, paired=diffs, third_party_truncated=reference.count("[TRUNCATED]")),
    )
    write(out / "outputs.json", dict(keys=[r["key"] for r in q], answers=systems))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("root", "tips", "policy", "extra", "other", "raw", "out"):
        p.add_argument(k, type=Path)
    run(**vars(p.parse_args()))
