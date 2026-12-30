"""Reconstruct local area mixtures, then check wiring and release classes in published graphs."""

from argparse import ArgumentParser
from math import dist, exp
from pathlib import Path
from statistics import mean, median
from struct import pack, unpack

from sensory_organization.trials import digest, read, write

from . import audit_visual_hemispheres as verify
from . import audit_visual_release as release
from .audit_visual_graph import draws, shuffled
from .cohort import batches, records

ROOT = Path(__file__).parent / "results"
RESULT = ROOT / "region-field.json.gz"


def f(x):
    return unpack("<f", pack("<f", x))[0]


def positions(seed):
    rng = draws(seed)
    inhibitory = set(shuffled(range(256), rng)[:51])

    def coord(n):
        jitter = f(f((next(rng) % 10000) * f(0.000002)) - f(0.01))
        return f(f(f((n % 7) * f(0.12)) - f(3 * f(0.12))) + jitter)

    return [(tuple(coord(i // d) for d in (1, 7, 49)), i in inhibitory) for i in range(256)]


def mixture(x):
    extent = f(f(6 * f(0.06)) + f(0.01))
    t = f(min(1.0, max(0.0, (x + extent) / (2 * extent))))
    ds = [(t - c / 3) ** 2 for c in range(4)]
    raw = [exp((min(ds) - d) / (2 * f(0.16) ** 2)) for d in ds]
    return [f(a / sum(raw)) for a in raw]


def measure(z, sites, parts):
    cfg = z["config"]
    if cfg["area_transition_width"] != f(0.16) or cfg["processing_neurons"] != 256:
        raise ValueError("unmatched area field")
    cells = [p for p, i in sites]
    mixes = [mixture(p[0]) for p in cells]
    group = {c - 768: g for g, m in enumerate(parts) for c in m}
    short = set()
    lengths = []
    between = 0
    close = 1
    for i, src, dst, _, negative, _ in z["graph"]["edges"]:
        if src < 768 or dst >= 1024:
            continue
        a, b = src - 768, dst - 768
        if sites[a][1] != negative:
            raise ValueError("different source polarity")
        lengths.append(dist(cells[a], cells[b]))
        score = f(mixes[a][1] * mixes[b][2])
        if not negative and cfg["architecture"] == "Hippocampal":
            close = min(close, abs(score - f(0.15)))
            if score >= f(0.15):
                short.add(i)
                between += group[a] != group[b]
    if len(lengths) != 1024 or len(group) != 256:
        raise ValueError("incomplete graph")
    spread = max(
        abs(mean(mixes[c - 768][j] for c in part) - mean(w[j] for w in mixes))
        for part in parts
        for j in range(4)
    )
    return {
        "distance": mean(lengths),
        "far": sum(d > 0.250001 for d in lengths),
        "deviation": spread,
        "release": len(short),
        "between": between,
        "margin": close,
    }, short


def controls():
    checked = 0
    for seed, rows in batches(records(ROOT / "visual-growth.jsonl.xz")):
        sites = positions(seed)
        if rows[0]["description"]["name"] != "native" or sites != [
            (tuple(v["position"]), v["inhibitory"]) for v in rows[0]["records"]["initial"]["cells"]
        ]:
            raise ValueError("geometry differs from the original VGA archive")
        checked += len(sites)
    if checked != 6144:
        raise ValueError("incomplete position controls")
    count = 0
    for a, b in zip(
        records(release.PARENT), records(ROOT / "visual-release.jsonl.xz"), strict=True
    ):
        info = a["description"]
        v = a["records"]["response"]
        panel = b["records"]["panels"]["frozen"]
        if (
            info["seed"] != b["description"]["seed"]
            or info["name"] != b["description"]["name"]
            or b["records"]["parent"] != digest(v)
        ):
            raise ValueError("different release controls")
        _, ids = measure(v, positions(info["seed"]), [list(range(768, 1024))])
        actual, _ = release.profiles(panel, v["graph"], info["name"])
        if set(actual) != ids:
            raise ValueError("mismatch in native release flags")
        count += len(ids)
    if count != 3744:
        raise ValueError("incomplete release controls")
    return {"positions": checked, "release_contacts": count}


def evaluate():
    control = controls()
    starts = {}
    groups = batches(records(ROOT / "visual-hemispheres.jsonl.xz"))
    for s, (seed, rows) in zip(verify.SEEDS, groups, strict=True):
        if s != seed:
            raise ValueError("wrong start")
        sites = positions(seed)
        sample = starts[str(seed)] = {}
        native = {}
        names = [(p, k) for p in ("cortical", "hippocampal") for k in verify.LAYOUTS]
        for (profile, k), r in zip(names, rows, strict=True):
            z = r["records"]["response"]
            name = profile + "_" + k
            layout = verify.LAYOUTS[k]
            if (
                r["description"]["name"] != name
                or z["seed"] != seed
                or z["architecture"] != profile.capitalize()
                or r["records"]["request"] != digest(verify.job(seed, profile, layout))
            ):
                raise ValueError("unmatched wiring or profile")
            verify.validate(z, layout, native.setdefault(profile, z))
            values, _ = measure(z, sites, z["interference"]["parts"])
            sample[name] = values
    return {"controls": control, "starts": starts}


def summary(starts):
    for k in sorted(next(iter(starts.values()))):
        v = [s[k] for s in starts.values()]
        print(
            k,
            *(
                f"{median(x[q] for x in v):.4f}"
                for q in ["distance", "far", "deviation", "release", "between"]
            ),
        )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    data = evaluate()
    if args.record:
        write(RESULT, data)
    elif data != read(RESULT):
        raise ValueError("different field measurements")
    summary(data["starts"])
