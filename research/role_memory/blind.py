"""Evaluate without reading role or intent targets. Save every prediction before grading."""

import argparse
from pathlib import Path
from allocation.corpus import draw
from capability_lab.experiment import signature, read, save, check
from corroboration.evaluate import read as load
from .corpus import block
from .train import base_choices
from .signals import MODES, currents, extract


def shift(lines, choices):
    order = sorted(range(len(lines)), key=lambda i: draw(lines[i].key, 14004))
    other = [None] * len(lines)
    for i, j in zip(order, order[1:] + order[:1], strict=True):
        check(i != j, "identity")
        other[i] = choices[j]
    return other


def run(binary, data, base, trained, out):
    lines, names, empty = block(data, "test")
    first, binding = base_choices(binary, base, lines, names)
    config = load(trained / "selection.json")
    check(empty is None and binding == config["base"], "base")
    answers = {}
    swapped = shift(lines, first)
    for mode, c in zip(MODES, config["results"], strict=True):
        model = read(trained / (mode + ".json.gz"))
        check(
            signature(model) == c["signature"]
            and model["base"] == binding
            and model["mode"] == mode == c["mode"],
            "variant",
        )
        v, m = currents(binary, model, lines, first)
        answers[mode] = extract(lines, first, model["names"], v, m)
        if mode == "sequence":
            for k in ("cut", "local"):
                answers[k] = extract(lines, first, model["names"], v, m, k)
            new_v, new_m = currents(binary, model, lines, swapped)
            check((m == new_m).all(), "changed transitions")
            answers["swapped"] = extract(lines, first, model["names"], new_v, new_m)
        print(mode, len(answers[mode]), flush=True)
    save(
        out / "predictions.json.gz",
        dict(
            inputs=signature([(q.key, q.text) for q in lines]),
            config=signature(config),
            chosen=config["chosen"],
            names=model["names"],
            answers=answers,
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "base", "trained", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
