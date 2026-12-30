"""Identify both visual schedules from the archive and check retention at the same case indices."""

import random
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import mean

from sensory_organization.audit_draw import Draw
from sensory_organization.audit_temporal import assert_equal, classroom, panel, pictures
from sensory_organization.temporal import same_config
from sensory_organization.trials import read
from sensory_organization.visual_routes import questions

from .audit_glyph_roles import banks
from .audit_reacquisition import score
from .budget_replay import verify_series
from .cohort import records

VIEWS = ("base", "zoom", "font", "zoom2", "joint", "bold")
NEW = "adklotv"
NAMES = ("same", "physical", "permuted", "separate")
CAPS = {"incoming": None, "equal": 0.51875, "medium": 0.85, "large": 1.3, "open": 64.0}
SEEDS = range(31300, 31303)


def supports(seed, kind, bank, *, original=None, paired=False):
    if original is None:
        original = pictures()
    if paired and kind != "physical":
        raise ValueError("the dual comparison uses physical inputs")
    width = 256 if paired else 128

    def active(x):
        return {i for v in VIEWS[:3] for q in "wg" for i in range(width) if (x[v, q] >> i) & 1}

    first = active(original)
    chosen = original if kind == "same" else bank
    second = active(chosen)
    indices = list(range(width))
    if kind in ("permuted", "separate"):
        Draw(seed ^ 0x56A1420B).shuffle(indices)
    if kind == "separate":
        vacant = [i for i in indices if i not in first]
        order = [i for i in indices if i in first]
        inputs = sorted(second) + sorted(set(range(128)) - second)
        mapping = dict(zip(inputs, vacant + order, strict=True))
    else:
        mapping = dict(enumerate(indices))

    def translate(bits):
        return sum(1 << j for i, j in mapping.items() if bits & (1 << i))

    keys = {original[v, q]: translate(chosen[v, q]) for v in VIEWS for q in "wg"}
    return keys, first, {mapping[i] for i in second}


def check_design(name, spec, scale):
    kind, bound, *tag = name.split("-")
    if kind != spec["second"] or kind not in NAMES or spec["program"] != "SSNNNN":
        raise ValueError("unapproved sequence")
    cfg = spec["config"]
    limit = CAPS[bound]
    caps = {"gate": 1.075, "prediction": 1.0} if limit is None else {"question": limit}
    if cfg["maintenance"] != {"every": 1, "caps": caps | {"motor": 0.5}}:
        raise ValueError("changed contact limits")
    if not scale:
        required = (1.08, 0.26, 0.54)
        if tag:
            raise ValueError("unexpected threshold")
    elif bound in ("medium", "large"):
        if tag != ["both"]:
            raise ValueError("unexpected compensation")
        required = (0.985, 0.15, 0.35) if bound == "medium" else (1.025, 0.21, 0.45)
    else:
        required = {
            "gate": (0.925, 0.26, 0.54),
            "prediction": (1.08, 0.10, 0.235),
            "both": (0.925, 0.10, 0.235),
            "upper": (0.96, 0.10, 0.235),
            "range": (0.925, 0.08, 0.30),
        }[tag[0]]
    pred = cfg["regulator"]
    if (cfg["threshold"], pred["low"], pred["high"]) != required:
        raise ValueError("changed activation threshold")


def reference(
    outputs,
    seed,
    kind,
    bank,
    totals,
    *,
    first=None,
    retrieval=None,
    opposite=False,
    practice=None,
    dual=None,
    shifts=None,
):
    keys, old, new = supports(seed, kind, bank, original=first, paired=dual is not None)
    paths = questions(seed, dual)
    primary = list(panel(seed, True, book=first))
    other = [((keys[v[0]], v[1], v[2]), pair, q) for v, pair, q in primary]
    ports = list(range(4))
    random.Random(f"ports/{seed}").shuffle(ports)
    if practice is None:
        end = 288
        for start, stop, seq, stim in (
            (0, 96, "NN" if opposite else "SS", primary),
            (96, 288, "NNNN", other),
        ):
            phase = [{"training": r["training"][start:stop]} for r in outputs]
            classroom(seq, stim, dict(zip("imcx", ports, strict=True)), phase)
    else:
        end = practice(seed, outputs, primary, other, dict(zip("imcx", ports, strict=True)))
    states = []
    diffs = Counter({"gate": 0, "prediction": 0})
    for r in outputs:
        if len(r["training"]) != end or [q["step"] for q in r["trajectory"]] != [96, 192]:
            raise ValueError("missing time point")
        totals.update(
            verify_series(r, retrieval=retrieval, shifts=list(shifts.values()) if shifts else None)
        )
        states.append([*r["trajectory"], r, *r.get("threshold_probes", [])])
        for m, j in (("gate", 0), ("prediction", 2)):
            for i in old - new:
                orig = r["trajectory"][0]["weights"][j][i % 128 :: 128]
                last = r["weights"][j][i % 128 :: 128]
                from_other = paths[j // 2][i % 128] if paths else (False,) * 32
                diffs[m] += sum(
                    a != b
                    for a, b, secondary in zip(orig, last, from_other, strict=True)
                    if secondary == (i >= 128)
                )
    grid = {}
    for t, *readings in zip(("96", "192", str(end), *(shifts or {})), *states, strict=True):
        if len(readings) != 2 or any(len(m["tests"]) != 313 for m in readings):
            raise ValueError("unbalanced task count")
        views = {}
        for k, probe, panels, off in (
            ("first", primary, readings[::-1] if opposite else readings, 0),
            ("second", other, readings[::-1], 156),
        ):
            trials = [{"tests": m["tests"][off : off + 156] + m["tests"][-1:]} for m in panels]
            views[k] = score(seed, probe, trials, paired=dual is not None)
        grid[t] = views
    return {
        "masks": grid,
        "overlap": len(old & new),
        "old": len(old),
        "new": len(new),
        "changed": dict(diffs),
    }


def outcome(r):
    a, e, f = r["masks"]["96"], r["masks"]["192"], r["masks"][max(r["masks"], key=int)]

    def hit(sample, key):
        return sample[key]["correct"].bit_count()

    common = {}
    for field in ("correct", "internal", "transfer"):
        common[field] = sum(
            all(s[k][field] & (1 << j) for s, k in [(a, "first"), (f, "first"), (f, "second")])
            for j in range(9 if field == "transfer" else 18)
        )
    return {
        "initial": hit(a, "first"),
        "early_a": hit(e, "first"),
        "early_b": hit(e, "second"),
        "first": hit(f, "first"),
        "second": hit(f, "second"),
        "kept": (a["first"]["correct"] & f["first"]["correct"]).bit_count(),
        "joint": common["correct"],
        "joint_internal": common["internal"],
        "joint_transfer": common["transfer"],
        "overlap": r["overlap"],
        "changed": sum(r["changed"].values()),
    }


def treatments(scale):
    if not scale:
        return {f"{a}-{b}" for a in NAMES for b in CAPS}
    return {
        f"{a}-{b}-{k}"
        for a in ("physical", "separate")
        for b in ("incoming", "equal", "medium", "large")
        for k in ("both", "gate", "prediction", "upper", "range")
        if b in ("incoming", "equal") or k == "both"
    }


def audit(rows, x, raster, scale=False, *, seeds=SEEDS, confirm=None, interventions=None):
    totals = Counter()
    targets = treatments(scale) if confirm is None else set(confirm)
    if set(x["means"]) != targets or set(x["starts"]) != set(map(str, seeds)):
        raise ValueError("incorrect panel")
    needed = {(n, k) for k in targets for n in seeds}
    signals = banks(raster)[NEW, "legacy"]
    for row in rows:
        meta = row["description"]
        n, k = meta["seed"], meta["name"]
        needed.remove((n, k))
        spec = meta["spec"]
        if confirm is None:
            check_design(k, spec, scale)
        else:
            confirm[k](spec)
        outputs = [q["response"] for q in row["records"]]
        for z in outputs:
            if z["seed"] != n or not same_config(z["timed_visual"], spec["config"]):
                raise ValueError("wrong network")
        mode = None if interventions is None else interventions[k]
        if (
            reference(outputs, n, spec["second"], signals, totals, retrieval=mode)
            != x["starts"][str(n)][k]
        ):
            raise ValueError("mismatch in paired transfer masks")
    if needed:
        raise ValueError("missing network")
    for k in targets:
        data = [outcome(x["starts"][str(n)][k]) for n in seeds]
        assert_equal(x["means"][k], {m: mean(v[m] for v in data) for m in data[0]})
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--scale", action="store_true")
    p.add_argument(
        "--signals", type=Path, default=Path(__file__).parent / "results/glyph-field.jsonl.xz"
    )
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.signals), a.scale))
