"""One-way export of the two frozen cohorts, including a refuted draft."""
import hashlib
from pathlib import Path
import sys

from . import world
from .assess import batches
from .evaluate import require
from .operations import Operations
from .protocol import unpack


def emit(root):
    manifest = (root / "challenges/SHA256SUMS").read_bytes()
    lines = ["-- Frozen challenge outputs in machine order, original group first.",
             "-- SHA-256 of challenge manifest " + hashlib.sha256(manifest).hexdigest(),
             "namespace Research.FrozenCycles", "",
             "structure Trial where", "  target : List Nat", "  selected : List Nat",
             "  measurements : Nat", "", "def trials : List Trial := ["]
    rows = []
    example = None
    for batch, index, target, result, _ in batches(root, Operations()):
        ids = [world.STATIONS.index(op) for op in target]
        word = result["word"]
        require(word is not None, "cannot certify an abstention")
        rows.append(f"  ⟨{ids}, {word}, {len(result['trace'])}⟩")
        if (batch, index) == ("original", 24):
            # The seventh real endpoint probe, not the post-hoc scoring witness.
            xs, _, y, _, draft, forecast, unique = result["trace"][6]
            require(unique == draft, "no unique shortest draft")
            example = [f"def draft : List Nat := {unpack(draft)}",
                       f"def probe : List Nat := {unpack(xs)}",
                       f"def forecast : Nat := {forecast}", f"def observed : Nat := {y}"]
    require(example and len(rows) == 60, "incomplete export")
    lines += [",\n".join(rows) + "]", "",
              "-- Original machine 24 before question seven.", *example, "",
              "end Research.FrozenCycles", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    print(emit(Path(sys.argv[1])), end="")
