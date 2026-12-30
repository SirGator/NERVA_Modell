"""Independently replay every measurement and compare the actual relearning inputs."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path
from statistics import mean

import numpy as np

from sensory_organization.audit_temporal import classroom, input_bits, observed, panel
from sensory_organization.trials import read

from .audit_omission import cases
from .audit_selectivity import selected_bits, sequence
from .budget_replay import verify

DELAYS = tuple(range(0, 193, 24))
CUES = (*range(72, 144), *range(192, 276))
HISTORIES = {
    "rule": "SSNNNN",
    "opposite": "NNNNNN",
    "motor": "SSMMMM",
    "alternate": "MMMMMM",
    "unchanged": "SSSSSS",
    "fresh": "",
}


def number(flags):
    return int("".join(str(int(b)) for b in reversed(flags)), 2)


def score(seed, tasks, outputs, *, paired=False):
    records = []
    novelty = defaultdict(list)
    for w, r in enumerate(outputs):
        if r["tests"][-1] != {"changes": [0, 0, 0], "events": []}:
            raise ValueError("the blank probe fired")
        tests = dict(zip(CUES, r["tests"][:-1], strict=True))
        records.append({"response": {"tests": tests}})
        for i, t in tests.items():
            events = observed(t)
            prompt, _, q = tasks[i]
            if sequence(events, paired) != prompt:
                raise ValueError("unexpected test panel")
            if i >= 240:
                code = selected_bits(events, paired)
                slot = int((q == "g") != bool(w))
                for k in (0, 1):
                    novelty[k, i // 4].append(code == prompt[1 + (k ^ slot)])
    proxy = {"description": {"seed": seed}, "records": records}
    base = cases(proxy, stimuli=tasks, paired=paired)
    return {
        "correct": number(base["full"]),
        "internal": number(base["exact"]),
        "opposite": number(cases(proxy, reverse=True, stimuli=tasks, paired=paired)["full"]),
        "alternate": number(cases(proxy, alternate=True, stimuli=tasks, paired=paired)["full"]),
        "transfer": number([all(novelty[0, i]) for i in range(60, 69)]),
        "reverse_transfer": number([all(novelty[1, i]) for i in range(60, 69)]),
    }


def evidence(row, totals, histories=HISTORIES):
    d = row["description"]
    name = d["name"]
    n = d["seed"]
    program = histories[name] + "SSSS"
    prior = 48 * (len(program) - 4)
    addresses = list(range(4))
    random.Random(f"ports/{n}").shuffle(addresses)
    tasks = list(panel(n, True))
    outputs = [r["response"] for r in row["records"]]
    if len(outputs) != 2:
        raise ValueError("wrong number of meanings")
    classroom(program, tasks, dict(zip("imcx", addresses, strict=True)), outputs)
    signatures = []
    for z in outputs:
        profile = z["timed_visual"]
        # The final 192 trials must match at the input electrodes and in
        # all eight demonstration spikes, even in the never-trained control.
        stimulus = []
        for trial in z["training"][-384:]:
            obs = observed(trial)
            stimulus.append((*input_bits(obs), (obs.get(6201, 0) >> 128) & 0xFFFFFFFF))
        signatures.append((profile, stimulus))
    all_steps = ([-192] if prior == 288 else []) + list(DELAYS)
    bytime = {}
    for j, key in enumerate(all_steps):
        layer = []
        for z in outputs:
            if len(z["trajectory"]) != len(all_steps) - 1 or "retrieval" in z:
                raise ValueError("wrong number of tests or unexpected intervention")
            count = prior + key
            snap = z["trajectory"][j] if key != 192 else z
            if (key != 192 and snap["step"] != count) or len(z["boundaries"]) != len(z["training"]):
                raise ValueError("wrong clock or number of local budgets")
            state = {k: z[k] for k in ("timed_visual", "seed", "cells", "contacts")}
            state.update(
                training=z["training"][:count],
                tests=snap["tests"],
                weights=snap["weights"],
                boundaries=z["boundaries"][:count],
            )
            result = verify(state)
            # Histories overlap. Count each training episode once.
            if key == 192:
                totals.update(result)
                totals["runs"] += 1
            else:
                totals["weights"] += result["weights"]
                totals["episodes"] += len(state["tests"])
                totals["spikes"] += sum(
                    int(bits, 16).bit_count() for r in state["tests"] for _, bits in r["events"]
                )
            totals["panels"] += 1
            layer.append(state)
        bytime[str(key)] = score(n, tasks, layer)
    return bytime, signatures


def curves(masks):
    values = {k: [masks[str(j)][k].bit_count() for j in DELAYS] for k in masks["0"]}
    perf = values["correct"]
    stable = None
    for j in range(1, len(perf)):
        if perf[j - 1] >= 15 and perf[j] >= 15:
            stable = DELAYS[j - 1]
            break
    area = sum(x + y for x, y in pairwise(perf)) / (16 * 18)
    return {"masks": masks, "stable": stable, "area": area, "curves": values}


def audit(rows, x, seeds, histories=HISTORIES):
    totals = Counter()
    todo = {(n, k) for n in seeds for k in histories}
    starts = {}
    groups = {}
    for row in rows:
        meta = row["description"]
        n, k = meta["seed"], meta["name"]
        todo.remove((n, k))
        masks, sig = evidence(row, totals, histories)
        final = [(p, s[-192:]) for p, s in sig]
        if groups.setdefault(n, final) != final:
            raise ValueError("different rehearsal experiences or circuitry")
        if k not in ("fresh", "unchanged"):
            key = n, histories[k][-1]
            if groups.setdefault(key, sig) != sig:
                raise ValueError("different preceding interference")
        starts.setdefault(str(n), {})[k] = curves(masks)
    if todo or starts != x["starts"] or set(x["means"]) != set(histories):
        raise ValueError("different per-case recovery record")
    for k, out in x["means"].items():
        sample = [s[k] for s in starts.values()]
        if not np.isclose(out["area"], mean(s["area"] for s in sample)):
            raise ValueError("different response area")
        for i, t in enumerate(DELAYS):
            if out["stable"][i] != sum(s["stable"] in DELAYS[: i + 1] for s in sample):
                raise ValueError("incorrect handling of a missing crossing")
            for f, c in out["curves"].items():
                if c[i] != mean(z["curves"][f][i] for z in sample):
                    raise ValueError("different functional trace")
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates), range(30730, 30734)))
