"""One paired run on the last independent set of unseen machines."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from ..cycles.protocol import BACKEND, endpoint
from .act import MOTOR, load_projection
from .recur import learn

SEEDS = (631100, 731100, 831100)
LEVELS = range(2, 9)


def run(projection, folder, seed):
    if seed not in SEEDS:
        raise ValueError("unknown tie order")
    folder.mkdir()
    with endpoint([MOTOR]) as neurons, endpoint([BACKEND]) as circuit, \
            endpoint([sys.executable, "-m", "discovery.motor.world", "--capacity"]) as measure:
        fingerprint, forecasts = load_projection(projection, neurons)
        checksums = []
        for capacity in LEVELS:
            path = folder / f"level{capacity}.jsonl"
            with path.open("x") as f:
                print(json.dumps(dict(projection=fingerprint, seed=seed, capacity=capacity)), file=f)
                for i in range(30):
                    def query(xs):
                        return measure([i, xs])
                    result = learn(i, capacity, True, query, circuit, neurons, forecasts, seed=seed)
                    print(json.dumps(result, separators=(",", ":")), file=f, flush=True)
            checksums.append(sha256(path.read_bytes()).hexdigest() + "  " + path.name)
            print("recorded", seed, capacity, flush=True)
        (folder / "SHA256SUMS").write_text("\n".join(checksums) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
