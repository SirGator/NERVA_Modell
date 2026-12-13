"""One freshly grown tissue per variant. Print actual output spikes for unseen pairs."""

import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from regionalization.trial import dump, ensure, unpack
from .trial import SIZES, GRID, SEEDS, ANSWER, heldout, lessons
from .calibrate import permutation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--cells", type=int, choices=SIZES, default=4096)
    parser.add_argument("--seed", type=int, default=SEEDS.start)
    parser.add_argument("--delay", type=int, choices=range(1, 33), default=16)
    parser.add_argument("--growth", choices="ABD", default="B")
    parser.add_argument(
        "--levels", choices=("original", "constant", "local", "permuted"), default="local"
    )
    args = parser.parse_args()
    header, probes, pairs = lessons(args.seed, args.cells)
    header["permutation"] = permutation(args.seed, args.cells).tolist()
    probes["delays"] = sorted({1, args.delay})
    # Neither output bank sees answers to the held pairs, even for the controls.
    for lesson in probes["lessons"]:
        lesson["complete"] = lesson["withheld"]
    process = subprocess.run(
        [args.binary.resolve()],
        input=dump(header) + b"\n" + dump(probes) + b"\n",
        stdout=subprocess.PIPE,
        check=True,
    )
    records = [json.loads(line) for line in process.stdout.splitlines()]
    (result,) = (
        r
        for r in records
        if r["name"] == args.growth
        and r.get("layout") == args.levels
        and r.get("delay") == args.delay
    )
    fired = np.vstack([unpack(bits).T for bits in result["transfer"]])
    ensure(np.all(fired.sum(axis=1) <= 1), "multiple outputs")
    prediction = np.where(fired.any(axis=1), fired.argmax(axis=1), -1)
    # First use of test targets is here, after the native process has finished.
    mask = heldout(pairs)
    held = prediction.reshape(-1, len(GRID))[:, mask]
    correct = held == ANSWER[mask]
    print(
        f"{args.cells} Zellen, Start {args.seed}, {args.growth}, {args.levels}, {args.delay} Schritte"
    )
    print("Erste Darstellung der unbekannten Paare")
    print("Werte    Hinweis    Ausgang    Soll")
    for (a, b, q), out, truth in zip(GRID[mask], held[0], ANSWER[mask], strict=True):
        shown = str(out) if out >= 0 else "–"
        side = ("links", "rechts")[q]
        print(f"{a} {b}      {side:6}     {shown}          {truth}")
    print(
        f"Alle Darstellungen zusammen ergeben {correct.sum()} von {correct.size} richtigen Antworten."
    )


if __name__ == "__main__":
    main()
