"""Resume the two existing readouts. Never open evaluation inputs or targets here."""

import argparse
from pathlib import Path
from allocation.corpus import draw
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from role_feedback.fit import summary
from .prepare import REHEARSE, ROUNDS

METHODS = ("direct", "uniform", "local", "locked", "direct_replay", "local_replay")


def schedule(source, replay):
    ids = ["B" + k for k in source["keys"]]
    if replay:
        check(len(replay["keys"]) == REHEARSE, "wrong rehearsal count")
        ids.extend("A" + k for k in replay["keys"])
    check(len(ids) == len(set(ids)), "duplicate lesson")
    return [sorted(range(len(ids)), key=lambda i: draw(ids[i], 18010 + j)) for j in range(ROUNDS)]


def adapt(binary, job, prior, counts, rule):
    state = prior["state"]
    check(len(counts) == len(state["rows"]), "unknown history")
    job["prior"] = dict(state=state, counts=counts, rule=rule)
    (reply,) = call(binary, "allocate", [job])
    new = reply["state"]
    m = len(state["rows"])
    check(new["outputs"] == state["outputs"] and len(new["rows"]) == job["inputs"], "shape")
    # JSON representations of f32 in the two calls are identical after round-trip.
    altered = sum(x != y for x, y in zip(state["rows"], new["rows"][:m], strict=True))
    check(rule != "locked" or altered == 0, "locked address changed")
    return new, dict(
        stats=reply["stats"],
        altered=altered,
        previous=m,
        inputs=len(new["rows"]),
        contacts=sum(len(row) for row in new["rows"]),
        request=signature(job),
        digest=signature(new),
    )


def run(binary, stored, prior, roles, method, out):
    info = load(stored / "design.json")
    mem = read(stored / "memory.json.gz")
    check(signature(mem) == info["memory"] and method in METHODS, "input drift")
    active = read(stored / "course.json.gz")
    replay = read(stored / "replay.json.gz") if method.endswith("_replay") else None
    rule = method.split("_")[0]
    rounds = schedule(active, replay)
    if replay:
        for field in ("lessons", "sentences"):
            active[field].extend(replay[field])
    report = dict(
        method=method,
        design=signature(info),
        replay=REHEARSE if replay else 0,
        examples=len(active["lessons"]),
        positions=sum(map(len, active["sentences"])),
        order=signature(rounds),
    )
    current = read(prior / "best.json.gz")
    check(summary(current) == mem["intent"], "intent state mismatch")
    state, report["intent"] = adapt(
        binary,
        dict(
            op="continue", inputs=info["features"][0], lessons=active.pop("lessons"), rounds=rounds
        ),
        current,
        mem["counts"][0],
        rule,
    )
    save(out / "intent.json.gz", state)
    print("intent", report["intent"]["altered"], report["intent"]["contacts"], flush=True)
    del current, state
    later = read(roles / "learned.json.gz")
    address = read(stored / "inventory.json.gz")
    check(
        summary(later) == mem["role"] and address["vocab"][: len(later["vocab"])] == later["vocab"],
        "role state mismatch",
    )
    state, report["role"] = adapt(
        binary,
        dict(
            op="trajectory",
            inputs=info["features"][1],
            outputs=later["state"]["outputs"],
            predecessors=address["edges"],
            sentences=active.pop("sentences"),
            rounds=rounds,
        ),
        later,
        mem["counts"][1],
        rule,
    )
    save(out / "role.json.gz", state)
    print("roles", report["role"]["altered"], report["role"]["contacts"], flush=True)
    write(out / "training.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "stored", "prior", "roles"):
        p.add_argument(name, type=Path)
    p.add_argument("method", choices=METHODS)
    p.add_argument("out", type=Path)
    run(**vars(p.parse_args()))
