"""Publish only the 114 aggregate conditions from the time-aligned NERVA readout."""

import argparse
import csv
import json
from pathlib import Path
from .experiment import settings, check


def publish(file, out):
    obj = json.loads(file.read_bytes())
    table = obj["table"]
    check(obj["count"] == 2334720 and set(table) == {s.tag for s in settings()}, "incomplete data")
    check(
        all((-1 if k == "net" else 0) <= v <= 1 for row in table.values() for k, v in row.items()),
        "invalid proportion",
    )
    with (out / "bedingungen.csv").open("x", encoding="utf-8", newline="") as f:
        csvout = csv.writer(f)
        keys = sorted(next(iter(table.values())))
        csvout.writerow(
            ["cells", "inputs_per_cell", "joint", "rate", "repeats", "broad", "blind", *keys]
        )
        for s in settings():
            csvout.writerow(
                [
                    s.cells,
                    32 // s.bins,
                    int(s.joint),
                    s.rate,
                    s.repeats,
                    int(s.broad),
                    int(s.blind),
                    *(table[s.tag][k] for k in keys),
                ]
            )
    template = Path(__file__).with_name("vergleich.html").read_text(encoding="utf-8")
    payload = json.dumps(table, separators=(",", ":"), sort_keys=True, allow_nan=False)
    check("<" not in payload and template.count("__OBSERVATIONS__") == 1, "template")
    with (out / "nerva-lernen.html").open("x", encoding="utf-8") as file:
        file.write(template.replace("__OBSERVATIONS__", payload))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("out", type=Path)
    publish(**vars(p.parse_args()))
