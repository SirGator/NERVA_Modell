"""Use native archived electrodes for every image and reconstruct the two visual rules."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_glyph_roles import banks
from .audit_question_confirmation import check
from .audit_question_memory import SEEDS, outcome, reference
from .audit_retinal_roles import measurements
from .cohort import records

ROOT = Path(__file__).parent / "results"


def audit(rows, x, retina, glyphs, *, conditions=None, seeds=SEEDS):
    old = measurements(retina)
    new = banks(glyphs)
    arms = old if conditions is None else conditions
    targets = {k + "-" + d for k, d in product(arms, ("original", "flip"))}
    if set(x["means"]) != targets or set(x["starts"]) != set(map(str, seeds)):
        raise ValueError("unexpected visual panel")
    needed = set(product(seeds, targets))
    totals = Counter()
    for r in rows:
        meta = r["description"]
        n, k = meta["seed"], meta["name"]
        needed.remove((n, k))
        key, order = k.split("-")
        spec = meta["spec"]
        check("physical", True, 166.4, "selected", spec)
        if conditions is not None:
            if spec["config"].get("slow") != conditions[key]:
                raise ValueError("unexpected regional learning rate")
            key = "legacy"
        if spec["layout"] != key or spec["flip"] != (order == "flip"):
            raise ValueError("different electrode measurement")
        book = new["adklotv", key]
        if order == "flip":
            book = {(v, {"w": "g", "g": "w"}.get(c, c)): value for (v, c), value in book.items()}
        outputs = [i["response"] for i in r["records"]]
        for z in outputs:
            if z["seed"] != n or not same_config(z["timed_visual"], spec["config"]):
                raise ValueError("different learned circuit")
        result = reference(outputs, n, "physical", book, totals, first=old[key])
        if result != x["starts"][str(n)][k]:
            raise ValueError("different paired answers")
    if needed:
        raise ValueError("missing trials")
    for k in targets:
        a = [outcome(x["starts"][str(n)][k]) for n in seeds]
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
