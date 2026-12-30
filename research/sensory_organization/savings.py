"""Identify reversals lost after B and pair their subsequent learning curves by image."""

from itertools import product

from .relearning import BRANCHES, CHECKS, HISTORIES, PANEL, START, reserve, roles
from .scores import choice
from .trials import NOVEL, targets

HORIZON = CHECKS[-2]


def wait(counts):
    """First of two successive complete reversals. None means censored at the last possible start."""
    if len(counts) != len(CHECKS) or any(t not in (0, 1, 2) for t in counts):
        raise ValueError("invalid reversal curve")
    return next(
        (CHECKS[i] for i in range(len(counts) - 1) if counts[i] == counts[i + 1] == 2), None
    )


def strength(panel, seed, role, view, side, background, when, cut=False):
    """A successful reversal needs both assignments on the exact same image."""
    b = role == "b"
    q = PANEL.index((role, view, side))
    hits = 0
    for bit in (0, 1):
        w = (background + 2 * bit) if b else (2 * background + bit)
        m = panel[w][when]
        r = (m["intervention"]["muted"] if cut else m["responses"])[q]
        hits += choice(r) == targets(seed, w)[2 * b + side]
    return int(hits)


def cases(seed, data):
    if set(data) != set(product((0, 1), HISTORIES, BRANCHES)):
        raise ValueError("incomplete set of learning histories")
    out = []
    for swap, idx, bg in product((0, 1), range(len(PANEL)), (0, 1)):
        role, view, side = PANEL[idx]
        ref = data[swap, "ab", "repeat"]
        p = role, view, side, bg
        status = {}
        if role == "a":
            status = {
                "acquired": strength(ref, seed, *p, 36),
                "after": strength(ref, seed, *p, 72),
                "aid": strength(ref, seed, *p, 72, True),
            }
            if 30 in ref[0]:
                status["prior"] = strength(ref, seed, *p, 30)
                status["pre_loss"] = strength(ref, seed, *p, 66)
        if role == "b":
            status = {"after": strength(ref, seed, *p, 72)}
        arms = {}
        for k in BRANCHES:
            if role != "b" and (k == "other") != (role == "d"):
                continue
            group = {}
            for h in HISTORIES:
                n = START[h]
                panel = data[swap, h, k]
                counts = [strength(panel, seed, *p, n + i) for i in CHECKS]
                if role == "a" and h == "ab" and counts[0] != status["after"]:
                    raise ValueError("pre-refresher mismatch")
                if role != "b" and (h != "ab" or k == "other") and counts[0] == 2:
                    raise ValueError("success without a pair of distinguishable worlds")
                group[h] = {
                    "counts": counts,
                    "wait": wait(counts),
                    "follow": strength(panel, seed, *p, n + 48),
                }
            arms[k] = group
        out.append(
            {
                "swap": swap,
                "role": role,
                "view": view,
                "side": side,
                "background": bg,
                "novel": view in NOVEL,
                "reserved": view == reserve(seed),
                "cue": roles(seed, swap)[role][side],
                "status": status,
                "arms": arms,
            }
        )
    return out
