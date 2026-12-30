"""Identify the question and view behind a failed full case from the two actual electrode patterns."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path

from sensory_organization.audit_temporal import input_bits, observed
from sensory_organization.trials import NOVEL

from .cohort import records
from .question_confirmation import SEEDS


def signal(record, slot):
    events = observed(record)
    _, a, b = input_bits(events)
    if a.bit_count() != 24 or b.bit_count() != 24 or a == b:
        raise ValueError("two different complete images required")
    wanted, other = (a, b) if slot == 0 else (b, a)
    code = events.get(7901, 0) >> 480 & (2**128 - 1)
    # A pulse of one of the two difference cells inhibits the opposite gate.
    sign = events.get(7351, 0) >> 672 & 3
    decision = {0: "none", 1 << slot: "aligned", 2 >> slot: "contrary", 3: "both"}[sign]
    image = {wanted: "correct", other: "other", 0: "empty"}.get(code, "mixed")
    return decision, image


def summarize(rows):
    seen = set(SEEDS)
    table = defaultdict(Counter)
    for row in rows:
        meta = row["description"]
        if meta["name"] != "physical-source":
            continue
        seen.remove(meta["seed"])
        for world, record in zip((0, 1), row["records"], strict=True):
            z = record["response"]
            for t, reading in zip((96, 192, 288), [*z["trajectory"], z], strict=True):
                if reading.get("step", 288) != t or len(reading["tests"]) != 313:
                    raise ValueError("unexpected question panel")
                for phase, letters in enumerate(("wg", "uf")):
                    for i, test in enumerate(reading["tests"][156 * phase : 156 * phase + 72]):
                        slot = world ^ phase ^ (i % 2)
                        decision, image = signal(test, slot)
                        table[t, NOVEL[i // 24], letters[i % 2]][decision, image] += 1
    if seen or len(table) != 36 or any(v.total() != 576 for v in table.values()):
        raise ValueError("missing question or view")
    return table


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    for key, counts in sorted(summarize(records(p.parse_args().archive)).items()):
        print(*key, dict(counts))
