"""Cross two weight-learning blocks in the regular visual model with matched projection budgets."""

import json
import random
import subprocess
from collections import Counter

from sensory_organization.trials import digest, encode

from . import visual_placement as base
from .cohort import batches, run

REVISION = "d725ff6146212e79a88959654d79026920b2fbe3"
SEEDS = list(range(31720, 31744))
COUNTS = (1, 2, 3, 4, 6, 8, 16)
PROBES = [v * 8 + i for v in range(3, 6) for i in range(4)] + [48]
ORDERS = ("ab", "ba")
HISTORIES = ("none", "first", "second", "both")


def recipe(parts, bridges, tissue="Mixed", sizes=None):
    if type(parts) is not int or not 1 <= parts <= 256:
        raise ValueError("Anzahl der Hemisphären außerhalb des Bereichs.")
    if type(bridges) is not int or not 0 <= bridges <= 4 or (parts == 1 and bridges):
        raise ValueError("Unmögliche Anzahl von Brücken.")
    if sizes is None:
        sizes = [256 // parts + int(i < 256 % parts) for i in range(parts)]
    if len(sizes) != parts or any(type(v) is not int or v < 1 for v in sizes) or sum(sizes) != 256:
        raise ValueError("Die Größen müssen zusammen genau 256 Zellen umfassen.")
    if tissue == "Mixed":
        width = min(sizes) - 1
    else:
        if (
            not isinstance(tissue, dict)
            or len(tissue) != 1
            or not set(tissue) <= {"Layers", "Clusters"}
        ):
            raise ValueError("Unbekannte lokale Verschaltung.")
        n = next(iter(tissue.values()))
        if type(n) is not int or n < 2 or any(size % n for size in sizes):
            raise ValueError("Alle Teile brauchen gleich große Schichten oder Gruppen.")
        width = min(sizes) // n
    if width < 4 - bridges or min(sizes) < bridges:
        raise ValueError("Zu wenige verschiedene Zielzellen für diese Verschaltung.")
    return {"sizes": sizes, "bridges": bridges, "tissue": tissue}


def layouts():
    return {
        "native": None,
        **{f"h{n}": recipe(n, int(n > 1)) for n in COUNTS},
        "h4_closed": recipe(4, 0),
        "h4_half": recipe(4, 2),
        "h4_layers": recipe(4, 1, {"Layers": 4}),
        "h4_clusters": recipe(4, 1, {"Clusters": 4}),
        "h2_small": recipe(2, 1, sizes=[64, 192]),
        "h2_large": recipe(2, 1, sizes=[192, 64]),
    }


def specification(profile, layout):
    return base.designs()[profile] | {"interference": {"layout": layout, "probes": PROBES}}


def designs():
    return {f"{p}_{k}": specification(p, q) for p in base.PROFILE for k, q in layouts().items()}


def request(seed, spec):
    schedule = []
    for pair in range(2):
        rng = random.Random(f"hemispheres/{seed}/{pair}")
        items = [8 * v + 2 * pair + i for v in range(3) for i in range(2)]
        for _ in range(4):
            schedule.extend(rng.sample(items, 6))
        schedule.extend([48, 48])
    return spec | {"seed": seed, "pictures": base.pictures(), "lessons": schedule}


def check(seed, spec, record):
    z = record["response"]
    a = z["interference"]
    layout = spec["interference"]["layout"]
    parts = a["parts"]
    if (
        record["request"] != digest(request(seed, spec))
        or z["seed"] != seed
        or z["config"]["seed"] != seed
        or z["architecture"] != spec["architecture"]
        or z["config"]["architecture"] != z["architecture"]
        or z["rule"] != spec["rule"]
        or z["config"]["neuromodulation"] != spec["neuromodulation"]
        or not z["config"]["learning"]
        or any(z["config"][k] for k in ("feedback", "development", "homeostasis"))
        or z["sensor"]
        != {"mode": "Rgb", "resolution": 16, "coding": "Deterministic", "max_rate_hz": 120.0}
        or a["layout"] != layout
        or [len(g) for g in parts] != ([256] if layout is None else layout["sizes"])
        or sorted(i for g in parts for i in g) != list(range(768, 1024))
        or len(z["initial"]) != 4936
        or len(z["graph"]["edges"]) != 4936
    ):
        raise ValueError("unmatched architecture or input")
    for order in ORDERS:
        d = a[order]
        if (
            set(d) != set(HISTORIES)
            or d["none"]["weights"] != z["initial"]
            or d["none"]["history"][0] != d["second"]["history"][0]
            or d["first"]["history"][0] != d["both"]["history"][0]
        ):
            raise ValueError("learning in frozen control or effect before the second block")
        for arm, p in d.items():
            if (
                len(p["trials"]) != 13
                or len(p["weights"]) != 4936
                or list(map(len, p["history"])) != [26, 26]
            ):
                raise ValueError("missing probe or exposure")
            for phase, h in zip(("first", "second"), p["history"], strict=True):
                if arm not in (phase, "both") and any(frame[3] for frame in h):
                    raise ValueError("changed weight in a frozen block")


def capture(binary, seed, spec):
    job = request(seed, spec)
    z = json.loads(subprocess.check_output([binary], input=encode(job)))
    record = {"request": digest(job), "response": z}
    check(seed, spec, record)
    return record


def measure(reference, own, other, both):
    """The full trace is attributable to a block only if both controls differ."""
    changed = own != reference
    distinct = changed and own != other
    return {
        "changed": int(changed),
        "eligible": int(distinct),
        "exact": int(distinct and own == both),
        "other": int(distinct and other == both),
        "mixed": int(distinct and other != both and own != both),
        "effect": int(other != both),
        "events": len(own ^ reference),
        "repeat": len((own - reference) & (both - other)) + len((reference - own) & (other - both)),
    }


def outcomes(z):
    a = z["interference"]
    membership = {i: k for k, g in enumerate(a["parts"]) for i in g}
    projection = {
        i: ("bridge" if membership[src] != membership[dst] else "local")
        for i, src, dst, *_ in z["graph"]["edges"]
        if src in membership and dst in membership
    }
    out = {
        phase + "_" + field: Counter()
        for phase in ("first", "second")
        for field in ("core", "motor", "keys")
    }
    structural = Counter({k: sum(v == k for v in projection.values()) for k in ("local", "bridge")})
    for order in ORDERS:
        panels = a[order]
        for k in ("local", "bridge"):
            structural[k + "_changed"] += sum(
                z["initial"][i] != panels["both"]["weights"][i]
                for i, v in projection.items()
                if v == k
            )
        for i, trials in enumerate(zip(*(panels[arm]["trials"] for arm in HISTORIES), strict=True)):
            if len({(t["input"], t["start"], t["end"]) for t in trials}) != 1:
                raise ValueError("unmatched probes")
            if i == 12:
                if any(t["core"] or t["motor"] or t["keys"] for t in trials):
                    raise ValueError("response to black frame")
                continue
            first = (i % 4 < 2) == (order == "ab")
            phase = "first" if first else "second"
            for field in ("core", "motor", "keys"):
                none, one, two, both = [
                    set(t[field]) if field == "keys" else {tuple(e) for e in t[field]}
                    for t in trials
                ]
                own, other = (one, two) if first else (two, one)
                out[phase + "_" + field].update(measure(none, own, other, both))
    out["contacts"] = structural
    return out


def matched(items):
    for profile in base.PROFILE:
        native = items[profile + "_native"]
        for k in layouts():
            z = items[profile + "_" + k]
            if z["initial"] != native["initial"] or z["config"] != native["config"]:
                raise ValueError("unmatched initial weights or configuration")
            for p, q in zip(z["graph"]["edges"], native["graph"]["edges"], strict=True):
                if p != q and not (
                    p[:2] == q[:2]
                    and p[3:] == q[3:]
                    and 768 <= p[1] < 1024
                    and 768 <= p[2] < 1024
                    and 768 <= q[2] < 1024
                ):
                    raise ValueError("unmatched visual, motor or recurrent wiring")


def decision(starts):
    out = {}
    for profile in base.PROFILE:
        for a, b in (("h4", "h1"), ("h4_clusters", "h4")):
            pairs = [(row[profile + "_" + a], row[profile + "_" + b]) for row in starts.values()]
            gains = [x["first_core"]["exact"] - y["first_core"]["exact"] for x, y in pairs]
            changed = sum(x["first_core"]["changed"] - y["first_core"]["changed"] for x, y in pairs)
            second = sum(x["second_core"]["exact"] - y["second_core"]["exact"] for x, y in pairs)
            wins = sum(g > 0 for g in gains)
            out[profile + "_" + a] = {
                "reference": b,
                "gains": gains,
                "total": sum(gains),
                "wins": wins,
                "first_changed": changed,
                "second_exact": second,
                "passed": sum(gains) * 100 >= 5 * 288
                and wins >= 12
                and min(changed, second) * 100 >= -3 * 288,
            }
    return out


def report(rows):
    starts = {}
    totals = {}
    for n, group in batches(rows):
        items = {v["description"]["name"]: v["records"]["response"] for v in group}
        if len(items) != len(group) or set(items) != set(designs()):
            raise ValueError("missing or duplicate arrangement")
        matched(items)
        starts[str(n)] = values = {k: outcomes(z) for k, z in items.items()}
        for k, fields in values.items():
            for field, z in fields.items():
                totals.setdefault(k, {}).setdefault(field, Counter()).update(z)
    if list(starts) != list(map(str, SEEDS)):
        raise ValueError("different starts")
    return {"starts": starts, "means": totals, "decisions": decision(starts)}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
