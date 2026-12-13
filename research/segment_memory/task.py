"""Inference shared by evaluation and the local command-line interface."""

from capability_lab.experiment import check, signature
from corroboration.evaluate import read as load
from role_feedback.ask import infer
from .decode import combine_readers, metadata, signals
from .trial import tag


def outer(binary, base, trained, settings, lines, corpus):
    files, info, _ = metadata(base, trained)
    config = load(settings / "selection.json")
    check(config["training"] == signature(files), "changed outer models")
    selected = config["chosen"]
    d, j = selected["direction"], selected["quarter"]
    check(
        selected["name"] == tag(d, j) and d in ("forward", "reverse") and j in range(5),
        "invalid setting",
    )
    original, steps, names = infer(binary, base, lines, corpus)
    answers = original
    if j:
        ids = [a[0] for a in original]
        a = signals(binary, base, trained, lines, ids, "original")
        b = signals(binary, base, trained, lines, ids, d)
        answers = combine_readers(lines, ids, info["roles"], a, b, d, j / 4)
    for step, old, new in zip(steps, original, answers, strict=True):
        check(old[0] == new[0], "intent drift")
        step.update(direction=d, share=j / 4, segmentation_changed=old != new)
    return answers, steps, names


def spec(trained, settings):
    return dict(
        training=signature(load(trained / "training.json")),
        outer=signature(load(settings / "selection.json")),
    )
