"""Audit an offline first-frame comparison against actual guest records and native spike times."""

from collections import Counter
from itertools import chain, product

from . import audit_visual_guest as ledger
from . import visual_guest as guest

SEEDS = range(31800, 31824)
SCREEN_SHA256 = "796029bc04b8131b7ec77a1ae93e502ea91e53832aac31c4bcdc54ba2c9de77d"
LAYOUTS = {"spatial": None, "mixed": "Mixed", "layers": {"Layers": 4}, "clusters": {"Clusters": 4}}
MODIFIERS = {58, 70, 71, 72, 73, 74, 75, 77}


def validate(model, seed, layout, mode, keyboard):
    graph = (
        None
        if layout == "spatial"
        else {"sizes": [64] * 4, "bridges": 1, "tissue": LAYOUTS[layout]}
    )
    counts = (
        None
        if layout == "spatial"
        else {"local": [192] * 4, "incoming": [64] * 4, "outgoing": [64] * 4}
    )
    cfg = model["config"]
    f = model["frame"]
    if (
        model["hemispheres"] != graph
        or model.get("connections") != counts
        or model["core_contacts"] != 1024
        or model["neurons"] != 4562
        or model["contacts"] != 18878
        or model["learning_rule"] != "ThreeFactor"
        or not model["neuromodulation"]
        or model["requested_learning_rule"]
        != ("Automatic" if mode == "auto" else "ThreeFactorAccumulated")
        or model["weight_update_mode"] != ("DirectF32" if mode == "auto" else "Accumulated")
        or cfg["seed"] != seed
        or cfg["architecture"] != "Hippocampal"
        or cfg["kind"] != "Recurrent"
        or cfg["keyboard"] != "Full"
        or cfg["processing_neurons"] != 256
        or cfg["development"]
        or not all(
            cfg[k]
            for k in ("feedback", "neuromodulation", "learning", "motor_timing", "homeostasis")
        )
        or model["sensor"]
        != {"mode": "Pixels", "resolution": 64, "coding": "Poisson", "max_rate_hz": 120.0}
        or model["visual_exposure"]
        or (f["width"], f["height"], f["start_us"], f["end_us"]) != (640, 400, 1, 50000)
        or f["formed"]
        or f["pruned"]
        or not ledger.whole(f["input"])
        or not ledger.whole(f["changes"])
    ):
        raise ValueError("different VGA trial, graph or rule")
    for group, lo, hi in (("core", 4096, 4352), ("motor", 0, 105)):
        events = f[group]
        if len(set(map(tuple, events))) != len(events) or any(
            type(c) is not int or type(t) is not int or not lo <= c < hi or not 1 <= t <= 50000
            for c, t in events
        ):
            raise ValueError("bad spike")
    counts = Counter(c for c, _ in f["motor"])
    channels = sorted(MODIFIERS.intersection(counts))
    ordinary = {
        c: (count, -min(t for j, t in f["motor"] if j == c))
        for c, count in counts.items()
        if c not in MODIFIERS
    }
    if ordinary:
        best = max(ordinary.values())
        leaders = [k for k in ordinary if ordinary[k] == best]
        if len(leaders) == 1:
            channels.extend(leaders)
    if f["keys"] != [keyboard[c] for c in channels]:
        raise ValueError("keys differ from the motor pulses")
    return ledger.summarize(
        mode, [{"end": f["end_us"], "changes": f["changes"], "learning": model["learning"]}]
    )


def check_anchor(model, ref):
    f = model["frame"]
    g = ref["frames"][0]
    if (
        g["learning"] != model["learning"]
        or g["input"] != f["input"]
        or g["changes"] != f["changes"]
        or g["keys"] != ("+".join(f["keys"]) or "none")
        or Counter(c for c, _ in f["core"]) != Counter(dict(enumerate(g["core"], 4096)))
        or Counter(c for c, _ in f["motor"]) != Counter(dict(enumerate(g["motor"])))
    ):
        raise ValueError("offline and QEMU first frames differ")


def contributions(r):
    return [(v["id"], v["requests"], v["requested"]) for v in r["learning"]["delayed"]]


def contrast(x, y, a, b):
    if x["config"] != y["config"] or x["frame"]["input"] != y["frame"]["input"]:
        raise ValueError("unmatched direct and accumulated inputs")
    requested = a["counts"]["requests"] > 0
    same = contributions(x) == contributions(y)
    visible = a["counts"]["changes"] > 0
    gain = b["contacts_net_changed"] > 0
    explained = a["gross"]["clipped"] == 0 and a["max_balance_error"] <= 1e-12
    return {
        "no_request": int(not requested),
        "direct_changed": int(visible),
        "carry_changed": int(gain),
        "same_requests": int(same),
        "complete_loss": int(same and requested and not visible and gain and explained),
        "requests_direct": a["counts"]["requests"],
        "changes_direct": a["counts"]["changes"],
        "changes_accumulated": b["counts"]["changes"],
        "final_contacts_direct": a["contacts_net_changed"],
        "final_contacts_accumulated": b["contacts_net_changed"],
        "core_diff": int(x["frame"]["core"] != y["frame"]["core"]),
        "motor_diff": int(x["frame"]["motor"] != y["frame"]["motor"]),
        "keys_diff": int(x["frame"]["keys"] != y["frame"]["keys"]),
    }


def evaluate(rows):
    controls = guest.read(guest.ARCHIVE)
    if any(controls[k]["screen"] != SCREEN_SHA256 for k in ("auto", "carry")):
        raise ValueError("the two control sessions must use the recorded VGA screen")
    for mode in ("auto", "carry"):
        ledger.check_run(mode, controls[mode])
    keyboard = controls["auto"]["keyboard"]
    rows = iter(rows)
    starts = {}
    totals = {k: Counter() for k in LAYOUTS}
    first = None
    reference = {}
    for seed, layout in chain([(42, "clusters")], product(SEEDS, LAYOUTS)):
        pair = []
        measures = []
        for mode in ("auto", "carry"):
            row = next(rows, None)
            if row is None or (row["seed"], row["layout"], row["mode"]) != (seed, layout, mode):
                raise ValueError("missing, reordered or duplicate run")
            x = row["model"]
            metrics = validate(x, seed, layout, mode, keyboard)
            if first is None:
                first = x["config"]
            if x["config"] != first | {"seed": seed} or x["frame"]["input"] != reference.setdefault(
                seed, x["frame"]["input"]
            ):
                raise ValueError("different input or profile across graphs")
            if seed == 42:
                check_anchor(x, controls[mode])
            pair.append(x)
            measures.append(metrics)
        values = contrast(*pair, *measures)
        if seed != 42:
            starts.setdefault(str(seed), {})[layout] = values
            totals[layout].update(values)
        else:
            anchor = values
    if next(rows, None) is not None:
        raise ValueError("extra trial")
    return {
        "guest": anchor,
        "starts": starts,
        "totals": totals,
        "decisions": {k: totals[k]["complete_loss"] >= 12 for k in ("spatial", "clusters")},
    }
