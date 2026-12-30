"""Check the per-contact learning balance and all paired frame counts of the VGA pilot."""

from collections import Counter
from math import fsum, isfinite

CONDITIONS = ("untapped", "auto", "carry", "quiet", "pair")
SIGNED = ("requested", "published", "clipped", "rounding")
COUNTS = ("integrations", "signal_integrations", "requests", "requests_without_change", "changes")


def whole(n):
    return type(n) is int and n >= 0


def check_run(name, v):
    r = v["report"]
    h = r["hippocampus"]
    setup = r["hemispheres"]
    graph = {"local": [192] * 4, "incoming": [64] * 4, "outgoing": [64] * 4}
    if (
        len(v["frames"]) != 40
        or len(set(v["keyboard"])) != 105
        or len(v["keyboard"]) != 105
        or len(v["screen"]) != 64
        or any(c not in "0123456789abcdef" for c in v["screen"])
        or "output" in r
        or r["seed"] != 42
        or r["interrupted"]
        or r["steps"] != 40
        or r["requested_steps"] != 40
        or r["sensor_resolution"] != 64
        or r["sensor_channels"] != 4096
        or r["encoding"] != "Brightness"
        or r["processing_neurons"] != 256
        or r["model_kind"] != "Recurrent"
        or r["motor_channels"] != 105
        or not r["full_layout_verified"]
        or not r["keyboard_feedback_verified"]
        or r["keyboard_layout"] != "de-iso105"
        or not r["learning_enabled"]
        or r["frame_changes"]
        or r["formed"]
        or r["pruned"]
        or r["development_enabled"]
        or r["final_core_synapses"] != 1024
        or not r["homeostasis_enabled"]
        or not r["feedback_enabled"]
        or setup
        != {
            "recipe": {"sizes": [64] * 4, "bridges": 1, "tissue": {"Clusters": 4}},
            "initial": graph,
            "final": graph,
        }
        or h["architecture"] != "hippocampal"
        or h["neuromodulation_enabled"] != (name != "quiet")
    ):
        raise ValueError(f"{name} has a different guest or configuration")
    if name != "untapped" and (
        r["learning_rule"] != ("PairStdp" if name == "pair" else "ThreeFactor")
        or r["requested_learning_rule"]
        != {"pair": "PairStdp", "carry": "ThreeFactorAccumulated"}.get(name, "Automatic")
        or r["weight_update_mode"] != ("Accumulated" if name == "carry" else "DirectF32")
        or r["learning_audit"] != "learning.jsonl"
        or r["neuromodulation"] != (name != "quiet")
    ):
        raise ValueError("unmatched learning rule")
    for i, frame in enumerate(v["frames"], 1):
        keys = [] if frame["keys"] == "none" else frame["keys"].split("+")
        inputs = [frame["input"], frame["changes"], *frame["core"], *frame["motor"]]
        if (
            len(frame["core"]) != 256
            or len(frame["motor"]) != 105
            or frame["end"] != 50000 * i
            or not all(whole(j) for j in inputs)
            or len(keys) != len(set(keys))
            or any(
                k not in v["keyboard"] or frame["motor"][v["keyboard"].index(k)] == 0 for k in keys
            )
            or (frame["learning"] is None) != (name == "untapped")
        ):
            raise ValueError("unmatched guest step")
    frames = v["frames"]
    measures = {
        "core_spikes": sum(sum(t["core"]) for t in frames),
        "motor_spikes": sum(sum(t["motor"]) for t in frames),
        "sensory_spikes": sum(t["input"] for t in frames),
        "weight_changes": sum(t["changes"] for t in frames),
        "key_frames": sum(t["keys"] != "none" for t in frames),
    }
    if any(n != r[k] for k, n in measures.items()):
        raise ValueError("inconsistent live totals")
    return measures


def contact(row, previous, mode):
    if (
        not whole(row["id"])
        or not all(whole(row[k]) for k in COUNTS)
        or not row["integrations"]
        >= row["signal_integrations"]
        >= row["requests"]
        >= row["requests_without_change"]
        or row["changes"] > row["integrations"]
        or any(
            len(row[k]) != 2
            or not all(isfinite(v) for v in row[k])
            or not row[k][0] >= 0 >= row[k][1]
            for k in SIGNED
        )
        or not isfinite(row["max_request"])
        or row["max_request"] < 0
        or len(row["carry"]) != 2
        or not all(isfinite(v) for v in row["carry"])
        or row["carry"][0] != previous
        or (mode != "carry" and any(row["carry"]))
    ):
        raise ValueError("invalid contact totals, sign or carry")
    mass = row["requested"][0] - row["requested"][1]
    if (
        (mass > 0) != (row["requests"] > 0)
        or (row["max_request"] > 0) != (mass > 0)
        or row["max_request"] > mass
        or (row["published"] != [0, 0]) != (row["changes"] > 0)
    ):
        raise ValueError("inconsistent requests or publications")
    error = fsum(
        (
            sum(row["requested"]),
            -sum(row["published"]),
            -sum(row["clipped"]),
            -sum(row["rounding"]),
            row["carry"][0],
            -row["carry"][1],
        )
    )
    if abs(error) > 1e-12:
        raise ValueError("unbalanced contact")
    return abs(error)


def summarize(name, frames):
    counts = Counter()
    carry = {}
    changed = Counter()
    requested = set()
    maximum = 0.0
    balance = 0.0
    entries = []
    for frame in frames:
        a = frame["learning"]
        d = a["delayed"]
        if (
            a["start_us"] != frame["end"] - 49999
            or a["end_us"] != frame["end"]
            or a["weight_changes"] != frame["changes"]
            or not all(whole(a[k]) for k in ("tagged", "signal_cells", "tagged_with_signal"))
            or a["tagged_with_signal"] > a["tagged"]
            or a["signal_cells"] > 256
            or (not a["signal_cells"] and a["tagged_with_signal"])
            or (name == "quiet" and a["signal_cells"])
            or (name == "pair" and (d or a["tagged"]))
            or [e["id"] for e in d] != sorted({e["id"] for e in d})
            or (name != "pair" and sum(e["changes"] for e in d) != frame["changes"])
        ):
            raise ValueError("wrong learning window")
        for entry in d:
            i = entry["id"]
            balance = max(balance, contact(entry, carry.get(i, 0), name))
            carry[i] = entry["carry"][1]
            maximum = max(maximum, entry["max_request"])
            if entry["requests"]:
                requested.add(i)
            if entry["changes"]:
                changed[i] += sum(entry["published"])
            counts.update({k: entry[k] for k in COUNTS})
        entries.extend(d)
    if name == "quiet" and (counts["signal_integrations"] or counts["requests"]):
        raise ValueError("learning signal in control")
    return {
        "final": {k: a[k] for k in ("tagged", "signal_cells", "tagged_with_signal")},
        "delayed_rows": len(entries),
        "contacts_requested": len(requested),
        "contacts_published": len(changed),
        "contacts_net_changed": sum(v != 0 for v in changed.values()),
        "absolute_net_change": fsum(abs(v) for v in changed.values()),
        "final_absolute_carry": fsum(abs(v) for v in carry.values()),
        "max_request": maximum,
        "max_balance_error": balance,
        "gross": {k: fsum(e[k][0] - e[k][1] for e in entries) for k in SIGNED},
        "counts": {k: counts[k] for k in COUNTS},
    }


def compare(x, y):
    return {
        k: [i for i, (l, r) in enumerate(zip(x, y, strict=True), 1) if l[k] != r[k]]
        for k in ("core", "motor", "keys", "changes")
    }


def evaluate(data):
    if set(data) != set(CONDITIONS):
        raise ValueError("missing or duplicate condition")
    ref = data["auto"]
    result = {}
    for name in CONDITIONS:
        x = data[name]
        totals = check_run(name, x)
        if (
            x["screen"] != ref["screen"]
            or x["keyboard"] != ref["keyboard"]
            or [f["input"] for f in x["frames"]] != [f["input"] for f in ref["frames"]]
        ):
            raise ValueError("unmatched screen, keyboard or input")
        differences = compare(ref["frames"], x["frames"])
        if name == "untapped" and any(differences.values()):
            raise ValueError("audit changed the observed trajectory")
        result[name] = {"totals": totals, "different_windows": differences}
        if name != "untapped":
            result[name]["learning"] = summarize(name, x["frames"])
    same_requests = []
    for i, (a, b) in enumerate(zip(ref["frames"], data["carry"]["frames"], strict=True), 1):

        def contributions(frame):
            return [(d["id"], d["requests"], d["requested"]) for d in frame["learning"]["delayed"]]

        if contributions(a) == contributions(b):
            same_requests.append(i)
    result["same_direct_and_accumulated_requests"] = same_requests
    return result
