"""Retention of one visual rule while a second set of questions takes the opposite meaning."""

from functools import cache
from statistics import mean

from sensory_organization.audit_draw import Draw
from sensory_organization.temporal import inspect, simulate
from sensory_organization.trials import NOVEL, TRAIN, bank, digest
from sensory_organization.visual_routes import questions as sources

from .cohort import batches, run
from .glyph_field import electrodes
from .glyph_inputs import CHECKSUM
from .practice_order import weave
from .question_inputs import measurement, question_pair, remeasure
from .reacquisition import PANEL, measures
from .retention import job, verify_limits
from .reversal import practice

REVISION = "300f5fb8def7f9297f7ed22dbf7901800a7e4be4"
SEEDS = list(range(31300, 31303))
TYPES = ("same", "physical", "permuted", "separate")
CAPS = {"incoming": None, "equal": 0.51875, "medium": 0.85, "large": 1.3, "open": 64.0}
LENGTH = len(PANEL) - 1


def variant(which, cap, blocks=4):
    cfg = practice("SS" + "N" * blocks)
    if cap is not None:
        cfg["config"]["maintenance"]["caps"] = {"motor": 0.5, "question": cap}
    return cfg | {"second": which, "images": CHECKSUM}


def designs():
    return {f"{arm}-{k}": variant(arm, v) for arm in TYPES for k, v in CAPS.items()}


def touched(data):
    return {j for v in TRAIN for k in "wg" for j in data[v, k]}


@cache
def prompts(seed, which):
    if which not in TYPES:
        raise ValueError("unapproved question pair")
    a = bank("still")
    b = a if which == "same" else electrodes("adklotv", "legacy")
    origin = list(range(128))
    dest = origin.copy()
    if which in ("permuted", "separate"):
        Draw(seed ^ 0x56A1420B).shuffle(dest)
    if which == "separate":
        # Relabel only from the training supports. Never inspect a test
        # image when deciding how to place the second population.
        first, second = touched(a), touched(b)
        if len(first) + len(second) > len(origin):
            raise ValueError("insufficient space")
        origin.sort(key=lambda i: i not in second)
        dest.sort(key=lambda i: i in first)
    index = dict(zip(origin, dest, strict=True))
    other = {(v, k): tuple(sorted(index[j] for j in b[v, k])) for v in TRAIN + NOVEL for k in "wg"}
    remap = {tuple(a[v, k]): ids for (v, k), ids in other.items()}
    if len(remap) != len(other):
        raise ValueError("ambiguous original questions")
    return remap, touched(a), touched(other)


def groups(seed, spec):
    if "layout" not in spec:
        return prompts(seed, spec["second"])
    if spec["second"] != "physical":
        raise ValueError("the retinal comparison uses unchanged electrode addresses")
    questions, _ = measurement(spec["layout"], spec["flip"], question_pair(seed, spec))
    mapping = dict(questions.values())
    if len(mapping) != len(questions):
        raise ValueError("ambiguous question projection")
    sets = [
        {j for v in TRAIN for k in "wg" for j in questions[bank("still")[v, k]][i]} for i in (0, 1)
    ]
    return mapping, *sets


def original(seed, w, spec):
    task = job(seed, w, spec)
    return remeasure(task, spec) if "layout" in spec else task


def request(seed, w, spec):
    setup = original(seed, w, spec)
    mapping, _, _ = groups(seed, spec)

    def shift(entry):
        return entry | {"cue": mapping[tuple(entry["cue"])]}

    lessons = setup["lessons"]
    if "spacing" in spec:
        if spec["program"] != "SSNNNNSS" or len(lessons) != 384:
            raise ValueError("unapproved sequence for interleaving")
        # All arms have the same first 192 exercises. Only the order
        # of the last two equally long streams varies.
        lessons[96:288] = [shift(entry) for entry in lessons[96:288]]
        lessons[192:] = weave(lessons[288:], lessons[192:288], spec["spacing"])
    else:
        lessons[96:] = [shift(entry) for entry in lessons[96:]]
    probes = [setup["probes"][i] for i in PANEL[:-1]]
    setup["probes"] = probes + [shift(item) for item in probes] + [setup["probes"][-1]]
    setup["observe"] = [96, 192]
    if "threshold_probes" in spec:
        setup["threshold_probes"] = spec["threshold_probes"]
    return setup


def check(n, spec, records):
    full = []
    for w, row in zip((0, 1), records, strict=True):
        setup = request(n, w, spec)
        if row["request"] != digest(setup):
            raise ValueError("changed question support")
        r = row["response"]
        if ("threshold_probes" in r) != ("threshold_probes" in setup):
            raise ValueError("unexpected or missing threshold measurement")
        verify_limits(setup, r)
        states = {}
        for count, record in zip(setup["observe"], r["trajectory"], strict=True):
            if record["step"] != count:
                raise ValueError("unexpected time")
            probe = {key: r[key] for key in ("seed", "cells", "contacts", "timed_visual")}
            states[count] = inspect(setup | {"lessons": []}, probe | record | {"training": []})
        states[len(setup["lessons"])] = inspect(setup, r)
        full.append(states)
    return full


def capture(binary, seed, spec):
    records = [simulate(binary, request(seed, w, spec)) for w in (0, 1)]
    check(seed, spec, records)
    return records


def labels_by_step(n, spec, histories):
    ref = original(n, 0, spec)["probes"]
    labels = {}
    for step in histories[0]:
        moment = {}
        for j, k in enumerate(("first", "second")):
            opposite = j == 1 or spec["program"].startswith("NN")
            selected = [
                histories[w ^ opposite][step][j * LENGTH : (j + 1) * LENGTH] + [0] for w in (0, 1)
            ]
            moment[k] = measures(n, selected, ref, spec["config"])
        labels[str(step)] = moment
    return labels


def result(item):
    d = item["description"]
    n, spec = d["seed"], d["spec"]
    recordings = item["records"]
    labels = labels_by_step(n, spec, check(n, spec, recordings))
    _, a, b = groups(n, spec)
    dormant = a - b
    fields = sources(n, spec["config"].get("dual"))
    changed = {}
    for k, i in (("gate", 0), ("prediction", 2)):
        changed[k] = sum(
            first != last
            for row in recordings
            for j, (first, last) in enumerate(
                zip(
                    row["response"]["trajectory"][0]["weights"][i],
                    row["response"]["weights"][i],
                    strict=True,
                )
            )
            if j % 128 + (128 if fields and fields[i // 2][j % 128][j // 128] else 0) in dormant
        )
    return {
        "masks": labels,
        "overlap": len(a & b),
        "old": len(a),
        "new": len(b),
        "changed": changed,
    }


def outcome(row):
    times = list(map(int, row["masks"]))
    scores = row["masks"]
    first = scores["96"]["first"]
    final = scores[str(max(times))]
    a, b = final["first"], final["second"]
    return {
        "initial": first["correct"].bit_count(),
        "early_b": scores["192"]["second"]["correct"].bit_count(),
        "early_a": scores["192"]["first"]["correct"].bit_count(),
        "first": a["correct"].bit_count(),
        "kept": (first["correct"] & a["correct"]).bit_count(),
        "second": b["correct"].bit_count(),
        "joint": (first["correct"] & a["correct"] & b["correct"]).bit_count(),
        "joint_internal": (first["internal"] & a["internal"] & b["internal"]).bit_count(),
        "joint_transfer": (first["transfer"] & a["transfer"] & b["transfer"]).bit_count(),
        "overlap": row["overlap"],
        "changed": sum(row["changed"].values()),
    }


def report(rows):
    starts = {}
    for n, block in batches(rows):
        starts[str(n)] = {r["description"]["name"]: result(r) for r in block}
    grouped = {k: [outcome(r[k]) for r in starts.values()] for k in next(iter(starts.values()))}
    totals = {
        k: {m: mean(v[m] for v in values) for m in values[0]} for k, values in grouped.items()
    }
    return {"starts": starts, "means": totals}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
