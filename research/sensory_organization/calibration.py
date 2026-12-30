"""Identify local spike order on random sensory impulses before any labelled exposure."""

import random
from collections import Counter, defaultdict
from statistics import median

from .graph_audit import audit, inspect
from .regional_survey import combination
from .trials import digest, run, validate_trace

N = 48
TIMINGS = ("interleaved", "inverted")


def sample(seed):
    rng = random.Random(f"calibration/{seed}")
    return [sorted(rng.sample(range(128), 24)) for _ in range(N)]


def stimulus(seed, timing):
    setup = combination(timing=timing)
    return {
        "seed": seed,
        "settings": setup["settings"],
        "layout": setup["layout"],
        "lessons": [],
        "at": [0],
        "trace": True,
        "probes": [{"cue": q} for q in sample(seed)] + [{"cue": ()}],
    }


def record(binary, seed, timing):
    job = stimulus(seed, timing)
    network = inspect(binary, seed, job["layout"])
    if network["seed"] != seed or any(network["layout"][k] != v for k, v in job["layout"].items()):
        raise ValueError("unmatched calibration graph")
    reply = run(binary, job)
    return {
        "graph": audit(network),
        "initial": network["internal"],
        "request": reply["request"],
        "traces": [q.get("trace", []) for q in reply["response"]["series"][0]["responses"][:-1]],
    }


def local_edges(graph):
    if len(graph) != 480:
        raise ValueError("missing cells")
    result = {}
    for t, row in enumerate(graph[240:], 240):
        if len(row) != len(set(row)) or len(row) != 12 or t in row:
            raise ValueError("incorrect inputs")
        for j, s in enumerate(row[:6]):
            if t // 120 != s // 120:
                raise ValueError("source outside the local circuit")
            result[12 * t + j] = (s, t)
    return result


def masks(edges, traces):
    """Use only the two cells' own response histories. No topology roles, coordinates or labels."""
    times = defaultdict(list)
    events = [dict(q) for q in traces]
    if len(events) != N:
        raise ValueError("incomplete calibration")
    for e in events:
        for i, t in e.items():
            times[i].append(t)
    typical = {i: median(ts) for i, ts in times.items()}
    out = {k: [] for k in ("onset", "pair", "early", "shift", "both", "back")}
    for edge, (s, t) in edges.items():
        if s not in typical or t not in typical:
            continue
        if 360 <= typical[t] - typical[s] <= 960:
            out["onset"].append(edge)
        same = [(i, q[t] - q[s]) for i, q in enumerate(events) if t in q and s in q]
        if same:
            out["both"].append(edge)
        if any(360 <= dt <= 960 for _, dt in same):
            out["pair"].append(edge)
        if any(i < 12 and 360 <= dt <= 960 for i, dt in same):
            out["early"].append(edge)
        if any(360 <= -dt <= 960 for _, dt in same):
            out["back"].append(edge)
        if any(
            t in q and s in events[i - 1] and 360 <= q[t] - events[i - 1][s] <= 960
            for i, q in enumerate(events)
        ):
            out["shift"].append(edge)
    return out


def permute(edges, ids, seed):
    """Draw new slots without replacement for the same recipient and presynaptic sign."""
    by_group = defaultdict(list)

    def group(edge):
        s, t = edges[edge]
        return t, s % 5 == 4

    for edge in sorted(edges):
        by_group[group(edge)].append(edge)
    rng = random.Random(f"placebo/{seed}")
    counts = Counter(map(group, ids))
    result = sorted(edge for k, v in sorted(counts.items()) for edge in rng.sample(by_group[k], v))
    if Counter(map(group, result)) != counts:
        raise ValueError("different distribution of signs or recipients")
    return result


def assigned(seed, timing, data):
    if (
        digest(stimulus(seed, timing)) != data["request"]
        or digest(data["initial"]) != data["graph"]["graph"]
    ):
        raise ValueError("invalid calibration archive")
    for q in data["traces"]:
        validate_trace(q, {"parts": 4})
    edges = local_edges(data["initial"])
    labels = masks(edges, data["traces"])
    for k in ("onset", "pair", "early"):
        labels[k + "control"] = permute(edges, labels[k], seed)
    # This separate benchmark uses the known structural assignment. Used only after blind choices.
    from .matching import fast

    labels["oracle"] = [e for e, (s, t) in edges.items() if fast(s, timing) and not fast(t, timing)]
    labels["all"] = sorted(edges)
    labels["free"] = []
    return labels
