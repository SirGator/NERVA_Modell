"""Prespecified paired validation, with independent glyph-pair sets."""

from itertools import product

from neural_scaling import runner as lab

from .study import HERE, parser, stage

PRIMARY = ("nested", "field", "slow", "combined")
STATIC = ("static", "static_slow")


def design(cfg):
    variants = [(v, arm, 2) for v, arm in product(PRIMARY, ("varied", "frozen", "repeat"))]
    variants.extend((v, arm, 2) for v, arm in product(STATIC, ("varied", "frozen")))
    variants.extend(
        (v, "varied", 2)
        for v in ("tiled", "lower", "gain", "relay", "relay_combined", "chain", "flat")
    )
    variants.extend(
        (v, "varied", dose) for v, dose in product(("nested", "field", "combined"), (1, 3))
    )
    for series, start, views in (("one", 84011, (83, 84)), ("two", 84021, (85, 86))):
        for seed, family, (model, arm, dose) in product(range(start, start + 8), views, variants):
            geometry = {
                "relay": "relay",
                "relay_combined": "relay",
                "chain": "chain",
                "flat": "flat",
            }.get(model, "feedback")
            active = model in ("field", "combined", "relay_combined", "chain", "flat")
            slow = model in ("slow", "combined", "relay_combined", "static_slow")
            field = {
                "nested": model != "tiled",
                "gain": cfg["gain"] if active or model == "gain" else 0.0,
                "lower": cfg["lower"] if active or model == "lower" or model in STATIC else 0.0,
                "offset": cfg["offsets"][int(slow)] if model in STATIC else 0.0,
                "slow": slow,
            }
            yield {
                "id": f"{seed}-{family}-{model}-{arm}-{dose}",
                "series": series,
                "seed": seed,
                "family": family,
                "model": model,
                "arm": arm,
                "dose": dose,
                "layout": geometry,
                "field": field,
            }


def run(folder, calibration, workers):
    cfg = lab.load(calibration)["choice"]
    stage(folder, list(design(cfg)), workers, [HERE / "main.py", HERE / "PLAN.md"])


if __name__ == "__main__":
    args = parser()
    run(args.folder, args.output, args.workers)
