"""Cross the two retinal populations at the same selection and prediction contacts."""

from itertools import product

from .cohort import run
from .dual_pilot import ROUTING
from .question_layout import designs as layouts
from .question_memory import SEEDS, capture, check, report
from .retina import LEVELS

REVISION = "afb639e0e413d54c6b16a54fe16703706aaef665"


def setting(flip, local=False, split=None):
    spec = layouts()["legacy-" + ("flip" if flip else "original")]
    cfg = spec["config"]
    cfg["low"], cfg["high"] = LEVELS["paired"]
    # Reversing both fields and motor assignments leaves every learned
    # motor contact on the same measurement in the local control.
    cfg["dual"] = {"routing": "segregated", "reverse": not local}
    if split is not None:
        mode, rev, cross = split
        cfg["dual"]["questions"] = {"routing": mode, "reverse": rev, "opposite": cross}
        cfg["maintenance"]["caps"]["question"] /= 2
    return spec | {"layout": "dual-reverse" if local else "dual"}


def designs():
    plans = {}
    for flip in (False, True):
        ending = "-flip" if flip else "-original"
        plans["paired" + ending] = setting(flip)
        plans["local" + ending] = setting(flip, local=True)
        for mode, rev, cross in product(ROUTING, (False, True), (False, True)):
            label = mode + ("-b" if rev else "-a") + ("-cross" if cross else "-same")
            plans[label + ending] = setting(flip, split=(mode, rev, cross))
    return plans


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
