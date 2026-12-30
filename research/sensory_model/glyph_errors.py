"""Show motor errors by actual sign and isolate targets absent from training patterns."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import NOVEL, read

from .glyph_inputs import ALPHABETS
from .selectivity import SIGNS


def signs(x, alphabet, name):
    remap = dict(zip(SIGNS, alphabet, strict=True))
    results = {f"{v}-{c}": Counter() for v in NOVEL for c in alphabet}
    for seed, active in x["assignments"].items():
        by_sign = x["by_sign"][seed][name]
        if set(by_sign) != {f"{v}-{c}" for v in NOVEL for c in SIGNS}:
            raise ValueError("unexpected sign set")
        for key, hits in by_sign.items():
            view, source = key.split("-")
            if type(hits) is not int or not 0 <= hits <= 28:
                raise ValueError("invalid trial total")
            role = "action" if source in active else "silent"
            r = results[f"{view}-{remap[source]}"]
            r[role] += hits
            r[role + "_count"] += 28
    if not all(r["action_count"] == 560 and r["silent_count"] == 420 for r in results.values()):
        raise ValueError("missing assignment")
    return results


def totals(results, remove=()):
    kept = [v for k, v in results.items() if k not in remove]
    score = sum(kept, Counter())
    ratios = [score[r] / score[r + "_count"] for r in ("action", "silent")]
    return {
        "targets": len(kept),
        "movement": ratios[0],
        "silence": ratios[1],
        "balanced": sum(ratios) / 2,
    }


def report(x, images):
    out = {}
    for group in ALPHABETS:
        values = x["groups"][group]
        primary = ("legacy", x["selected"])
        repeated = {
            f"{v}-{k}"
            for key in primary
            for v, k, _, _ in images["means"][key]["repeats"]
            if k in group
        }
        out[group] = {"repeated": sorted(repeated), "by_sign": {}, "new": {}}
        for key in values["means"]:
            rows = signs(values, group, key)
            out[group]["by_sign"][key] = rows
            if abs(totals(rows)["balanced"] - values["means"][key]["balanced"]) > 1e-12:
                raise ValueError("different overall score")
            if key in primary:
                out[group]["new"][key] = totals(rows, repeated)
    return out


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("estimates", type=Path)
    p.add_argument("images", type=Path)
    a = p.parse_args()
    x = read(a.estimates)
    for name, q in report(x, read(a.images)).items():
        print(name, q["repeated"], q["new"])
        for k, r in q["by_sign"][x["selected"]].items():
            if r["action"] != 560 or r["silent"] != 420:
                print(k, r["action"], r["silent"])
