"""Cross the neural thresholds and the location of competition at fixed total capacity."""

from .cohort import run
from .question_memory import CAPS, REVISION, SEEDS, capture, check, report, variant


def setting(kind, bound, gate, lo, hi):
    spec = variant(kind, CAPS[bound])
    cfg = spec["config"]
    cfg["threshold"] = gate
    cfg["regulator"].update(low=lo, high=hi)
    return spec


def designs():
    out = {}
    for kind in ("physical", "separate"):
        for bound in ("incoming", "equal"):
            for name, gate, lo, hi in (
                ("gate", 0.925, 0.26, 0.54),
                ("prediction", 1.08, 0.10, 0.235),
                ("both", 0.925, 0.10, 0.235),
                ("upper", 0.96, 0.10, 0.235),
                ("range", 0.925, 0.08, 0.30),
            ):
                out[f"{kind}-{bound}-{name}"] = setting(kind, bound, gate, lo, hi)
        for bound, g, lo, hi in [("medium", 0.985, 0.15, 0.35), ("large", 1.025, 0.21, 0.45)]:
            out[f"{kind}-{bound}-both"] = setting(kind, bound, g, lo, hi)
    return out


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
