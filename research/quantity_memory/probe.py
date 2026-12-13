"""Intervene on operands at distinct powers of three. No training on probes."""

import argparse
from pathlib import Path
import random
from capability_lab.experiment import signature, check, save, read
from event_memory.network import load_net
from revision_memory.extract import suggest
from revision_memory.passages import passage, extract
from revision_memory.reference import run_items
from corroboration.evaluate import write
from .candidates import OPS
from .reference import prompt
from .predict import predict, winner
from .metric import grade

NAMES = "Bristol Leeds Oxford Dover Hull Cardiff York Boston Dallas Austin Salem Dayton Denver Omaha Madison Tucson Florence Milan Venice Verona Granada Lisbon Dublin Portland".split()
FORMS = [
    ("The library in {} received {} books.", "books", "received"),
    ("The museum in {} recorded {} visitors.", "visitors", "recorded"),
    ("The shop in {} sold {} tickets.", "tickets", "sold"),
    ("The club in {} collected {} donations.", "donations", "collected"),
]


def pair(seed, n):
    rng = random.Random(23179 + seed)
    names = rng.sample(NAMES, 4)
    values = [120 + 80 * i + rng.randrange(27) for i in rng.sample(range(10), 4)]
    form, unit, verb = FORMS[seed % len(FORMS)]
    order = list(range(n))
    rng.shuffle(order)
    a, b = names[:2]
    first, second = (a, b) if seed % 3 else (b, a)
    asks = [
        f"How many {unit} were {verb} in {a}?",
        f"How many {unit} were {verb} in {b}?",
        f"How many {unit} were {verb} in {first} and {second} combined?",
        f"What was the difference in the number of {unit} {verb} in {first} and {second}?",
    ]
    result = []
    for changed in (False, True):
        v = [values[j] + int(changed) * 3**i for i, j in enumerate(order)]
        text = " ".join(form.format(names[j], z) for j, z in zip(order, v, strict=True))
        for op, question in enumerate(asks):
            q = dict(**passage(text), question=question, key=signature([seed, n, op, changed]))
            result.append(q)
    return result, order


def items(limit=96):
    return [q for i in range(limit) for n in (2, 4) for q in pair(i, n)[0]]


def external(models, out):
    run_items(items(8), models, out, prompt)


def apply(binary, old, adapted, net, out):
    x = items()
    a = suggest(binary, load_net(adapted, "adapted"), x)
    b = suggest(binary, load_net(old / "extract", "extract"), x)
    rows = predict(binary, load_net(net, "latent"), x, a, b, full=False)
    save(
        out / "probe.json.gz",
        dict(
            digest=signature(x),
            rows=rows,
            adapted=[extract(q, t["spans"][0]) for q, t in zip(x, a, strict=True)],
        ),
    )


def expression(q, p):
    # Recover coefficients of a *fixed* path. Exclude text containing extra words.
    numbers = [i for i, s in enumerate(q["tokens"]) if s.isdigit()]
    values = [int(q["tokens"][i]) for i in numbers]
    coef = [0] * len(numbers)
    c = 0
    k = p["op"]
    if k in (3, 8):
        c = int(p["answer"])
    else:
        if not p["answer"].lstrip("-").isdigit():
            return None
        ids = []
        for a, b in p["sites"]:
            if b != a + 1 or a not in numbers:
                return None
            ids.append(numbers.index(a))
        if k == 6:
            i, j = ids
            coef[i], coef[j] = (1, -1) if values[i] > values[j] else (-1, 1)
        elif k == 7:
            c = 100
            coef[ids[0]] = -1
        else:
            for j in ids:
                coef[j] += 1
    check(max(map(abs, coef)) <= 1, "reused operand")
    check(
        c + sum(u * v for u, v in zip(coef, values, strict=True)) == int(p["answer"]), "false trace"
    )
    return [c, *coef]


def expected(q, order, k):
    values = [int(s) for s in q["tokens"] if s.isdigit()]
    i, j = map(order.index, (0, 1))
    u, v = values[i], values[j]
    coef = [0] * len(values)
    if k == 3:
        coef[i], coef[j] = (1, -1) if u > v else (-1, 1)
    else:
        coef[i] = int(k != 1)
        coef[j] = int(k != 0)
    return [u, v, u + v, abs(u - v)][k], [0, *coef]


def measure(out, other):
    from .assess import reference

    doc = read(out / "probe.json.gz")
    x = items()
    check(signature(x) == doc["digest"], "different interventions")
    replies = reference(other, items(8))
    groups = {}
    traces = []
    for i in range(96):
        for j, n in enumerate((2, 4)):
            rows, order = pair(i, n)
            for k in range(4):
                z = (i * 2 + j) * 8 + k
                target, coef = expected(rows[k], order, k)
                changed, coef2 = expected(rows[k + 4], order, k)
                check(coef == coef2 and target != changed, "ineffective intervention")
                label = str(n) + ("_read" if k < 2 else "_sum" if k == 2 else "_difference")
                p, t = [winner(doc["rows"][m]) for m in (z, z + 4)]
                options = {
                    "latent": [[p["answer"]], [t["answer"]]],
                    "adapted": [[doc["adapted"][m]] for m in (z, z + 4)],
                }
                if i < 8:
                    options["qwen"] = [replies[z], replies[z + 4]]
                for key, (a, b) in options.items():
                    r = groups.setdefault(key, {}).setdefault(
                        label, dict(n=0, before=0, after=0, both=0)
                    )
                    u = grade(a, [[str(target)]])[0]
                    v = grade(b, [[str(changed)]])[0]
                    r["n"] += 1
                    r["before"] += u
                    r["after"] += v
                    r["both"] += u * v
                e = expression(rows[k], p)
                f = expression(rows[k + 4], t)
                stable = e is not None and e == f
                trace = dict(
                    index=z,
                    group=label,
                    before=p["answer"],
                    after=t["answer"],
                    op=[OPS[p["op"]], OPS[t["op"]]],
                    values=[int(w) for w in rows[k]["tokens"] if w.isdigit()],
                    target=target,
                    changed=changed,
                    coef=coef,
                    e=e,
                    f=f,
                    stable=stable,
                )
                traces.append(trace)
                r = groups["latent"][label]
                for name, val in dict(
                    stable=stable,
                    consistent=stable and e == coef,
                    change=bool(
                        p["answer"].isdigit()
                        and t["answer"].isdigit()
                        and int(t["answer"]) - int(p["answer"]) == changed - target
                    ),
                ).items():
                    r[name] = r.get(name, 0) + int(val)
    write(out / "interventions.json", groups)
    write(out / "traces.json", traces)
    print(groups, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, args in [
        (external, "models out"),
        (apply, "binary old adapted net out"),
        (measure, "out other"),
    ]:
        s = sub.add_parser(fn.__name__)
        s.set_defaults(run=fn)
        for k in args.split():
            s.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("run")(**opt)
