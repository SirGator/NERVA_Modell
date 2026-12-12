"""Consolidate old laboratory knowledge before drawing any new task."""
import json
from pathlib import Path
import sys

from ..cycles.operations import Operations
from ..cycles.protocol import BACKEND, endpoint, store


def run(output):
    ops = Operations()
    with endpoint([BACKEND.with_name("motor")]) as network:
        cells = []
        for state in range(16):
            values = [ops.predict(state, x) for x in range(6)]
            cells.extend(network(dict(request="rehearse", values=values, frozen=False)))
    with output.open("x") as f:
        print(json.dumps(dict(library=ops.fingerprint, memory=store(cells)),
                         separators=(",", ":")), file=f)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
