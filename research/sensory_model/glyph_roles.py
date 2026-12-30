"""Evaluate the frozen retinal calibration on two disjoint sets of seven new signs."""

from functools import cache
from itertools import islice
from pathlib import Path

from sensory_organization.temporal import simulate
from sensory_organization.trials import digest, read

from .cohort import run
from .glyph_field import REVISION, electrodes
from .glyph_inputs import ALPHABETS, CHECKSUM
from .retinal_roles import summary
from .selectivity import check as verify
from .selectivity import mode, request
from .spatial import LAYOUTS

STARTS = (31200, 31240)
SEEDS = [n for first in STARTS for n in range(first, first + 35)]
CALIBRATION = Path(__file__).parent / "results" / "retinal-roles-thresholds.json.gz"


@cache
def calibration():
    items = read(CALIBRATION)["selected"]
    if set(items) != set(LAYOUTS):
        raise ValueError("incomplete calibration")
    return items


def winner():
    return max(LAYOUTS[1:], key=lambda k: round(calibration()[k]["balanced"], 12))


def designs():
    selected = calibration()
    return {
        k: mode(selected[k]["low"], selected[k]["high"])
        | {"retina": k, "images": CHECKSUM, "calibration": digest(selected)}
        for k in LAYOUTS
    }


def lesson(seed, spec):
    for first, group in zip(STARTS, ALPHABETS, strict=True):
        if first <= seed < first + 35:
            return spec | {"rotation": first, "group": group}
    raise ValueError("unscheduled start")


def eye(spec):
    return electrodes(spec["group"], spec["retina"])


def check(seed, spec, records):
    full = lesson(seed, spec)
    return verify(seed, full, records, eye=eye(full))


def capture(binary, seed, spec):
    full = lesson(seed, spec)
    bank = eye(full)
    records = [simulate(binary, request(seed, w, full, eye=bank)) for w in (0, 1)]
    check(seed, spec, records)
    return records


def prepared(rows):
    for row in rows:
        meta = row["description"]
        full = lesson(meta["seed"], meta["spec"])
        yield row | {"description": meta | {"spec": full}}


def comparison(values, selected):
    result = {}
    for tag in ("balanced", "familiar", "novel", "full", "familiar_exact", "novel_exact"):
        result[tag] = values[selected][tag] - values["legacy"][tag]
    return result


def report(rows):
    selected = winner()
    panels = {}
    changes = {}
    feed = iter(prepared(rows))
    for group, first in zip(ALPHABETS, STARTS, strict=True):
        n = 35 * len(LAYOUTS)
        x = summary(islice(feed, n), range(first, first + 35), LAYOUTS, eye)
        panels[group] = x
        changes[group] = comparison(x["means"], selected)
    if next(feed, None) is not None:
        raise ValueError("unexpected data after the study")
    return {
        "selected": selected,
        "groups": panels,
        "means": changes,
        "passed": all(value["balanced"] > 0.05 + 1e-12 for value in changes.values()),
    }


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
