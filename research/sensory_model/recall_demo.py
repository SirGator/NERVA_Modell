"""Cross two opposed first lessons with identical later RGB practice on saved networks."""

from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_organization.foreground import raw
from sensory_organization.trials import NOVEL

from .memory_demo import KNOWN, METRICS, UNFAMILIAR, describe, panel, score
from .model import Model, reuse_frozen_batches
from .questions import PAIRS
from .samples import reference, teaching
from .thresholds import Shift

DEFAULT_SHIFT = Shift(prediction=0.55)


def effects(a, b):
    """Match the same pair and view across both histories before counting returns."""
    out = {
        k: {m: [] for m in METRICS}
        for k in ("initial", "eligible", "returned", "both", "simple", "lost")
    }
    for metric in METRICS:
        for ia, ib, fa, fb, xa, xb, ua, ub in zip(
            a["initial"]["first"][metric],
            b["initial"]["first"][metric],
            a["before"]["first"][metric],
            b["before"]["first"][metric],
            a["probe"]["first"][metric],
            b["probe"]["first"][metric],
            a["probe"]["second"][metric],
            b["probe"]["second"][metric],
            strict=True,
        ):
            start = ia and ib
            missing = start and not (fa or fb)
            back = missing and xa and xb
            out["initial"][metric].append(start)
            out["eligible"][metric].append(missing)
            out["returned"][metric].append(back)
            out["both"][metric].append(back and ua and ub)
            out["simple"][metric].append(start and not fa and xa)
            out["lost"][metric].append(start and fa and not xa)
    return out


def evaluate(
    binary,
    seed,
    *,
    questions="uf",
    profile="target",
    view=None,
    motion="000",
    regional=False,
    shift=DEFAULT_SHIFT,
):
    if questions not in PAIRS[1:] or (view is not None and view not in NOVEL):
        raise ValueError("Für die Gegenprobe ein zweites Fragepaar und eine neue Ansicht wählen.")
    views = (view,) if view else NOVEL
    labels, probes = zip(*panel(views, questions, motion), strict=True)
    inputs = [*probes, {"frames": []}]
    images = [raw("stimuli")[v, "h"] for v in views]
    by_view = {v: reference(binary, v, None) for v in views}
    shared = [teaching(seed, 1 - w, offset=2, blocks=4, questions=questions) for w in (0, 1)]
    states = {}
    with TemporaryDirectory() as tmp, reuse_frozen_batches():
        for opposite, name in enumerate(("previous", "opposite")):
            answers = {"initial": [], "before": [], "probe": []}
            for w in (0, 1):
                folder = Path(tmp) / name / str(w)
                initial = Model.fit(
                    binary,
                    folder / "first",
                    seed,
                    teaching(seed, w ^ opposite),
                    images,
                    question_memory=profile,
                    regional=regional,
                )
                a = initial.predict(inputs)
                trained = Model.fit(binary, folder / "later", seed, shared[w], [], parent=initial)
                b = trained.predict(inputs, shift=shift)
                c = []
                for row in b:
                    measure = row.pop("probe")
                    if measure["step"] != 288 or measure["unchanged_contacts"] != 20192:
                        raise ValueError("Falscher Stand der Gegenprobe.")
                    c.append(measure["answer"])
                for key, rows in zip(answers, (a, b, c), strict=True):
                    if rows[-1]["state"] != "silent" or rows[-1]["electrodes"]:
                        raise ValueError("Aktivität ohne Bildreiz.")
                    answers[key].append(rows[:-1])
            states[name] = {}
            for step, rows in answers.items():
                measured = score(labels, rows, seed, by_view)
                if opposite:
                    # Only the first assignment was reversed. New examples
                    # and their correct answers are shared between histories.
                    measured["first"] = score(labels, rows[::-1], seed, by_view)["first"]
                states[name][step] = measured
    checks = effects(states["previous"], states["opposite"])
    return {
        "seed": seed,
        "views": list(views),
        "questions": ["wg", questions],
        "question_memory": profile,
        "motion": motion,
        "regional": regional,
        "shift": asdict(shift),
        "cases": len(views) * len(KNOWN),
        "untrained_cases": len(views) * len(UNFAMILIAR),
        "comparisons": describe(checks, views),
        "histories": {
            k: {time: describe(z, views) for time, z in state.items()}
            for k, state in states.items()
        },
    }
