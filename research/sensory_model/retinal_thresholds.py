"""Open calibration using the same motor threshold grid for every retinal layout."""

from argparse import ArgumentParser
from pathlib import Path
from statistics import mean

import numpy as np

from sensory_organization.audit_temporal import observed
from sensory_organization.temporal_replay import wiring
from sensory_organization.trials import read, targets, write
from sensory_organization.visual_routes import routes

from .cohort import records
from .retinal_roles import SEEDS
from .selectivity import panel
from .spatial import LAYOUTS

LEVELS = tuple(range(175, 326, 5))


def stimulus(output):
    def code(start):
        rows = [(observed(t).get(7901, 0) >> start) % (1 << 128) for t in output["tests"][:-1]]
        return np.array([[(v >> i) & 1 for i in range(128)] for v in rows], dtype=float)

    decay = wiring(output["seed"], 675)[0][480:608, 608:640]
    weights = np.array(output["weights"][1]).reshape(32, 128).T
    synapses = weights * decay
    if dual := output["timed_visual"].get("dual"):
        select = np.array(routes(output["seed"], dual))
        current = code(480) @ (synapses * ~select) + code(1059) @ (synapses * select)
    else:
        current = code(480) @ synapses
    return current.reshape(-1, 4, 8)


def choices(voltage, low):
    counts = (voltage >= np.linspace(low / 1000, (low + 145) / 1000, 8)).sum(axis=-1)
    best = counts.max(axis=1)
    port = counts.argmax(axis=1)
    port[(counts == best[:, None]).sum(axis=1) != 1] = -1
    port[best == 0] = -2
    return port


def evaluate(row, group):
    d = row["description"]
    ports = dict(zip(group, targets(d["seed"], 0), strict=True))
    expected = np.array(
        [
            ports.get(items[q ^ w], -2) if items[q ^ w] != "-" else -3
            for w in (0, 1)
            for _, items, q in panel()
        ]
    )
    vol = np.vstack([stimulus(v["response"]) for v in row["records"]])
    result = {}
    for low in LEVELS:
        prediction = choices(vol, low)
        ok = expected == prediction
        familiar = float(ok[expected >= 0].mean())
        novel = float(ok[expected == -2].mean())
        result[str(low)] = {
            "familiar": familiar,
            "novel": novel,
            "balanced": (familiar + novel) / 2,
        }
    return result


def estimate(rows, reference, *, layouts=LAYOUTS, seeds=SEEDS, anchor="225"):
    samples = {k: {} for k in layouts}
    for row in rows:
        meta = row["description"]
        n, k = str(meta["seed"]), meta["name"]
        if n in samples[k]:
            raise ValueError("duplicate calibration history")
        samples[k][n] = values = evaluate(row, reference["assignments"][n])
        if any(
            abs(x - reference["starts"][n][k][key]) > 1e-12 for key, x in values[anchor].items()
        ):
            raise ValueError("measurement at the recorded thresholds differs")
    curves = {}
    best = {}
    for k, data in samples.items():
        if list(data) != list(map(str, seeds)):
            raise ValueError("incomplete calibration")
        curve = {
            str(low): {
                h: mean(v[str(low)][h] for v in data.values())
                for h in ("balanced", "novel", "familiar")
            }
            for low in LEVELS
        }
        # Preserve the more permissive threshold when the totals are tied.
        top = max(LEVELS, key=lambda n: round(curve[str(n)]["balanced"], 12))
        curves[k] = curve
        best[k] = {"low": top / 1000, "high": (top + 145) / 1000, **curve[str(top)]}
    return {"selected": best, "means": curves, "starts": samples}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--dual-pilot",
        action="store_true",
        help="use the seven paired starts and twelve two-field projections",
    )
    a = p.parse_args()
    if a.dual_pilot:
        from . import dual_pilot

        x = estimate(
            records(a.archive),
            read(a.estimates),
            layouts=dual_pilot.designs(),
            seeds=dual_pilot.SEEDS,
        )
    else:
        x = estimate(records(a.archive), read(a.estimates))
    print(x["selected"])
    write(a.output, x)
