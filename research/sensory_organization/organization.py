"""Audit local developmental decisions and compact the common inner activity of four worlds."""

from itertools import chain
from statistics import mean

from .graph_audit import audit
from .trials import capture, check_family, digest

REVISION = "e7f60667f3febd5a761ce8165e3047fe90247063"
RULES = ("static", "sham", "random", "shuffled", "coactive", "synchronous", "leading")
MASK = (1 << 64) - 1


def splitmix(n):
    n &= MASK
    n = ((n ^ (n >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    n = ((n ^ (n >> 27)) * 0x94D049BB133111EB) & MASK
    return n ^ (n >> 31)


def shifts(seed):
    return [
        splitmix((seed ^ 0xB2B79E1237A3128B) + (i + 1) * 0x9E3779B97F4A7C15) for i in range(480)
    ]


def record(binary, seed, spec):
    worlds = capture(binary, seed, spec)
    common = None
    for row in worlds:
        x = row["response"]
        row["full_digest"] = digest(x)
        events = {
            "lessons": x.pop("practice_trace"),
            "probes": [[r.pop("trace", []) for r in stage["responses"]] for stage in x["series"]],
            "exchanges": x.pop("development", []),
        }
        if common is not None and common != events:
            raise ValueError("the motor assignments influenced local development")
        common = events
    return {"worlds": worlds, "inner": common}


def restore(seed, spec, records):
    inner = records["inner"]
    worlds = []
    for item in records["worlds"]:
        obj = item["response"]
        phases = []
        for stage, traces in zip(obj["series"], inner["probes"], strict=True):
            responses = [
                r | ({"trace": tr} if tr else {})
                for r, tr in zip(stage["responses"], traces, strict=True)
            ]
            phases.append(stage | {"responses": responses})
        full = obj | {"series": phases, "practice_trace": inner["lessons"]}
        if "development" in spec:
            full["development"] = inner["exchanges"]
        elif inner["exchanges"]:
            raise ValueError("unexpected surgery")
        if digest(full) != item["full_digest"]:
            raise ValueError("archive does not reconstruct the recorded simulation")
        worlds.append({"request": item["request"], "response": full})
    return check_family(seed, spec, worlds)


def scores(s, t, events, rotation=0):
    """Count near-simultaneous, paired, leading and rotated near-simultaneous spikes."""
    sync = coactive = lead = shuffled = 0
    for i, spikes in enumerate(events):
        if t in spikes:
            y = spikes[t]
            if s in spikes:
                delta = y - spikes[s]
                sync += abs(delta) <= 200
                coactive += 1
                lead += 360 <= delta <= 960
            other = events[(i + rotation) % len(events)]
            shuffled += s in other and abs(y - other[s]) <= 200
    return (sync, coactive, lead, shuffled)


def decide(q, rows, used, layout, rule, parts, history, offsets):
    slots, src, choice = q["slots"], q["sources"], q["choice"]
    if not (
        len(slots) == len(src) == len(set(slots)) == len(set(src)) == 4
        and not used.intersection(slots)
        and choice in range(4)
        and (choice == 0) == (rule == "sham")
    ):
        raise ValueError("overlapping or invalid quartet")
    used.update(slots)
    cells = [i // 12 for i in slots]
    width = 480 // layout["parts"]
    part = cells[0] // width
    if (
        len(set(cells)) != 4
        or part not in parts
        or any(t // width != part for t in cells + src)
        or len({i % 5 == 4 for i in src}) != 1
    ):
        raise ValueError("changed part or polarity")
    for slot, t, s in zip(slots, cells, src, strict=True):
        j = slot % 12
        if (
            j >= 12 - layout["bridges"]
            or rows[t][j] != s
            or t in src
            or set(rows[t]) & set(src) != {s}
        ):
            raise ValueError("invalid or duplicate local source")
    totals = []
    for pairing in range(4):
        counts = [
            scores(src[i ^ pairing], t, history, offsets[src[i ^ pairing]])
            for i, t in enumerate(cells)
        ]
        totals.append([sum(k) for k in zip(*counts, strict=True)])
    if q["aligned"] != [totals[0][0], totals[choice][0]]:
        raise ValueError("different spike timing counts")
    if rule not in ("random", "sham"):
        index = ("synchronous", "coactive", "leading", "shuffled").index(rule)
        if totals[choice][index] != max(r[index] for r in totals[1:]):
            raise ValueError("unexplained developmental selection")
    for i, slot in enumerate(slots):
        rows[slot // 12][slot % 12] = src[i ^ choice]
    return part


def verify_changes(seed, spec, inner, graph):
    layout = spec["layout"]
    cfg = spec.get("development")
    offsets = shifts(seed)
    used = set()
    rows = [list(r) for r in graph["internal"]]
    if cfg:
        previous = 0
        for stage in inner["exchanges"]:
            counts = dict.fromkeys(cfg["parts"], 0)
            history = [dict(r) for r in inner["lessons"][previous : stage["step"]]]
            for d in stage["decisions"]:
                p = decide(d, rows, used, layout, cfg["rule"], cfg["parts"], history, offsets)
                counts[p] += 1
            if set(counts.values()) != {cfg["quartets"]}:
                raise ValueError("unbalanced developmental budget")
            previous = stage["step"]
        audit(graph | {"internal": rows})
    return rows


def fraction(rows):
    """Fraction of contacts in auxiliary regions that link cells in the same delay group.
    In uniform regions this partition is only a negative control.
    """
    return mean(
        (t // 5) % 2 == (s // 5) % 2 for t, row in enumerate(rows[240:], 240) for s in row[:6]
    )


def future(rows, traces, targets=range(240, 480), local=6):
    """Co-firing on probes that never entered learning or development."""
    numerator = denominator = 0
    for trace in traces:
        times = dict(trace)
        for t in targets:
            if t not in times:
                continue
            for s in rows[t][:local]:
                numerator += s in times and abs(times[t] - times[s]) <= 200
                denominator += 1
    return numerator / denominator if denominator else None


def slots(inner):
    return [q["slots"] for q in chain.from_iterable(r["decisions"] for r in inner["exchanges"])]
