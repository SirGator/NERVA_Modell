"""Separate experiments on short arithmetic questions. Never used by graph development."""

import argparse
from itertools import combinations
from pathlib import Path
import random
import re
from capability_lab.choice import call
from capability_lab.experiment import check, signature
from event_memory.network import save_net, load_net
from response_memory.verify import scaled
from support_memory import learning
from .candidates import signals, term, DIGITS, WIDTH
from .corpus import questions
from .school import natural, synthetic, canonical, exam

WORDS = re.compile(r"[^\W\d_]+")
NAMES = (
    "copy",
    "sum",
    "difference",
    "product",
    "ratio",
    "sum3",
    "sum2_minus",
    "product3",
    "remainder",
)


def correct(a, b):
    try:
        return bool(a) and abs(float(a.replace(",", "")) - float(b)) <= 0.001
    except ValueError:
        return False


def style(q):
    terms = [term(t) for t in WORDS.findall(q["question"])]
    n = len(q["tokens"])
    marks = [
        "source",
        f"length={min(20, n // 8)}",
        f"order={n.bit_length()}",
        f"sentences={min(8, q['text'].count('.'))}",
        *(f"q:{v}" for v in terms),
    ]
    return sorted({h % learning.WIDTH for h in signals(marks)})


def build(q):
    text = q["text"] + " " + q["question"]
    found = list(DIGITS.finditer(text))[:6]
    if not found:
        return None
    goal = [term(t) for t in WORDS.findall(q["question"])]
    tags = set(goal)
    n = len(found)
    cues = [
        signals(
            [
                "bias",
                f"digits:{n}",
                *(f"what:{v}" for v in goal),
                *(f"pair:{a}-{b}" for a, b in zip(goal, goal[1:])),
                *(f"verb:{term(v)}" for v in WORDS.findall(q["text"])),
            ]
        )
    ]
    vals = []
    lines = re.split(r"(?<!\d)[.!?]|[.!?](?=\s|$)", text)
    parts = [set(map(term, WORDS.findall(line))) for line in lines]
    for i, m in enumerate(found):
        value = float(m[0].replace(",", ""))
        vals.append(value)
        idx = len(re.split(r"(?<!\d)[.!?]|[.!?](?=\s|$)", text[: m.start()])) - 1
        context = parts[idx]
        unique = {s for s in context if sum(s in p for p in parts[: len(parts) - 2]) == 1}
        before = list(map(term, WORDS.findall(text[: m.start()])))
        after = list(map(term, WORDS.findall(text[m.end() :])))
        fields = [
            f"position:{i}",
            f"reverse:{n - 1 - i}",
            f"query:{m.start() > len(q['text'])}",
            f"shared:{len(context & tags)}",
            f"sole:{len(unique & tags)}",
            f"small:{value == min(vals[:i] + [float(v[0].replace(',', '')) for v in found[i:]])}",
            *(f"left{j}:{s}" for j, s in enumerate(before[-3:][::-1])),
            *(f"right{j}:{s}" for j, s in enumerate(after[:3])),
            *(f"near{j}:{s in tags}" for j, s in enumerate(after[:2])),
            *(f"in:{s}" for s in context),
        ]
        cues.append(signals(fields))
    paths, answers = [], []

    def offer(op, ids, x):
        paths.append([op, *[v + 1 for v in ids], *([0] * (3 - len(ids)))])
        answers.append((format(x, ".13g"), [found[j][0] for j in ids]))

    for i, x in enumerate(vals):
        offer(0, (i,), x)
    for i, j in combinations(range(n), 2):
        a, b = vals[i], vals[j]
        for op, value in [(1, a + b), (2, abs(a - b)), (3, a * b)]:
            offer(op, (i, j), value)
        if min(a, b) > 0:
            offer(4, (i, j), max(a, b) / min(a, b))
            offer(8, (i, j), max(a, b) % min(a, b))
    for i, j, k in combinations(range(n), 3):
        a, b, c = vals[i], vals[j], vals[k]
        offer(5, (i, j, k), a + b + c)
        offer(6, (i, j, k), a + b - c)
        offer(7, (i, j, k), a * b * c)
    return dict(cues=cues, paths=paths), answers


def train(binary, samples, out, name):
    cases, good = [], []
    for q, t in samples:
        sample = build(q)
        if not sample:
            continue
        case, opts = sample
        ids = [i for i, (a, _) in enumerate(opts) if correct(a, t)]
        if ids:
            cases.append(case)
            good.append(ids)
    rng = random.Random(5820)
    order = list(range(len(cases)))
    req = dict(
        op="quantity",
        phase="train",
        width=WIDTH,
        cases=cases,
        good=good,
        rounds=[rng.sample(order, len(order)) for _ in range(4)],
        fixed=False,
    )
    (reply,) = call(binary, "allocate", [req])
    save_net(
        out,
        name,
        dict(
            **reply,
            task=name,
            width=WIDTH,
            course=signature(req),
            count=len(cases),
            total=len(samples),
        ),
    )
    print(name, len(samples), len(cases), flush=True)


def fit(binary, folder, data, out):
    old = natural(folder)
    avoid = {canonical(q) for q in exam(folder)}
    samples = old + [(q, a) for q, a in synthetic() if canonical(q) not in avoid]
    check(not any(canonical(q) in avoid for q, a in samples), "source overlap")
    train(binary, old, out, "natural")
    train(binary, samples, out, "extended")
    long = random.Random(344).sample(
        [q for q in questions(data, "train") if canonical(q) not in avoid], len(samples)
    )
    bits = [style(q) for q, _ in samples] + list(map(style, long))
    gate = learning.fit(
        binary, "type", "gate", bits, ["correct"] * len(samples) + ["absent"] * len(long), {}
    )
    save_net(out, "gate", gate)


def decode(binary, model, items):
    result = [None] * len(items)
    for start in range(0, len(items), 2000):
        batch = []
        for i, q in enumerate(items[start : start + 2000], start):
            row = build(q)
            if row:
                batch.append((i, *row))
        if not batch:
            continue
        request = dict(
            op="quantity", phase="predict", state=model["state"], cases=[t[1] for t in batch]
        )
        (reply,) = call(binary, "allocate", [request])
        for (i, case, opts), volts in zip(batch, reply, strict=True):
            levels = [[scaled(v) for v in row] for row in volts]

            def score(k):
                op, *ids = case["paths"][k]
                return levels[0][op] + sum(levels[j][op] for j in ids if j)

            j = max(range(len(opts)), key=score)
            text, values = opts[j]
            result[i] = dict(answer=text, inputs=values, op=NAMES[case["paths"][j][0]])
    return result


def choose(binary, out, items, old, name="extended"):
    short = decode(binary, load_net(out, name), items)
    currents = learning.probe(binary, load_net(out, "gate"), list(map(style, items)))
    return [
        dict(
            raw=pick,
            selected=pick is not None and a > b,
            answer=pick["answer"] if pick is not None and a > b else before,
        )
        for before, pick, (a, b) in zip(old, short, currents, strict=True)
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary", "folder", "data", "out"):
        p.add_argument(key, type=Path)
    opt = p.parse_args()
    fit(**vars(opt))
