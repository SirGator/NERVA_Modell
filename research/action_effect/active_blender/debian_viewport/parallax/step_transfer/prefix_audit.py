"""Recompute the digest of each physically presented triplet and both sensory effects."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c, verify


def audit(data):
    _, _, effects = verify.validate(data)
    episodes, matched, swapped = [], defaultdict(list), defaultdict(list)
    for t in data["triples"]:
        row = {k: t[k] for k in ("family", "scene", "kind", "direction", "port1", "port2")}
        row.update(first=t["steps"][0], second=t["steps"][1])
        for name in verify.FIELDS:
            for role in "abc":
                row[name + "_" + role] = runner.digest(data[name][t[role]])
        for sequence in ("ab", "bc"):
            pulse = effects[tuple(t[role] for role in sequence)]["pulse"]
            row[sequence + "_effect"] = runner.digest(pulse)
        episodes.append(row)
        matched[t["family"], t["scene"], t["kind"], t["port1"]].append(row)
        if t["kind"] == "outer" and t["port1"] != t["port2"]:
            swapped[t["family"], t["scene"], t["direction"]].append(row)
    require(len(matched) == 32 and len(swapped) == 8, "wrong sample count")
    for a, b in matched.values():
        require(a["port2"] != b["port2"] and a["ab_effect"] == b["ab_effect"] and
                a["bc_effect"] != b["bc_effect"], "inconsistent prefix effects")
        for field in verify.FIELDS:
            require(all((a[field+"_"+r] == b[field+"_"+r]) == (r != "c") for r in "abc"),
                    "second motor dose is confounded with its retinal history")
    # Additional endpoint identity control. Both orders traverse the same total distance.
    for a, b in swapped.values():
        require((a["port1"], a["port2"]) == (b["port2"], b["port1"]), "unpaired order swap")
        for field in verify.FIELDS:
            require(all((a[field+"_"+r] == b[field+"_"+r]) == (r != "b") for r in "abc"),
                    "different endpoint code after equal total travel")
    return episodes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    rows = audit(runner.load(c.ARCHIVE))
    result = c.RESULTS / "digests.csv"
    if args.command == "write":
        require(not result.exists(), "preserve prior digests")
        write(result, rows)
    with TemporaryDirectory() as work:
        new = Path(work) / result.name
        write(new, rows)
        require(new.read_bytes() == result.read_bytes(), "changed episode digests")
    print("verified", len(rows), "triplets, 32 prefix interventions and 8 endpoint controls")
