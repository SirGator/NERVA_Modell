"""Fresh search with one acquired program removed. Never updates the snapshot."""
import json
import sys

from ..engine import Inconclusive
from . import bench, combine
from .learner import learn
from .snapshot import Snapshot


def ablate(snapshot):
    results = {}
    for key in snapshot.library:
        remaining = {k: v for k, v in snapshot.library.items() if k != key}
        try:
            model = learn(combine.Compose(remaining), combine.experiments(), bench.stacks)
            results[key] = dict(program=model["selected"], observations=len(model["records"]))
        except Inconclusive as ex:
            if not ex.history:
                raise
            results[key] = dict(program=None, observations=len(ex.history), reason=str(ex))
    return results


if __name__ == "__main__":
    print(json.dumps(ablate(Snapshot(sys.argv[1])), indent=2))
