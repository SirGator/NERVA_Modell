"""Independent controls on all observations, after the outputs are sealed."""
import json
from pathlib import Path
import sys

from ..engine import Inconclusive
from .agent import Population, load
from .compiler import source
from .program import Space
from .verify import snapshot


def consistent(space, records):
    result = []
    for depth in range(space.max_depth + 1):
        layer = space.layer(depth)
        matches = sum(all(space.evaluate(p, row["input"]) == row["observed"] for row in records)
                      for p in layer)
        result.append(dict(programs=len(layer), fitting=matches))
    return result


def compare(root):
    fingerprint = snapshot(root)
    space, _ = load(root)
    cold = Space(space.tests)
    programs = space.known[len(cold.known):]
    results = []
    for i, folder in enumerate(sorted(root.glob("task_*"))):
        saved = json.loads((folder / "memory.json").read_text())
        context = Space(space.tests, programs[:i])
        pop = Population(context, True, 2)
        try:
            pop.update(dict(saved["records"][0]))
        except Inconclusive as e:
            if str(e) != "plasticity absent":
                raise
        else:
            raise ValueError("unexpected frozen response")
        # A separate, non-spiking search receives the entire log. Verify the
        # exact size of the surviving family even for the abstention controls.
        complete = consistent(context, saved["records"])
        if complete[saved["depth"]]["fitting"] != saved["records"][-1]["survivors"]:
            raise ValueError("spike readout differs from exhaustive consistency")
        if source(programs[i], space.tests) != (folder / "solution.py").read_text():
            raise ValueError("changed program")
        results.append(dict(id=i, frozen="no response", replay=complete,
                            without_new_modules=consistent(cold, saved["records"])))
    return dict(fingerprint=fingerprint, tasks=results)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2))
