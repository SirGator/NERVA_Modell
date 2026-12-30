"""Identify both visual populations independently and replay routed synapses and answers."""

from argparse import ArgumentParser
from collections import Counter
from functools import partial
from itertools import product
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_dual_pilot import ROUTES, combined
from .audit_glyph_roles import banks
from .audit_question_confirmation import check
from .audit_question_layout import ROOT
from .audit_question_memory import SEEDS, outcome, reference
from .audit_question_spacing import practice
from .audit_retinal_roles import measurements
from .cohort import records


def conditions():
    settings = {"paired": None, "local": None}
    for path, source, pred in product(ROUTES, "ab", ("same", "cross")):
        settings[f"{path}-{source}-{pred}"] = {
            "routing": path,
            "reverse": source == "b",
            "opposite": pred == "cross",
        }
    return {f"{k}-{order}": v for k, v in settings.items() for order in ("original", "flip")}


def check_design(name, spec, question):
    check("physical", True, 166.4, "selected", spec)
    local = name.startswith("local-")
    route = {"routing": "segregated", "reverse": not local}
    if question is not None:
        route["questions"] = question
    cfg = spec["config"]
    if (
        cfg["dual"] != route
        or (cfg["low"], cfg["high"]) != (0.26, 0.405)
        or spec["layout"] != ("dual-reverse" if local else "dual")
        or spec["flip"] != name.endswith("-flip")
        or any(k in cfg for k in ("slow", "clock"))
    ):
        raise ValueError("different source, motor threshold or projection")
    return route


def verify_entry(row, expected, old, new, totals, condition):
    d = row["description"]
    name, n, spec = d["name"], d["seed"], d["spec"]
    dual = check_design(name, spec, condition)
    names = ("paired", "legacy") if dual["reverse"] else ("legacy", "paired")
    first = combined(*(old[k] for k in names))
    second = combined(*(new["adklotv", k] for k in names))
    if name.endswith("-flip"):
        second = {(v, {"w": "g", "g": "w"}.get(c, c)): b for (v, c), b in second.items()}
    results = [m["response"] for m in row["records"]]
    if len(results) != 2 or any(
        z["seed"] != n or not same_config(z["timed_visual"], spec["config"]) for z in results
    ):
        raise ValueError("different network")
    observed = reference(
        results,
        n,
        "physical",
        second,
        totals,
        first=first,
        dual=dual,
        practice=partial(practice, "short", paired=True),
    )
    if observed != expected:
        raise ValueError("different outcomes with two fields")


def audit(rows, x, retina, glyphs):
    old, new = measurements(retina), banks(glyphs)
    plans = conditions()
    if (
        set(x["means"]) != set(plans)
        or set(x["starts"]) != set(map(str, SEEDS))
        or any(set(block) != set(plans) for block in x["starts"].values())
    ):
        raise ValueError("incomplete study")
    needed = set(product(SEEDS, plans))
    totals = Counter()
    for r in rows:
        meta = r["description"]
        n, k = meta["seed"], meta["name"]
        needed.remove((n, k))
        verify_entry(r, x["starts"][str(n)][k], old, new, totals, plans[k])
    if needed:
        raise ValueError("missing treatments")
    for k in plans:
        a = [outcome(x["starts"][str(n)][k]) for n in SEEDS]
        assert_equal(x["means"][k], {m: mean(v[m] for v in a) for m in a[0]})
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--retina", type=Path, default=ROOT / "retinal-field.jsonl.xz")
    p.add_argument("--glyphs", type=Path, default=ROOT / "glyph-field.jsonl.xz")
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.retina), records(a.glyphs)))
