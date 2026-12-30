"""Identify both histories, verify each moved contact and replay each subsequent measurement."""

import random
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import (
    assert_equal,
    classroom,
    input_bits,
    observed,
    panel,
)
from sensory_organization.trials import read

from .audit_reacquisition import score
from .budget_replay import verify
from .cohort import batches, records

HISTORIES = {"rule": "SSNNNN", "opposite": "NNNNNN", "motor": "SSMMMM", "alternate": "MMMMMM"}
SOURCE = {"rule": "opposite", "opposite": "rule", "motor": "alternate", "alternate": "motor"}
GROUPS = {"gate": {0}, "prediction": {2}, "both": {0, 2}, "motor": {1}}
MOMENTS = (96, 288, 360, 384, 432)


def verify_source(name, z, parent, other):
    recipient, method = name.split("-")
    groups = GROUPS[method]
    copy = z["exchange"]
    if copy["step"] != 288 or {i for i, t in enumerate(copy["selected"]) if t} != groups:
        raise ValueError("wrong intervention")
    a, b = [r["trajectory"][1]["weights"] for r in (parent, other)]
    after = z["trajectory"][1]["weights"]
    if (
        copy["before"] != a
        or copy["source"] != b
        or z["trajectory"][0] != parent["trajectory"][0]
        or z["training"][:288] != parent["training"][:288]
        or z["boundaries"][:288] != parent["boundaries"][:288]
    ):
        raise ValueError("unmatched prior practice")
    changes = []
    for i, (before, donor, taken) in enumerate(zip(a, b, after, strict=True)):
        if taken != (donor if i in groups else before):
            raise ValueError("contact from the wrong history")
        changes.append(sum(x != y for x, y in zip(before, taken, strict=True)))
    if changes != copy["changed"]:
        raise ValueError("wrong number of edits")
    for idx, (left, right) in enumerate(zip(parent["training"], other["training"], strict=True)):
        if input_bits(observed(left)) != input_bits(observed(right)) or (
            idx >= 96 and (observed(left).get(6201) != observed(right).get(6201))
        ):
            raise ValueError("inconsistent image or different interference")
    inert = method == ("motor" if recipient in ("rule", "opposite") else "both")
    if inert and (any(changes) or parent != {k: v for k, v in z.items() if k != "exchange"}):
        raise ValueError("unmatched sham")
    if not inert and method in ("both", "motor"):
        for field in ("weights", "tests", "boundaries", "training", "trajectory"):
            length = {"boundaries": 144, "training": 144, "trajectory": 3}.get(field)
            actual, expected = z[field], other[field]
            if length:
                actual, expected = actual[-length:], expected[-length:]
            if actual != expected:
                raise ValueError("the donor's subsequent course differs")
    return sum(changes)


def evidence(n, name, family, counts):
    k = name.split("-")[0]
    ports = list(range(4))
    random.Random(f"ports/{n}").shuffle(ports)
    tasks = list(panel(n, True))
    outputs = family[n, name]
    classroom(HISTORIES[k] + "SSS", tasks, dict(zip("imcx", ports, strict=True)), outputs)
    for w, z in enumerate(outputs):
        if z["seed"] != n or len(z["trajectory"]) != 4 or len(z["boundaries"]) != 432:
            raise ValueError("wrong setup")
        if "retrieval" in z or ("exchange" in z) != (k != name):
            raise ValueError("unexpected treatment")
        if name != k:
            counts["edits"] += verify_source(name, z, family[n, k][w], family[n, SOURCE[k]][w])
            counts["exchanges"] += 1
    table = {}
    for j, t in enumerate(MOMENTS):
        copies = []
        for z in outputs:
            rec = z["trajectory"][j] if j < 4 else z
            if (j < 4 and rec["step"] != t) or len(rec["tests"]) != 157:
                raise ValueError("missing panel")
            view = {f: z[f] for f in ("cells", "contacts", "timed_visual", "seed")}
            view.update(
                weights=rec["weights"],
                tests=rec["tests"],
                training=z["training"][:t],
                boundaries=z["boundaries"][:t],
            )
            edits = z.get("exchange") if t >= 288 else None
            checks = verify(view, exchange=edits)
            if j < 4:
                counts["weights"] += checks["weights"]
                counts["episodes"] += len(view["tests"])
                counts["spikes"] += sum(
                    b.bit_count() for u in view["tests"] for b in observed(u).values()
                )
            else:
                counts.update(checks)
                counts["runs"] += 1
            counts["panels"] += 1
            copies.append(view)
        table[str(t - 288)] = score(n, tasks, copies)
    return table


def audit(rows, x, seeds):
    names = set(HISTORIES)
    names.update(k + "-" + v for k in ("opposite", "rule") for v in ("gate", "prediction"))
    names.update(k + "-" + v for k in HISTORIES for v in ("both", "motor"))
    if set(x["means"]) != names or any(
        set(t) != {str(j - 288) for j in MOMENTS} for t in x["means"].values()
    ):
        raise ValueError("different coverage")
    counts = Counter()
    starts = {}
    for n, block in batches(rows):
        family = {}
        for row in block:
            meta = row["description"]
            key = meta["seed"], meta["name"]
            if key in family or len(row["records"]) != 2:
                raise ValueError("nonunique trial")
            family[key] = [r["response"] for r in row["records"]]
        if set(family) != {(n, k) for k in names} or str(n) in starts:
            raise ValueError("wrong intervention set")
        starts[str(n)] = {name: evidence(n, name, family, counts) for name in names}
    if set(starts) != set(map(str, seeds)):
        raise ValueError("unexpected starts")
    if starts != x["starts"]:
        raise ValueError("different mask of successful cases")
    for k in names:
        for t in (str(h - 288) for h in MOMENTS):
            fields = starts[str(seeds[0])][k][t]
            assert_equal(
                x["means"][k][t],
                {h: mean(s[k][t][h].bit_count() for s in starts.values()) for h in fields},
            )
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), range(31000, 31004)))
