"""Reset local release pools on both sides of the regular model comparison."""

from collections import Counter
from pathlib import Path

from sensory_organization.trials import digest

from . import visual_placement as base
from .cohort import records, run

REVISION = "a4d360d06dd196821d8c85805e7ebabc0f32408a"
SEEDS = base.SEEDS
ARCHIVE = Path(__file__).parent / "results/visual-placement.jsonl.xz"
ROUTES = {
    "frozen": ("frozen", "reference"),
    "retained": ("learned", "reference"),
    "reset": ("learned", "reset_all"),
}
METRICS = ("core", "motor", "keys")


def designs():
    return {k: v | {"reset_release": True} for k, v in base.designs().items()}


def split(response):
    """Separate the three extra observations from the unchanged parent experiment."""
    original = response.copy()
    for arm in base.EXPERIENCES:
        group = response[arm]
        original[arm] = {k: v for k, v in group.items() if k != "fresh"}
        if set(group["fresh"]) != {p for x, p in ROUTES.values() if x == arm}:
            raise ValueError("unmatched release intervention")
    panels = {k: response[a]["fresh"][p] for k, (a, p) in ROUTES.items()}
    return original, panels


def check(seed, spec, record):
    if (
        record["request"] != digest(base.request(seed, spec))
        or set(record["panels"]) != set(ROUTES)
        or not spec["reset_release"]
    ):
        raise ValueError("different release condition")
    for d in record["panels"].values():
        report = d["report"]
        entries = report["contacts"]
        if (
            len(d["rest"]) != 98
            or len(d["weights"]) != 4936
            or any(len(d[i]) != 49 for i in base.DELAYS)
            or bool(entries) != (spec["architecture"] == "Hippocampal")
            or len({v[0] for v in entries}) != len(entries)
            or report["changed"] != sum(a != b for _, _, (a, b) in entries)
            or any(fresh != [1065353216, cfg[0], None] for _, cfg, (_, fresh) in entries)
        ):
            raise ValueError("incomplete or incorrect release reset")


def capture(binary, seed, spec):
    full = base.capture(binary, seed, spec)
    original, panels = split(full["response"])
    row = {"request": full["request"], "parent": digest(original), "panels": panels}
    check(seed, spec, row)
    return row


def transitions(prior, fresh, reference, control):
    """Divergence vs the matched frozen history before and after the bilateral change."""
    counts = Counter()
    for a, b, c, d in zip(prior[:48], fresh[:48], reference[:48], control[:48], strict=True):
        for metric in METRICS:
            old = sorted(a[metric]) != sorted(c[metric])
            new = sorted(b[metric]) != sorted(d[metric])
            counts[metric + "_removed"] += old and not new
            counts[metric + "_added"] += new and not old
            counts[metric + "_remaining"] += old and new
    return counts


def outcomes(z, panels):
    original = {k: z[a]["plans"][p] for k, (a, p) in ROUTES.items()}
    for name, p in panels.items():
        if p["weights"] != original[name]["weights"] or p["rest"] != [[0, 0]] * 98:
            raise ValueError("weights changed or activity during the pause")
        if not p["report"]["contacts"] and any(p[k] != original[name][k] for k in base.DELAYS):
            raise ValueError("empty intervention changed responses")
    logs = {name: d["report"]["contacts"] for name, d in panels.items()}
    if logs["retained"] != logs["reset"]:
        raise ValueError("weight reset also changed release state")
    if [v[:2] for v in logs["retained"]] != [v[:2] for v in logs["frozen"]]:
        raise ValueError("different short-term profiles")
    out = {
        "contacts": {
            "profiles": len(logs["retained"]),
            "learned": panels["retained"]["report"]["changed"],
            "frozen": panels["frozen"]["report"]["changed"],
            "different": sum(a != b for a, b in zip(logs["retained"], logs["frozen"], strict=True)),
        }
    }
    for t, ms in zip(base.DELAYS, (100, 1000, 5000), strict=True):
        observed = original["frozen"][t]
        control = panels["frozen"][t]
        for name, d in panels.items():
            prior = original[name][t]
            fresh = d[t]
            out[f"single_{name}_{ms}"] = base.compare(prior, fresh)
            if name != "frozen":
                out[f"prior_{name}_{ms}"] = base.compare(prior, observed)
                out[f"fresh_{name}_{ms}"] = base.compare(fresh, control)
                out[f"paired_{name}_{ms}"] = transitions(prior, fresh, observed, control)
    return out


def decision(starts):
    all_hip = [v["hippocampal"] for v in starts.values()]
    before = [v["prior_reset_100"]["core"] for v in all_hip]
    after = [v["fresh_reset_100"]["core"] for v in all_hip]
    wins = sum(a > b for a, b in zip(before, after, strict=True))
    if sum(before) != 219:
        raise ValueError("missing original differences")
    return {
        "before": sum(before),
        "after": sum(after),
        "wins": wins,
        "passed": 2 * sum(after) <= sum(before) and wins >= 16,
    }


def report(rows):
    starts = {}
    totals = {}
    for extra, previous in zip(rows, records(ARCHIVE), strict=True):
        info = extra["description"]
        n, k = str(info["seed"]), info["name"]
        data = extra["records"]
        original = previous["records"]["response"]
        if (
            data["parent"] != digest(original)
            or str(original["seed"]) != n
            or original["architecture"] != base.PROFILE[k]
            or k in starts.get(n, {})
        ):
            raise ValueError("different parent observation")
        result = outcomes(original, data["panels"])
        starts.setdefault(n, {})[k] = result
        for field, values in result.items():
            totals.setdefault(k, {}).setdefault(field, Counter()).update(values)
    if list(starts) != list(map(str, SEEDS)) or any(
        set(g) != set(base.PROFILE) for g in starts.values()
    ):
        raise ValueError("unexpected sample")
    return {"starts": starts, "means": totals, "decision": decision(starts)}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
