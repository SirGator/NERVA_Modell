"""Exploratory random pairing test. Shuffle the same partners at both scales."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from .native import BINARY, process
from .optics import EXPOSED, read, represent, score


def run(folder, output):
    index = read(folder)
    rng = random.Random(731922)
    alternatives = ["".join(rng.sample(EXPOSED, len(EXPOSED))) for _ in range(199)]
    with TemporaryDirectory() as work, process(BINARY, folder, Path(work)) as send:
        bursts = {key: send("encode", frames=pair)["burst"] for key, pair in index.items()}

    def evaluate(partners):
        with TemporaryDirectory() as work, process(BINARY, folder, Path(work)) as send:
            codes = represent(send, bursts, "paired", partners)
        values = list(score("paired", codes))
        return dict(partners=partners, **{
            f"{group}_{seen}": sum(r["correct"] for r in values
                                   if r["view"] in views and r["seen"] == seen)
            for group, views in [("joint", ("joint",)), ("fresh", ("joint", "bold", "zoom2"))]
            for seen in (0, 1)
        })

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(evaluate, [EXPOSED, *alternatives]))
    with output.open("x") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for k in list(rows[0])[1:]:
        print(k, rows[0][k], sum(row[k] >= rows[0][k] for row in rows), "of", len(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
