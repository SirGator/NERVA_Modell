"""Freeze all choices before asking for the references."""

from pathlib import Path
import argparse
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from event_memory.trial import SCALE
from response_memory.verify import scaled
from .cues import MODES
from .encode import cues, metadata
from .readers import restore, policies
from .learning import model_from, probe
from .release import plan, score, actions


def predict(binary, meta, cache, part, model, adapted):
    volts = {}
    hashes = {}
    for name in MODES:
        net = model_from(model, name, "second", meta["df"])
        hashes[name] = signature(net)
        volts[name] = probe(binary, net, cues(cache, part, name, meta))
        if name == "selected":
            volts["clamped"] = probe(binary, net, cues(cache, part, "first", meta))
    if adapted is not None:
        net = model_from(adapted, "selected", part + "_train", meta["df"])
        hashes["adapted"] = signature(net)
        volts["adapted"] = probe(binary, net, cues(cache, part, "selected", meta))
    return volts, hashes


def evaluate(rows, overlap, volts):
    scores = {k: [s[k] for s in rows] for k in ("gap", "evidence", "useful")}
    scores["overlap"] = [v * SCALE for v in overlap]
    scores.update({k: [score(v) for v in cells] for k, cells in volts.items()})
    scores["hit"] = [scaled(row[0]) for row in volts["selected"]]
    scores["supported"] = [-scaled(row[1]) for row in volts["selected"]]
    for i, r in enumerate(rows):
        if r["pick"] == 0:
            check(
                scores["selected"][i] == scores["clamped"][i],
                "clamping changed an unchanged answer",
            )
    return scores


def decide(
    binary, old, extra, data, reader, cache, model, out, part, calibration=None, adapted=None
):
    x, t, s = restore(old, extra, data, part, reader)
    meta = metadata(cache, part, x, t, s)
    volts, hashes = predict(binary, meta, cache, part, model, adapted)
    scores = evaluate(s, meta["overlap"], volts)
    p, strategy = policies(old, extra)
    if part == "cal":
        check(calibration is None and adapted is None, "calibration must be separate")
        policy = dict(
            **plan(scores, p, strategy),
            nets=hashes,
            df=meta["df"],
            previous=signature(p),
            extra=signature(strategy),
        )
        write(out / "policy.json", policy)
    else:
        check(part in ("test", "reviews", "wiki"), "wrong test")
        policy = load(calibration / "policy.json")
        check(
            {k: v for k, v in hashes.items() if k != "adapted"} == policy["nets"]
            and policy["df"] == meta["df"]
            and policy["previous"] == signature(p)
            and policy["extra"] == signature(strategy),
            "changed models",
        )
    masks = actions(scores, policy)
    save(
        out / (part + "_decisions.json.gz"),
        dict(
            volts=volts,
            hashes=hashes,
            source=meta["source"],
            scores=scores,
            masks=masks,
            policy=signature(policy),
            ids=meta["ids"],
        ),
    )
    print(
        part,
        len(x),
        {k: sum(m["evidence"]) for k, m in masks.items()},
        sum(masks["single"]["selected"]),
        flush=True,
    )


def validate(part, out, policy, t, s, x):
    data = read(out / (part + "_decisions.json.gz"))
    check(
        data["policy"] == signature(policy)
        and data["source"] == signature([t, s])
        and data["ids"] == signature([q["key"] for q in x]),
        "unaligned decisions",
    )
    check(all(data["hashes"][k] == h for k, h in policy["nets"].items()), "changed support model")
    check(actions(data["scores"], policy) == data["masks"], "recomputed masks differ")
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("binary", "old", "extra", "data", "reader", "cache", "model", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("part")
    p.add_argument("--calibration", type=Path)
    p.add_argument("--adapted", type=Path)
    decide(**vars(p.parse_args()))
