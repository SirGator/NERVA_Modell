"""Frozen forward paths and the physical return relay. No target access or fitting here."""

from pathlib import Path
import numpy as np
from allocation.corpus import draw
from capability_lab.choice import call
from capability_lab.experiment import read, check, signature
from clarification.crossfit import probe
from corroboration.evaluate import read as load
from role_memory.integration import combine
from role_memory.signals import currents, extract
from .context import offer
from .corpus import fingerprint
from .fit import describe, summary

GAINS = (0, 1, 2, 4, 8, 16, 32)
HOLDS = (0, 256, 1024, 4096)
OPTIONS = ("silent", "typed", "stable", "neutral", "generic", "roles")


def model(folder, info, key):
    obj = read(Path(folder) / (key + ".json.gz"))
    check(summary(obj) == info["files"][key], "changed model " + key)
    if "state" in obj and key in ("near", "joint", "sequence"):
        check(
            obj["names"] == info["roles"]
            and obj["intents"] == info["intents"]
            and obj["mode"] == key,
            "wrong role model",
        )
    else:
        check(obj["names"] == info["intents"] and obj["mode"] == "D", "wrong intent model")
    return obj


def quantize(x):
    check(np.isfinite(x), "nonfinite difference")
    return max(-65535, min(65535, round(1024 * float(x))))


def gaps(values, pairs, early=False):
    return [
        0 if i is None else quantize(v[i] - v[j] if early else v[j] - v[i])
        for v, (i, j) in zip(values, pairs, strict=True)
    ]


def shuffle(lines, values):
    check(len(lines) > 1, "shuffle requires at least two rows")
    order = sorted(range(len(lines)), key=lambda i: draw(lines[i].key, 15004))
    res = [None] * len(lines)
    for i, j in zip(order, order[1:] + order[:1], strict=True):
        check(i != j, "shuffle fixed point")
        res[i] = values[j]
    return res


def two_views(binary, folder, info, lines, pairs):
    both = lines + lines
    candidates = [a for a, _ in pairs] + [b for _, b in pairs]
    direct, _ = currents(binary, model(folder, info, "joint"), both, candidates)
    seq, m = currents(binary, model(folder, info, "sequence"), both, candidates)
    values, edges = combine(direct, seq, m, 0.25, -0.125)
    answers = extract(both, candidates, info["roles"], values, edges)
    return answers[: len(lines)], answers[len(lines) :]


def collect(binary, folder, lines, controls=True):
    info = load(Path(folder) / "readers.json")
    roles = info["roles"]
    check(
        lines and all(not any(0x3400 <= ord(ch) <= 0x34FE for ch in q.text) for q in lines),
        "empty input or reserved role symbol",
    )
    initial = probe(binary, model(folder, info, "best"), lines)
    pairs = [offer(v) for v in initial]
    original, alternative = two_views(binary, folder, info, lines, pairs)
    no_context = [None] * len(lines)
    neutral, _ = currents(binary, model(folder, info, "near"), lines, no_context)
    n = neutral.shape[1]
    neutral_rows = extract(lines, no_context, roles, neutral, np.zeros((n + 1, n)))
    first = [r[1] for r in original]
    second = [r[1] for r in alternative]
    plain = [r[1] for r in neutral_rows]
    marked = model(folder, info, "typed")
    layouts = [describe(lines, groups, roles, "typed") for groups in (first, second, plain)]
    if controls:
        layouts.append(describe(lines, first, roles, "typed", 1))
    raw = probe(binary, marked, [q for layout in layouts for q in layout])
    end = len(lines)
    signals = {}
    for i, name in enumerate(("typed", "other", "neutral", "renamed")[: len(layouts)]):
        signals[name] = gaps(raw[i * end : (i + 1) * end], pairs)
    if controls:
        signals["shuffled"] = gaps(shuffle(lines, raw[:end]), pairs)
    signals["stable"] = [min(x, y) for x, y in zip(signals["typed"], signals["other"], strict=True)]
    for view in ("generic", "roles"):
        transformed = describe(lines, first, roles, view)
        signals[view] = gaps(probe(binary, model(folder, info, view), transformed), pairs)
    early = gaps(initial, pairs, True)
    check(all(g >= 0 for g in early), "negative first gap")
    return dict(
        models=signature(info),
        inputs=fingerprint(lines),
        first=original,
        second=alternative,
        gap=early,
        signals=signals,
    )


def request(bundle, source, gain, hold):
    check(source in bundle["signals"] and gain in GAINS and hold in HOLDS, "route")
    return dict(
        op="feedback",
        gain=gain,
        hold=hold,
        gaps=list(zip(bundle["gap"], bundle["signals"][source], strict=True)),
    )


def respond(binary, requests):
    results = call(binary, "allocate", requests)
    for job, changes in zip(requests, results, strict=True):
        check(
            changes == [job["gain"] * y > 8 * x + job["hold"] for x, y in job["gaps"]],
            "relay voltage mismatch",
        )
    return results


def route(bundle, changes, reread=True):
    out = []
    for a, b, change in zip(bundle["first"], bundle["second"], changes, strict=True):
        check(
            not change or (a[0] is not None and b[0] is not None and a[0] != b[0]), "invalid switch"
        )
        out.append([b[0], b[1] if reread else a[1]] if change else a)
    return out
