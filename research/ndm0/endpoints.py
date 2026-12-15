"""Prespecified measurement of completed histories. No calls to the Rust host."""

from collections import Counter
from fractions import Fraction
from itertools import pairwise

from .study import check

CHANNELS = 7
TICKS = 10
MIN_TARGETS = 4


def visual(query, templates, label):
    """Jaccard comparison with exact ties, even when fractions look different."""
    scores = [Fraction(len(query & ref), len(query | ref) or 1) for ref in templates]
    desired = scores.pop(label)
    other = max(scores)
    return desired, other, int(desired > other)


def motor(reply, ports, label):
    counts = [len(reply & target) for target in ports]
    desired = counts.pop(label)
    other = max(counts)
    return desired, other, int(desired >= MIN_TARGETS and desired > other)


def classify(flags):
    """A first-half hit, its uninterrupted continuation, and a fresh second-half hit."""
    before, q1, q2, q3, q4 = flags
    early = not before and q2
    old = early and q3 and q4
    late = not (before or q1 or q2) and q4
    return int(early), int(old), int(late)


def stability(windows):
    size = len(windows) // 4
    check(size > 0 and size * 4 == len(windows), "incomplete quarters")
    silence = []
    saturation = []
    for a in range(0, len(windows), size):
        rows = windows[a : a + size]
        silence.append(sum(w["silent"] for w in rows))
        saturation.append(sum(w["saturated"] for w in rows))
    dead = sum(w["silent"] == TICKS for w in windows)
    full = sum(w["saturated"] == TICKS for w in windows)
    ok = (
        max(silence) * 5 <= size * TICKS
        and max(saturation) * 10 <= size * TICKS
        and dead == 0
        and full == 0
    )
    return {
        "stable_activity": int(ok),
        "dead_seconds": dead,
        "full_seconds": full,
        "silent": sum(silence),
        "saturated": sum(saturation),
        "peak_silent_quarter": max(silence),
        "peak_saturated_quarter": max(saturation),
    }


def diversity(actions):
    transitions = Counter(pairwise(actions))
    k = transitions.total()
    if k == 0:
        return 0, Fraction(0)
    return len(transitions), 1 - Fraction(sum(v * v for v in transitions.values()), k * k)


def iid_reference(n):
    k = n - 1
    return Fraction(48 * (k - 1), 49 * k) if k >= 1 else Fraction(0)


def matched(a, b):
    n = min(len(a), len(b))
    na, joint = diversity(a[:n])
    nb, frozen = diversity(b[:n])
    random = iid_reference(n)
    return {
        "prefix_actions": n,
        "prefix_distinct": len(set(a[:n])),
        "prefix_frozen_distinct": len(set(b[:n])),
        "types": na,
        "frozen_types": nb,
        "diversity": float(joint),
        "frozen_diversity": float(frozen),
        "iid_diversity": float(random),
        "diverse": int(n >= 3 and joint > max(frozen, random)),
    }


def validate(r):
    n = r["n"]
    seconds = r["seconds"]
    check(n > 0 and len(r["windows"]) == seconds, "population or duration")
    previous = -1
    # Each non-copy cell has 64 initial inputs, each copy has 16 fixed targets.
    initial = (n - CHANNELS) * 64 + CHANNELS * 16
    extra = 0
    for sec, w in enumerate(r["windows"], 1):
        check(
            w["sec"] == sec and 0 <= w["active"] <= n and w["spikes"] >= w["active"], "wrong second"
        )
        check(
            0 <= w["silent"] and 0 <= w["saturated"] and w["silent"] + w["saturated"] <= TICKS,
            "tick counts",
        )
        check(
            len(w["actions"]) == TICKS and all(-1 <= a < CHANNELS for a in w["actions"]),
            "invalid output",
        )
        check(
            all(w[k] >= 0 for k in ("changes", "growth", "stable", "limited", "edges")), "counter"
        )
        check(len(w["effects"]) == TICKS, "effect count")
        for a, b in zip(w["actions"], w["effects"], strict=True):
            check(-1 <= b < CHANNELS and (b == -1) == (previous == -1), "unmatched feedback")
            check(r["arm"] == "shuffle" or b == previous, "action feedback drift")
            previous = a
        extra += w["growth"]
        check(w["edges"] == initial + extra and extra <= 2 * (n - 2 * CHANNELS), "growth capacity")
        if r["arm"] in ("frozen", "static"):
            check(w["growth"] == w["restored"] == w["stable"] == 0, "unexpected development")
        if r["arm"] == "frozen":
            check(w["changes"] == w["growth"] == w["limited"] == 0, "learning in frozen arm")
        if r["arm"] == "uncapped":
            check(w["limited"] == 0, "ceiling in uncapped arm")
    check([p["sec"] for p in r["probes"]] == [i * seconds // 4 for i in range(5)], "probe timing")
    check(
        len(r["ports"]) == CHANNELS and all(len(set(g)) == len(g) == 16 for g in r["ports"]),
        "motor wiring",
    )
    all_ports = [i for g in r["ports"] for i in g]
    check(
        len(set(all_ports)) == len(all_ports) and all(0 <= i < n - 2 * CHANNELS for i in all_ports),
        "invalid ports",
    )
    for p in r["probes"]:
        for name in ("visual", "perturbed", "motor", "cut"):
            check(len(p[name]) == CHANNELS, "probe ports")
            for ids in p[name]:
                check(len(set(ids)) == len(ids) and all(0 <= i < n for i in ids), "probe ID set")


def actions(windows):
    return [v for w in windows for v in w["actions"] if v >= 0]


def probe_metrics(r, key, tables):
    ports = list(map(set, r["ports"]))
    half = list(map(set, r["probes"][2]["visual"]))
    raw = []
    observed = []
    visual_ok = []
    cut = []
    commands = [a for w in r["windows"] for a in w["actions"]]
    outcomes = [v for w in r["windows"] for v in w["effects"]]
    completed = [-1, *commands[:-1]]
    second = Counter(completed[len(completed) // 2 :])
    known_visual = []
    for p in r["probes"]:
        stop = p["sec"] * TICKS
        exposures = Counter(completed[:stop])
        changes = Counter(outcomes[:stop])
        matches = Counter(
            a for a, b in zip(completed[:stop], outcomes[:stop], strict=True) if a == b
        )

        full = list(map(set, p["visual"]))
        hidden = list(map(set, p["perturbed"]))
        present = set()
        predicted = set()
        blocked = set()
        for i in range(CHANNELS):
            own, other, ok = visual(hidden[i], full, i)
            _, _, past = visual(hidden[i], half, i)
            target, runner, m = motor(set(p["motor"][i]), ports, i)
            cut_target, cut_runner, c = motor(set(p["cut"][i]), ports, i)
            if ok:
                present.add(i)
            if m:
                predicted.add(i)
            if c:
                blocked.add(i)
            tables["trials.csv.gz"].append(
                dict(
                    key,
                    sec=p["sec"],
                    channel=i,
                    exposures=exposures[i],
                    affected=changes[i],
                    matched=matches[i],
                    full=len(full[i]),
                    partial=len(hidden[i]),
                    similarity=float(own),
                    strongest_other=float(other),
                    visual=ok,
                    half_template=past if p["sec"] >= r["seconds"] // 2 else "",
                    target=target,
                    rival=runner,
                    motor=m,
                    cut_target=cut_target,
                    cut_rival=cut_runner,
                    cut=c,
                )
            )
        counts = dict(
            key,
            sec=p["sec"],
            visual=len(present),
            motor=len(predicted),
            cut=len(blocked),
            silent_visual=sum(not s for s in full),
            silent_partial=sum(not s for s in hidden),
            full_collisions=CHANNELS - len(set(map(frozenset, full))),
            partial_collisions=CHANNELS - len(set(map(frozenset, hidden))),
            known=len(predicted & set(exposures)),
        )
        tables["checkpoints.csv"].append(counts)
        visual_ok.append(present)
        known_visual.append(present & set(changes))
        raw.append(predicted)
        observed.append(predicted & set(exposures))
        cut.append(blocked)
    early = set()
    retained = set()
    later = set()
    strict = set()
    for i in range(CHANNELS):
        # Pre-existing and earlier probe hits count even when their channel was not yet executed.
        flags = [int(i in active) for active in raw]
        first, keep, new = classify(flags)
        exposed = i in observed[2]
        if first and exposed:
            early.add(i)
        if keep and exposed:
            retained.add(i)
        if new and second[i] > 0:
            later.add(i)
        first_hit = next((k for k, g in enumerate(raw) if i in g), None)
        if first_hit in (1, 2) and all(i in g for g in observed[first_hit:]):
            strict.add(i)
    reference_hits = sum(
        visual(set(r["probes"][-1]["perturbed"][i]), half, i)[2] for i in range(CHANNELS)
    )
    return {
        "visual_pre": len(visual_ok[0]),
        "visual_end": len(visual_ok[-1]),
        "visual_pass": int(min(map(len, visual_ok[2:])) >= 4),
        "visual_same": len(set.intersection(*visual_ok[2:])),
        "visual_known": len(known_visual[-1]),
        "visual_known_pass": int(min(map(len, known_visual[2:])) >= 4),
        "effects_matched": sum(matches[i] for i in range(CHANNELS)),
        "visual_transfer": reference_hits,
        "pre": len(raw[0]),
        "end": len(raw[-1]),
        "cut_end": len(cut[-1]),
        "cut_lost": len(raw[-1] - cut[-1]),
        "cut_new": len(cut[-1] - raw[-1]),
        "learned": len(early),
        "retained": len(retained),
        "fresh": len(later),
        "strict": len(strict),
        "motor_pass": int(len(retained) >= 2 and len(later) >= 1),
    }


def session(r, key, tables):
    validate(r)
    windows = r["windows"]
    act = actions(windows)
    for w in windows:
        tables["seconds.csv.gz"].append(
            dict(
                key,
                **(
                    w
                    | {
                        k: "".join("-" if a < 0 else str(a) for a in w[k])
                        for k in ("actions", "effects")
                    }
                ),
            )
        )
    total = sum(w["spikes"] for w in windows)
    nd, div = diversity(act)
    return dict(
        key,
        seconds=r["seconds"],
        n=r["n"],
        state=r["state"],
        spikes=total,
        spikes_per_cell_s=total / (r["n"] * r["seconds"]),
        actions=len(act),
        waits=TICKS * r["seconds"] - len(act),
        distinct_actions=len(set(act)),
        pair_types=nd,
        pair_diversity=float(div),
        changes=sum(w["changes"] for w in windows),
        growth=sum(w["growth"] for w in windows),
        restored=sum(w["restored"] for w in windows),
        limited=sum(w["limited"] for w in windows),
        stable_end=windows[-1]["stable"],
        edges_end=windows[-1]["edges"],
        **stability(windows),
        **probe_metrics(r, key, tables),
    )
