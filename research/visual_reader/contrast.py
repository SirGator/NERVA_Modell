"""Choose a single contrast response on disjoint development pages."""

import argparse
from pathlib import Path
from rapidfuzz.distance import Levenshtein as L
import torch
from .native import bridge, model, projection
from .scan import Reader, grayscale
from .image import read, write, check


def calibrate(binary, folder, rule, dev, out):
    torch.set_num_threads(2)
    net = model(folder)
    check(read(rule) == projection(net)[0], "wrong motor parameters")
    source = read(dev / "original.json")
    check(len(source) == 36, "unexpected dev corpus")
    records = []
    with bridge(binary, rule) as native:
        for gamma in (1.0, 0.55, 0.75, 1.25, 1.5, 2.0, 2.5, 3.0):
            reader = Reader(net, native, gamma)
            costs = []
            exact = []
            for face in ("0", "4"):
                texts = {
                    k: reader.scan(grayscale(dev / face / (k + ".png")))["text"] for k in source
                }
                costs.append(sum(L.distance(texts[k], t) for k, t in source.items()))
                exact.append(sum(texts[k] == t for k, t in source.items()))
                write(out / f"{gamma}-{face}.json", texts)
            records.append(dict(gamma=gamma, costs=costs, exact=exact, total=sum(costs)))
            print(records[-1], flush=True)
    chosen = min(records, key=lambda item: item["total"])
    write(out / "response.json", dict(records=records, chosen=chosen))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "folder", "rule", "dev", "out"):
        p.add_argument(name, type=Path)
    calibrate(**vars(p.parse_args()))
