"""A second learning session with limited access to the first memory."""
from itertools import product
import json
from pathlib import Path
import sys

from .engine import digest, discover
from .reuse import compose, load, pipelines
from .worlds import largest_collection

GROUP_INPUTS = list(product(((1, 2), (3, 1), (2, 2), (0, 3)), repeat=3))


def extend(library):
    return discover(pipelines(library), GROUP_INPUTS,
                    lambda p, x: compose(library, p, x), largest_collection)


if __name__ == "__main__":
    library = load(sys.argv[1])
    record = dict(library=digest(library), pipeline=extend(library))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(record, f, indent=2)
        f.write("\n")
    print(record["pipeline"]["program"])
