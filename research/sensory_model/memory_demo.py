"""Evaluate the saved RGB model on both question pairs after every round of practice."""

from collections import defaultdict
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_organization.foreground import raw
from sensory_organization.position import PAIRS
from sensory_organization.temporal import UNSEEN
from sensory_organization.trials import NOVEL, targets

from .model import Model, reuse_frozen_batches
from .practice_order import SCHEDULES
from .questions import PAIRS as PROMPTS
from .samples import QUESTIONS, SIGNS, curriculum, reference, stimulation

KNOWN = tuple(SIGNS[i] + SIGNS[j] for i, j in PAIRS)
UNFAMILIAR = tuple(a + b for a, b in combinations(UNSEEN, 2))
SINGLE = tuple(k + "-" for k in SIGNS)
ORDER = KNOWN + SINGLE + UNFAMILIAR
METRICS = ("correct", "internal", "transfer")


def panel(views, questions, motion, **options):
    for phase, view, pair, rev, q in product(range(2), views, ORDER, range(2), range(2)):
        query = (QUESTIONS, questions)[phase][q]
        prompt = query + (pair[::-1] if rev else pair)
        stimulus = stimulation(view, prompt, motion, [(0, 0)] * 3, **options)
        yield (phase, view, pair, rev, q), stimulus


def score(labels, responses, seed, reference_by_view):
    """Score only after prediction. Neither the view nor the target is sent to the model."""
    ports = dict(zip(SIGNS, targets(seed, 0), strict=True))
    motor = defaultdict(list)
    exact = defaultdict(list)
    if len(responses) != 2:
        raise ValueError("Für den Vergleich werden beide Bedeutungen gebraucht.")
    for w, row in enumerate(responses):
        for (phase, view, pair, rev, q), answer in zip(labels, row, strict=True):
            address = phase, view, pair
            letter = pair[w ^ q ^ phase ^ rev]
            expected = reference_by_view[view][letter] if letter != "-" else []
            exact[address].append(answer["electrodes"] == expected)
            if pair not in UNFAMILIAR:
                motor[address].append(
                    answer["state"] == "silent"
                    if letter == "-"
                    else answer["motor"] == ports[letter]
                )

    def passed(group, phase, view, pair):
        values = group[phase, view, pair]
        if len(values) != 8:
            raise ValueError("Unvollständige Prüfung einer Zeichenfolge.")
        return all(values)

    def complete(group, phase, view, pair):
        return all(passed(group, phase, view, k) for k in (pair, pair[0] + "-", pair[1] + "-"))

    result = {}
    for phase, name in enumerate(("first", "second")):
        result[name] = {
            "correct": [complete(motor, phase, v, p) for v in reference_by_view for p in KNOWN],
            "internal": [complete(exact, phase, v, p) for v in reference_by_view for p in KNOWN],
            "transfer": [passed(exact, phase, v, p) for v in reference_by_view for p in UNFAMILIAR],
        }
    return result


def joint(initial, scores):
    return {
        k: [
            all(parts)
            for parts in zip(initial[k], scores["first"][k], scores["second"][k], strict=True)
        ]
        for k in METRICS
    }


def describe(scores, views):
    out = {}
    for name, result in scores.items():
        out[name] = {k: sum(bits) for k, bits in result.items()}
        out[name]["by_view"] = {
            v: {
                k: sum(bits[i * len(bits) // len(views) : (i + 1) * len(bits) // len(views)])
                for k, bits in result.items()
            }
            for i, v in enumerate(views)
        }
    return out


def evaluate(
    binary,
    seed=31310,
    *,
    questions="uf",
    practice="short",
    question_memory="source",
    view=None,
    motion="000",
    timing_test=None,
    retina=None,
    regional=False,
    selective=False,
    buffered=False,
    fragmented=False,
    full_cue=False,
    timing_tissue=None,
    pixels=0,
    near=False,
    delays=(0, 0),
):
    if questions not in PROMPTS[1:] or (view is not None and view not in NOVEL):
        raise ValueError(
            "Für die zweite Phase ein gerastertes Fragepaar und eine neue Ansicht wählen."
        )
    if practice not in SCHEDULES:
        raise ValueError("Unbekannter Übungsplan.")
    if timing_test and delays != (0, 0):
        raise ValueError("Der Zeittest erzeugt seine eigenen Abweichungen.")
    views = (view,) if view else NOVEL
    labels, probes = zip(
        *panel(views, questions, motion, pixels=pixels, near=near, delays=delays), strict=True
    )
    inputs = [*probes, {"frames": []}]
    images = [raw("stimuli")[v, "h"] for v in views]
    targets_by_view = {v: reference(binary, v, retina) for v in views}
    stages = {"96": [], "192": [], "288": []}
    if practice != "short":
        stages["384"] = []
    with TemporaryDirectory() as tmp, reuse_frozen_batches():
        for w in range(2):
            plan = curriculum(seed, w, questions, practice)
            parent = None
            for step, rows in stages.items():
                lessons = plan[int(step) - 96 : int(step)]
                folder = Path(tmp) / str(w) / step
                options = (
                    {}
                    if parent
                    else {
                        "retina": retina,
                        "regional": regional,
                        "question_memory": question_memory,
                        "selective": selective,
                        "buffered": buffered or fragmented or full_cue or timing_tissue is not None,
                        "fragmented": fragmented or full_cue or timing_tissue is not None,
                        "full_cue": full_cue,
                        "timing_tissue": timing_tissue,
                    }
                )
                Model.fit(
                    binary,
                    folder,
                    seed,
                    lessons,
                    [] if parent else images,
                    parent=parent,
                    **options,
                )
                parent = Model.load(folder, binary)
                row = parent.predict(inputs, timing_test=timing_test)
                if row[-1]["state"] != "silent" or row[-1]["electrodes"]:
                    raise ValueError("Aktivität ohne Bildreiz.")
                rows.append(row[:-1])
    results = {step: score(labels, rows, seed, targets_by_view) for step, rows in stages.items()}
    for scores in results.values():
        scores["joint"] = joint(results["96"]["first"], scores)
    return {
        "seed": seed,
        "questions": [QUESTIONS, questions],
        **({"practice": practice} if practice != "short" else {}),
        "views": list(views),
        "motion": motion,
        "timing_test": timing_test,
        "pixels": pixels,
        "near": near,
        "offsets_us": list(delays),
        **parent.circuit(),
        "cases": len(views) * len(KNOWN),
        "untrained_cases": len(views) * len(UNFAMILIAR),
        "decisions_per_step": 2 * len(probes),
        "steps": {step: describe(scores, views) for step, scores in results.items()},
    }
