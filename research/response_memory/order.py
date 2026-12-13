"""Learn an ordering of fields without observing the values or sentence at inference."""

import argparse
from collections import Counter
import math
import numpy as np
from pathlib import Path
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write

MODES = ("static", "history")
TRACES = ("off", "swapped", "short", "medium", "long", "mask")


def structure(frame):
    return (
        frame["source"],
        frame["service"],
        tuple(frame["actions"]),
        tuple(k for k, _ in frame["slots"]),
    )


def service_name(service):
    return service.split("_")[0]


def atoms(role):
    return tuple(role.split(".")[-1].lower().split("_"))


def groups(s, mode):
    src, service, actions, roles = s
    domain = service_name(service)
    context = tuple(sorted(set(r.split(".")[0] for r in roles))) if src == "sgd" else actions
    n = len(roles)
    seen = Counter()
    for role in roles:
        rank = seen[role]
        seen[role] += 1
        broad = role.split(".")[-1]
        parts = atoms(role)
        fixed = {
            ("bias",),
            ("field", role),
            ("kind", broad),
            ("source", src, role),
            ("domain", src, domain, role),
            ("topic", src, context, role),
            ("ordinal", role, rank),
            ("kind_pos", src, broad, rank),
            ("set", s, role, rank),
            ("count", src, role, n),
        }
        for part in parts:
            fixed.update((("word", part), ("seen", context, part), ("class", src, part)))
        for r in roles:
            fixed.update((("with", role, r), ("also", src, role, r), ("both", context, role, r)))
        previous = []
        for r in (*roles, ""):
            previous.append(
                {
                    ("prev", role, r),
                    ("source_prev", src, role, r),
                    ("topic_prev", context, role, r),
                    ("prev_basic", broad, r.split(".")[-1]),
                }
                if mode == "history"
                else set()
            )
        position = []
        for j in range(n):
            position.append(
                {
                    ("at", role, j),
                    ("source_at", src, role, j),
                    ("topic_at", context, role, j),
                    ("when", src, n, role, j),
                    ("end", role, n - j),
                }
                if mode == "history"
                else set()
            )
        yield [fixed], previous, position


def dictionary(descriptions, mode):
    sets = [set(), set(), set()]
    for s in descriptions:
        for triple in groups(s, mode):
            for dest, part in zip(sets, triple, strict=True):
                for block in part:
                    dest.update(map(repr, block))
    vocab = [x for table in sets for x in sorted(table)]
    check(len(set(vocab)) == len(vocab) <= 400000, "vocabulary overflow")
    return vocab


def encode(s, mode, address):
    def lookup(xs):
        return sorted(address[u] for x in xs if (u := repr(x)) in address)

    return [
        dict(fixed=lookup(f[0]), previous=list(map(lookup, p)), positions=list(map(lookup, t)))
        for f, p, t in groups(s, mode)
    ]


def teach(binary, rows, mode, rounds=5):
    lesson = []
    index = {}
    names = []
    for q in rows:
        path = q["teacher"]["order"]
        if path is None or len(path) < 2:
            continue
        key = structure(q["frame"])
        lesson.append([index.setdefault(key, len(index)), path])
        names.append(q["key"])
    vocab = dictionary(index, mode)
    ids = {x: i for i, x in enumerate(vocab)}
    frames = [encode(s, mode, ids) for s in index]
    print(mode, len(lesson), len(frames), len(vocab), flush=True)
    schedule = [
        sorted(range(len(lesson)), key=lambda i: signature([19010 + j, names[i]]))
        for j in range(rounds)
    ]
    request = dict(
        op="phrases",
        phase="learn",
        inputs=len(vocab),
        frames=frames,
        lessons=lesson,
        rounds=schedule,
    )
    (reply,) = call(binary, "allocate", [request])
    check(len(reply["state"]["rows"]) == len(vocab), "wrong width")
    return dict(
        vocab=vocab,
        mode=mode,
        state=reply["state"],
        stats=reply["stats"],
        request=signature(request),
    )


def verify(frame, reply, weights):
    """Independent check of every long-trace choice and the readout's signed currents."""
    n = len(frame)
    result = {k: reply[k]["order"] for k in TRACES}
    check(all(len(x) == n and all(0 <= i < n for i in x) for x in result.values()), "invalid field")
    long = result["long"]
    check(sorted(long) == list(range(n)) and result["mask"] == long, "incomplete response")
    history = reply["long"]["history"]
    trace = [0.0] * n
    last = n
    check(len(history) == n, "incomplete history")
    for pos, (row, y) in enumerate(zip(history, long, strict=True)):
        check(len(row) == n, "candidate count")
        raw = [np.float32(a[0]) for a in row]
        for j, (f, (v, b, p, total)) in enumerate(zip(frame, row, strict=True)):
            cues = f["fixed"] + f["previous"][last] + f["positions"][pos]
            z = np.add.accumulate(np.asarray([weights[i] for i in cues], dtype=np.float32))[-1]
            expected = (np.float32(v) - min(raw)) / max(np.float32(1e-6), max(raw) - min(raw))
            check(
                z == np.float32(v)
                and -1e-7 <= b <= 1.000001
                and abs(b - expected) < 1e-5
                and abs(total - b + 2 * p) < 1e-6
                and abs(trace[j] - p) < 1e-6,
                "trace drift",
            )
            trace[j] = (p + (j == y)) * math.exp(-1 / 16)
        check(max(range(n), key=lambda j: row[j][3]) == y, "wrong winner")
        last = y
    return result


def display(binary, net, frames):
    shapes = list(dict.fromkeys(structure(f) for f in frames))
    ids = {x: i for i, x in enumerate(net["vocab"])}
    matrix = [encode(s, net["mode"], ids) for s in shapes]
    request = dict(op="phrases", phase="say", state=net["state"], frames=matrix)
    (ans,) = call(binary, "allocate", [request])
    weights = [row[0][1] if row else 0.0 for row in net["state"]["rows"]]
    result = {s: verify(f, r, weights) for s, f, r in zip(shapes, matrix, ans, strict=True)}
    return [result[structure(f)] for f in frames], dict(shapes=shapes, answers=ans)


def train(binary, base, mode, out):
    rows = read(base / "train.json.gz")
    model = teach(binary, rows, mode)
    save(out / "plan.json.gz", model)
    print(mode, model["stats"][-1], flush=True)
    write(
        out / "training.json",
        dict(net=signature(model), lessons=signature(rows), inputs=len(model["vocab"])),
    )


def predict(binary, base, model, part, out):
    items = read(base / (part + ".json.gz"))
    net = read(model / "plan.json.gz")
    result, details = display(binary, net, [q["frame"] for q in items])
    save(
        out / (part + "_orders.json.gz"),
        dict(
            mode=net["mode"],
            net=signature(net),
            inputs=signature(items),
            rows=result,
            details=details,
        ),
    )
    print(part, net["mode"], len(items), len(details["shapes"]), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in ((train, "binary base mode out"), (predict, "binary base model part out")):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            if k in ("mode", "part"):
                cmd.add_argument(k, choices=MODES if k == "mode" else ("eval", "test"))
            else:
                cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
