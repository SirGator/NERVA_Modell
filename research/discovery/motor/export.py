"""One-way export of actual program words for every connected recurrent run."""
from hashlib import sha256
from pathlib import Path
import sys

from ..cycles import world
from ..cycles.evaluate import read_frozen, require
from .analyze import records, unseen
from .recur import GROUPS
from .sweep import LEVELS, SEEDS
from .world import draw


def rows(tasks, batches):
    output = []
    for i, target in enumerate(tasks):
        ids = [world.STATIONS.index(op) for op in target]
        words = []
        for batch in batches:
            require(len(batch) == 30, "incomplete run")
            row = batch[i]
            require(row["id"] == i and row["word"] is not None, "no program for machine")
            count = sum(probe[2] is not None for probe in row["probes"])
            words.append(f"({row['word']}, {count})")
        output.append(f"  ({ids}, [" + ", ".join(words) + "])")
    return output


def emit(root):
    sources = [root / "frozen", *(root / "recurrent" / group for group in GROUPS),
               *(root / "capacity" / str(seed) for seed in SEEDS)]
    manifest = sha256(b"".join((path / "SHA256SUMS").read_bytes() for path in sources)).hexdigest()
    projection = sha256((root / "frozen/projection.json").read_bytes()).hexdigest()
    lines = ["-- Export of all connected recurrent trials. Each result includes its probe count.",
             "-- SHA-256 of concatenated manifests " + manifest, "namespace Research.FrozenMotor", "",
             "abbrev Row := List Nat × List (List Nat × Nat)", "",
             "-- Original then replication, capacity eight then two.",
             "def feedback : List Row := ["]
    experiments = []
    for group in GROUPS:
        batches = []
        for arm in ("loop8", "loop2"):
            header, data = read_frozen(root / "recurrent" / group / (arm + ".jsonl"))
            require(header == dict(projection=projection, group=group, arm=arm), "wrong cohort")
            batches.append(data)
        experiments.extend(rows(draw(group == "replication"), batches))
    lines += [",\n".join(experiments) + "]", "",
              "-- One row per new task, three tie orders, levels two through eight.",
              "def sweep : List Row := ["]
    batches = [records(root, seed, capacity) for seed in SEEDS for capacity in LEVELS]
    lines += [",\n".join(rows(unseen(), batches)) + "]", "", "end Research.FrozenMotor", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    print(emit(Path(sys.argv[1])), end="")
