"""Record the native retinal inputs of two new alphabets on a quiet field."""

from functools import cache
from itertools import combinations

from sensory_organization.foreground import active, compress
from sensory_organization.temporal import same_config
from sensory_organization.trials import TRAIN, digest

from .cohort import batches, run
from .glyph_inputs import ALL, ALPHABETS, CHECKSUM, QUESTIONS, VIEWS, inputs
from .model import compute, field
from .retinal_span import REVISION
from .spatial import LAYOUTS, measure, signed

SEEDS = list(range(len(VIEWS)))


def designs():
    return {k: {"retina": k, "images": CHECKSUM} for k in LAYOUTS}


@cache
def pictures(view):
    return [inputs()[view][c] for c in ALL]


def trial(n, spec):
    items = pictures(VIEWS[n])
    job = field([], items + [[], items[0]])
    if spec["retina"] != "legacy":
        job["settings"]["spatial"] = spec["retina"]
    return job


def check(n, spec, records):
    job = trial(n, spec)
    (record,) = records
    r = record["response"]
    if (
        spec["images"] != CHECKSUM
        or record["request"] != digest(job)
        or not same_config(r["settings"], job["settings"])
    ):
        raise ValueError("unapproved field or raw inputs")
    if r["exposure"] or r["tests"][0] != r["tests"][-1] or any(r["tests"][-2].values()):
        raise ValueError("unapproved exposure, unstable reading or nonempty background")
    for f, t in zip(job["tests"], r["tests"], strict=True):
        if active(t).bit_length() > r["cells"] or t["changes"]:
            raise ValueError("unexpected activity or learning")
        if t["signal"] != signed(f) or t["cue"] != measure(t["signal"], spec["retina"]):
            raise ValueError("different residual or spatial measurement")
    return r


def capture(binary, n, spec):
    job = trial(n, spec)
    rows = [{"request": digest(job), "response": compress(compute(binary, "--foreground", job))}]
    check(n, spec, rows)
    return rows


def summary(eye):
    counts = sorted({len(signal) for view in eye.values() for signal in view.values()})
    duplicates = [
        [v, a, b] for v in VIEWS for a, b in combinations(ALL, 2) if eye[v][a] == eye[v][b]
    ]
    familiar = [
        [v, a, x, b]
        for v in VIEWS
        if v not in TRAIN
        for a in ALL
        for x in TRAIN
        for b in ALL
        if eye[v][a] == eye[x][b]
    ]
    return {"sizes": counts, "collisions": duplicates, "repeats": familiar}


def report(rows):
    banks = {k: {} for k in LAYOUTS}
    for v, (i, block) in zip(VIEWS, batches(rows), strict=True):
        if VIEWS[i] != v or len(block) != len(banks):
            raise ValueError("wrong view or layout count")
        ref = set()
        for row in block:
            meta = row["description"]
            k = meta["name"]
            z = check(i, meta["spec"], row["records"])
            ref.add(
                digest(
                    [
                        z["pixels"],
                        z["cells"],
                        z["contacts"],
                        z["weights"],
                        [r["events"] for r in z["tests"]],
                    ]
                )
            )
            banks[k][v] = {
                letter: item["cue"] for letter, item in zip(ALL, z["tests"][:-2], strict=True)
            }
        if len(ref) != 1:
            raise ValueError("different activity before measurement")
    return {"banks": banks, "means": {k: summary(eye) for k, eye in banks.items()}}


@cache
def electrodes(alphabet, layout):
    """Use the original lesson indices for scheduling. Only electrode addresses reach the learner."""
    if alphabet not in ALPHABETS:
        raise ValueError("unknown set of signs")
    names = dict(zip("imcxhrywg", alphabet + QUESTIONS, strict=True))
    book = {
        (v, idx): tuple(measure(signed(inputs()[v][c]), layout))
        for v in VIEWS
        for idx, c in names.items()
    }
    for v in VIEWS:
        book[v, "-"] = ()
    return book


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
