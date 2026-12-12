"""Replay identical observations with individual mechanisms removed. No retraining."""
from copy import deepcopy
import json

from ..engine import Inconclusive
from .agent import GraphPopulation, HERE, load
from .language import Space


def replay(memory, space, *, limit=None, frozen=False):
    pop = GraphPopulation(space, frozen, space.max_depth if limit is None else limit)
    reason = None
    try:
        for record in memory["records"]:
            pop.update(deepcopy(record))
    except Inconclusive as error:
        reason = str(error)
    return dict(observations=len(pop.records), depth=pop.depth, reason=reason,
                survivors=None if frozen else len(pop.active))


def compare():
    patterns, known, _ = load(HERE / "frozen")
    paths = sorted((HERE / "frozen").glob("task_*/memory.json"))
    paths.append(HERE / "repaired/report/evidence/memory.json")
    results = []
    for i, file in enumerate(paths):
        saved = json.loads(file.read_text())
        previous = known[:i]
        full = Space(saved["kind"], patterns, previous)
        row = dict(history=str(file.relative_to(HERE)), frozen=replay(saved, full, frozen=True))
        if i == 0:
            row.update(no_clause=replay(saved, Space("pairs", ())),
                       no_loop=replay(saved, full, limit=2))
        else:
            row.update(no_programs=replay(saved, Space("names", patterns)))
        if i == 3:
            row.update(pairs_only=replay(saved, Space("names", patterns, known[:1])))
        results.append(row)
    return results


if __name__ == "__main__":
    print(json.dumps(compare(), sort_keys=True, indent=2))
