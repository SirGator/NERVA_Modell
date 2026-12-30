"""Audit timed visual decisions across upstream tissue layouts from captured input events."""

import random
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import (
    assert_equal,
    classroom,
    observed,
    panel,
    pictures,
)
from sensory_organization.trials import read

from .audit_pacing import IDS, summarize
from .clock_replay import FIELD, audit_practice, direct, split
from .onset_replay import Tissue

TIMED = (
    "varied",
    "edge",
    "overload",
    "lead14",
    "lead15",
    "lead16",
    "lead17",
    "split16",
    "sweep",
    "lead18",
    "lead19",
    "lead20",
    "lead21",
    "lead22",
    "lead23",
    "split22",
    "sweep22",
)


def active(b):
    return [i for i in range(128) if (b >> i) & 1]


def randomized(n, k, key, images):
    draw = random.Random(f"timing/{n}/{k}")
    start = 1201 + draw.randrange(1001)
    second = start + 150 + draw.randrange(81)
    third = start + 320 + draw.randrange(121)
    a, b = 9 + draw.randrange(3), 8 + draw.randrange(2)
    q = active(images[0])
    draw.shuffle(q)
    view = ("zoom2", "joint", "bold")[draw.randrange(3)]
    sign = "hry"[draw.randrange(3)]
    source = active(pictures()[view, sign]) if draw.randrange(2) else range(128)
    values = draw.sample(source, 13)
    take = {
        "varied": 1 + draw.randrange(12),
        "edge": 12,
        "overload": 13,
        "lead14": 14,
        "lead15": 15,
        "lead16": 16,
        "lead17": 17,
        "lead18": 18,
        "lead19": 19,
        "lead20": 20,
        "lead21": 21,
        "lead22": 22,
        "lead23": 23,
        "split16": 16,
        "split22": 22,
        "sweep": 1 + (n + k) % 16,
        "sweep22": 1 + (n + k) % 22,
    }[key]
    if take > 13:
        remaining = sorted(i for i in source if i not in values)
        generator = random.Random(f"precursor/{n}/{k}")
        values += generator.sample(remaining, 4)
        if take > 17:
            values += generator.sample([i for i in remaining if i not in values], 6)
    signals = {}
    for pos, bit in enumerate(values[:take]):
        t = 181 if key in ("split16", "split22") and pos >= take // 2 else 1
        signals[t] = signals.get(t, 0) | (1 << bit)
    for j, i in enumerate(q):
        t = start if j < a else second if j < a + b else third
        signals[t] = signals.get(t, 0) | (1 << i)
    for t, bits in zip((2000, 3200), images[1:], strict=True):
        for i in active(bits):
            arrival = start + t + draw.randrange(71 if key == "edge" else 801)
            signals[arrival] = signals.get(arrival, 0) | (1 << i)
    return signals


def schedule(n, k, key, images):
    if key in ("abort1", "abort2"):
        full = randomized(n, k, "lead22", images)
        stop = sorted(full)[1 if key == "abort1" else 2]
        return {t: b for t, b in full.items() if t <= stop}
    if key == "nominal":
        return {t: b for t, b in zip((1, 2401, 3601), images, strict=True) if b}
    if key in TIMED:
        return randomized(n, k, key, images)
    q = active(images[0])
    random.Random(f"fragment/{n}/{k}").shuffle(q)
    signals = {}
    if key != "clean":
        source = range(128)
        if key == "foil":
            book = pictures()
            source = active(book[("zoom2", "joint", "bold")[k % 3], "hry"[k // 3 % 3]])
        elif key != "noise":
            raise ValueError("unstudied precursor")
        signals[1] = sum(2**i for i in random.Random(f"early/{n}/{k}").sample(source, 12))
    for j, i in enumerate(q):
        t = 1601 + 200 * ((j >= 10) + (j >= 18))
        signals[t] = signals.get(t, 0) | (1 << i)
    for t, b in zip((3601, 4801), images[1:], strict=True):
        if b:
            signals[t] = b
    return signals


def evidence(item, counts, *, extra_lessons=None):
    n = item["description"]["seed"]
    modes = item["description"]["spec"]["modes"]
    data = {key: [{}, {}] for key in modes}
    rates = {key: Counter() for key in modes}
    reference = []
    tasks = list(panel(n, True))
    for w, row in enumerate(item["records"]):
        z = row["response"]
        clock = z["timed_visual"]["clock"]
        region = Tissue(n, z["timed_visual"]) if "onset" in clock else None
        if z["seed"] != n or len(z["tests"]) != 156 * len(modes) + 1 or z["tests"][-1]["events"]:
            raise ValueError("incorrect panel")
        earlier, base, charge = audit_practice(z, region)
        if extra_lessons is not None:
            extra_lessons(item["description"], z, base, counts)
        reference.append(base)
        counts["boundaries"] += earlier["boundaries"]
        counts["updates"] += earlier["updates"]
        counts["weights"] += earlier["weights"]
        counts["runs"] += 1
        if region:
            counts["tissue_updates"] += sum(sum(r["changes"][3:]) for r in z["training"])
            counts["weights"] += 6144
        counts["episodes"] += len(z["training"]) + len(z["tests"])
        counts["spikes"] += sum(
            b.bit_count() for r in z["training"] + z["tests"] for b in observed(r).values()
        )
        if any(any(t["changes"]) for t in z["tests"]):
            raise ValueError("learned during testing")
        verify = direct(z, charge)
        for j, key in enumerate(modes):
            for idx, k in enumerate(IDS):
                target = tasks[k][0]
                trial = z["tests"][j * 156 + idx]
                spikes = observed(trial)
                # The nominal panel was already replayed with all 96 lessons.
                nominal = observed(base["tests"][idx])
                if j:
                    raw, inside = split(trial, clock, region)
                else:
                    raw = {t: (b >> 675) & FIELD for t, b in spikes.items() if (b >> 675) & FIELD}
                    inside = nominal
                if raw != schedule(n, k, key, target):
                    raise ValueError("different electrode sequence")
                data[key][w][k] = inside
                tick = [t - 51 for t, b in spikes.items() if (b >> 931) & 1]
                if key in ("abort1", "abort2"):
                    verify(inside)
                    rates[key]["triggered"] += int(bool(tick))
                    rates[key]["released"] += int(any(b & FIELD for b in inside.values()))
                    continue
                if tick:
                    if key in TIMED:
                        events = sorted(raw)
                        start = 2 if key in ("split16", "split22") else 1
                        rates[key]["early"] += tick[0] + 1 < events[start]
                        fragment = item["description"]["spec"].get("fragment", 2)
                        rates[key]["timely"] += tick[0] + 1 == events[start + fragment - 1]
                    else:
                        delta = tick[0] - (1600 if j else 0)
                        rates[key]["early"] += delta < 0
                        rates[key]["timely"] += delta in range(41)
                    rates[key]["identical"] += {
                        t - tick[0]: b for t, b in inside.items()
                    } == nominal
                if j:
                    verify(inside)
                if k >= 240:
                    chosen = 1 + int((tasks[k][2] == "g") != bool(w))
                    routed = 0
                    for b in inside.values():
                        routed |= (b >> 480) & FIELD
                    rates[key]["unseen"] += routed == target[chosen]
    ports = list(range(4))
    random.Random(f"ports/{n}").shuffle(ports)
    instruction = reference
    if extra_lessons is not None:
        instruction = [r | {"training": r["training"][:96]} for r in reference]
    classroom("SS", tasks, dict(zip("imcx", ports, strict=True)), instruction)
    results = {}
    for key in modes:
        if key in ("abort1", "abort2"):
            results[key] = {k: rates[key][k] / 312 for k in ("triggered", "released")}
            continue
        result = summarize(n, data[key], tasks)
        del result["transfer"]
        result.update({k: rates[key][k] / 312 for k in ("timely", "early", "identical")})
        result["unseen"] = rates[key]["unseen"] / 72
        results[key] = result
    return results, reference


def audit(rows, x, seeds, names, *, extra_lessons=None):
    expected = {(n, k) for n in seeds for k in names}
    counts = Counter()
    references = {}
    for item in rows:
        meta = item["description"]
        n, k = meta["seed"], meta["name"]
        expected.remove((n, k))
        rates, ctrl = evidence(item, counts, extra_lessons=extra_lessons)
        if references.setdefault(n, ctrl) != ctrl:
            raise ValueError("changed downstream circuit or training")
        target = x["starts"][str(n)][k]
        if rates.keys() != target.keys():
            raise ValueError("missing test")
        for mode, values in rates.items():
            assert_equal(values, target[mode])
    if expected or set(map(int, x["starts"])) != set(seeds) or set(x["means"]) != set(names):
        raise ValueError("incorrect coverage")
    for k, item in x["means"].items():
        for key, rates in item.items():
            assert_equal(
                {m: mean(s[k][key][m] for s in x["starts"].values()) for m in rates}, rates
            )
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    names = (
        "ten",
        "thirteen",
        "frozen",
        "afferents",
        "inner",
        "isolated",
        "strong",
        "h1",
        "h2",
        "h3",
        "h4",
        "h6",
        "h8",
        "h16",
        "cut",
        "wide",
        "layers",
        "clusters",
    )
    print(audit(read(a.archive), read(a.estimates), range(30961, 30965), names))
