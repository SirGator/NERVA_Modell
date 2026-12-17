"""Describe input support and brake recruitment in same-state appearance probes."""

import json
from collections import Counter, defaultdict
from statistics import median

from baby0.vm import require
from neural_scaling import runner

from . import study


# The versioned motor host reports tonic-relative IDs. Its first 8×8×6 cells
# receive receptor pulses. Higher IDs in this reply are local delay combinations.
DIRECT_CELLS = 8 * 8 * 6


def groups(spikes):
    direct = {cell for cell in spikes if cell < DIRECT_CELLS}
    combined = {cell for cell in spikes if cell >= DIRECT_CELLS}
    return {"direct": direct, "coincidence": combined, "all": direct | combined}


def overlap(left, right):
    union = left | right
    return len(left & right) / len(union) if union else 1.0


def investigate(histories, maps):
    signatures = {}
    brake_changes = defaultdict(Counter)
    for run in histories:
        after = run["after"]
        for variant in study.APPEARANCES[1:]:
            for original, changed in maps[variant].items():
                reference, variant_reply = after[original], after[changed]
                pair = (groups(reference["features"]), groups(variant_reply["features"]))
                require(signatures.setdefault((variant, original), pair) == pair,
                        "appearance supports differ between arms or initializations")
                key = (variant, run["arm"])
                reference_brakes = sum(event > 0 for event in reference["brakes"])
                variant_brakes = sum(event > 0 for event in variant_reply["brakes"])
                counts = brake_changes[key]
                counts["paired_probes"] += 1
                counts["more_active_motor_brakes"] += variant_brakes > reference_brakes
    reports = {}
    for variant in study.APPEARANCES[1:]:
        pairs = [value for (view, _), value in signatures.items() if view == variant]
        require(len(pairs) == 21, "missing physical probe correspondence")
        reports[variant] = {
            "same_feature_patterns_across_native_arms": True,
            "paired_physical_views": len(pairs),
            "median_jaccard": {name: median(overlap(left[name], right[name]) for left, right in pairs)
                               for name in ("direct", "coincidence", "all")},
            "brake_changes": {arm: counts for (view, arm), counts in brake_changes.items() if view == variant},
        }
    return reports


def main():
    _, maps, _ = study.fixtures()
    bundle = runner.load(study.ARCHIVE)
    print(json.dumps(investigate(bundle["histories"], maps), sort_keys=True))


if __name__ == "__main__":
    main()
