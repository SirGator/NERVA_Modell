"""Unmodified symbolic sequence planner, run in a separate process."""
import json
from pathlib import Path
import sys

from ..cycles import challenge
from ..cycles.operations import Operations
from ..cycles.protocol import BACKEND, endpoint


def run(directory):
    ops = Operations()
    with endpoint([BACKEND]) as circuit, \
            endpoint([sys.executable, "-m", "discovery.motor.world"]) as measure, \
            (directory / "planner.jsonl").open("x") as f:
        print(json.dumps(dict(library=ops.fingerprint)), file=f)
        for index in range(30):
            def query(xs):
                return measure([index, xs])
            result = challenge.learn(query, circuit, ops)
            print(json.dumps(dict(id=index, **result), separators=(",", ":")), file=f, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
