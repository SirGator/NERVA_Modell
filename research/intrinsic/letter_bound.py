"""H111. Ideal binary detection of one H109 letter against its own background.

python3 -B -m intrinsic.letter_bound H105 OUTPUT.json
Equal priors, known pair of stationary rate vectors, one unknown realization
of independent Poisson channels. These are pre-refractory analytical bounds.
No shared random phase, paired streams, trial simulation or trained classifier.
"""
import argparse
import json
import math
import os
from pathlib import Path

import numpy as np

from . import letter_optics as optics
from .audit import require

TIMES = (optics.SECONDS, 1, 2, 5, 10)


def bounds(squared, absolute, seconds):
    """Total variation bounds from affinity and a common Poisson submass."""
    affinity = math.exp(-seconds*squared/2)
    cs = math.sqrt(-math.expm1(-seconds*squared))
    common = -math.expm1(-seconds*absolute)
    return dict(seconds=seconds, affinity=affinity, tv_cs=cs, tv_common=common,
                success_upper=(1+min(cs, common))/2)


def count_check(rates, background):
    """Independent numerical cross-check for the 320 ms count experiment.

    On a finite count box, summing positive probability differences gives a
    lower bound on TV. One minus the overlapping mass gives an upper bound.
    Both values are numerical approximations, without directed rounding.
    """
    def product(hz):
        joint = np.ones(1)
        for rate in hz:
            mu = float(rate)*optics.SECONDS
            prob = [math.exp(-mu)]
            for k in range(1, 49):
                prob.append(prob[-1]*mu/k)
            joint = np.multiply.outer(joint, prob).ravel()
        return joint

    require(len(rates) <= 3, "unexpected support for H109")
    p, q = product(rates), product(background)
    lo = float(np.maximum(p-q, 0).sum())
    hi = 1-float(np.minimum(p, q).sum())
    require(abs(hi-lo) < 1e-11, "count box too small")
    return dict(lower=(1+lo)/2, upper=(1+hi)/2)


def contrast(visible, covered, scale):
    a, b = visible*scale, covered*scale
    require(np.all(a > b) and np.all(b >= 0), "expected positive increments on affected channels")
    absolute = math.fsum(a-b)
    # Same as (sqrt(a)-sqrt(b))² without subtraction of nearby square roots.
    squared = math.fsum(((a-b)/(np.sqrt(a)+np.sqrt(b)))**2)
    limits = [bounds(squared, absolute, t) for t in TIMES]
    check = count_check(a, b)
    require(check["lower"] <= limits[0]["success_upper"]+1e-12, "invalid analytical ceiling")
    return dict(visible_hz=a.tolist(), covered_hz=b.tolist(), delta_hz=absolute, square_root_sum=squared,
                fraction=squared/absolute, extra_events=optics.SECONDS*absolute,
                background_events=optics.SECONDS*math.fsum(b), limits=limits, counts_320ms=check)


def run(root):
    source = optics.run(root)
    result = dict(journal=source["journal"], reference=source["reference"], grids=source["grids"],
                  observations=len(source["samples"]), letters={})
    for key, item in source["letters"].items():
        sensor, _, slot = item["identity"]
        frame = np.frombuffer(optics.audit.pixels(root/"train", sensor), np.uint8).reshape(800, 1280, 3)
        x, y, w, h = item["rect"]
        require(x == 381+10*(slot-1) and (y, w, h) == (264, 10, 19), "letter rectangle")
        masked = frame.copy()
        masked[y:y+h, x:x+w] = 0
        grids = result["letters"][key] = {}
        for n, record in item["grids"].items():
            a, b = optics.rates(frame, n), optics.rates(masked, n)
            active = np.flatnonzero(a != b)
            require(active.tolist() == record["channels"] and
                    (a-b)[active].tolist() == record["delta_hz"], "H109 support mismatch")
            grids[n] = dict(channels=active.tolist())
            for name, scale in (("native", 1.), ("budget", source["grids"][n]["scale"])):
                data = contrast(a[active], b[active], scale)
                require(math.isclose(data["extra_events"], record[name]["difference"], rel_tol=1e-12),
                        "H109 total rate mismatch")
                grids[n][name] = data
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    os.umask(0o077)
    require(not args.output.resolve().is_relative_to(args.archive.resolve()), "preserve archive")
    report = run(args.archive)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
