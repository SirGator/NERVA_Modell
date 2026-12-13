"""Export each stored binary32 value as an exact integer multiple of 2**-149."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import read, check
from .order import structure


def scaled(v):
    u = float(np.float32(v))
    check(u == v, "not a binary32 number")
    a, b = u.as_integer_ratio()
    check((1 << 149) % b == 0, "scale")
    return a * ((1 << 149) // b)


def export(base, static, history, out):
    inputs = read(base / "test.json.gz")
    with out.open("x", encoding="ascii") as f:
        for i, folder in enumerate([static, history]):
            data = read(folder / "test_orders.json.gz")
            records = data["details"]
            index = {
                structure(dict(source=s, service=k, actions=a, slots=[(r, "") for r in roles])): j
                for j, (s, k, a, roles) in enumerate(records["shapes"])
            }
            counts = [0] * len(index)
            for item, row in zip(inputs, data["rows"], strict=True):
                key = structure(item["frame"])
                j = index[key]
                response = records["answers"][j]
                check(
                    row == {k: x["order"] for k, x in response.items()}, "wrong referenced response"
                )
                counts[j] += 1
            for j, (q, count) in enumerate(zip(records["answers"], counts, strict=True)):
                path = q["long"]["order"]
                k = len(path)
                check(k == len(records["shapes"][j][3]), "wrong length")
                line = [i, j, count, k]
                for y, a, step in zip(path, q["mask"]["order"], q["long"]["history"], strict=True):
                    check(len(step) == k, "bad width")
                    line.extend((y, a))
                    for _, b, p, total in step:
                        line.extend(map(scaled, (b, p, total)))
                print(*line, file=f)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "static", "history", "out"):
        p.add_argument(name, type=Path)
    export(**vars(p.parse_args()))
