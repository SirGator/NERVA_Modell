"""Exploratory count of converging inputs. Reconstruct topology independently."""

import argparse
from collections import defaultdict
from pathlib import Path

from .metrics import write
from .study import HERE, check, lab

MASK = (1 << 64) - 1
PRIME = 0x100000001B3
TRIPLE = pow(PRIME, 3, 1 << 64)


def choose(seed, n):
    """Swap on a sparse dictionary, excluding the receiving cell by rank."""
    r = (seed + (2 * n + 7) * 0x9E3779B97F4A7C15) & MASK
    b = n - 14
    for target in (*range(249), *range(256, n), *range(249, 256)):
        copy = 249 <= target < 256
        count = 16 if copy else 64
        omit = target if target < 242 else (n if target < 256 else target - 14)
        remaining = b - int(omit < b)
        touched = {}
        selected = []
        for i in range(count):
            r = (r + 0x9E3779B97F4A7C15) & MASK
            x = ((r ^ (r >> 30)) * 0xBF58476D1CE4E5B9) & MASK
            y = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK
            j = i + (y ^ (y >> 31)) % (remaining - i)
            pick = touched.get(j, j)
            touched[j] = touched.get(i, i)
            pick += pick >= omit
            selected.append(pick + 14 if pick >= 242 else pick)
        yield target, selected, copy


def half(h, v):
    # All identifiers <= 65535. Two zero high bytes in each u32.
    return (((h ^ (v & 255)) * PRIME) ^ (v >> 8)) * TRIPLE & MASK


def targets(n, seed, group):
    direct = [0] * n
    second = [0] * n
    result = []
    layouts = set()
    for data in group:
        layouts.add(data["anatomy"]["layout_hash"])
        for i, t in enumerate(data["probes"]):
            trial = 1 << len(result)
            for cell in t["primary"]:
                direct[cell] |= trial
            for cell in t["secondary"]:
                second[cell] |= trial
            result.append(
                dict(
                    data["job"],
                    probe=i,
                    sources=len(t["primary"]),
                    triple=0,
                    available=0,
                    second=len(t["secondary"]),
                    with_three=0,
                    later=sum(dt > 2001 and not 242 <= j < 256 for dt, j in t["spikes"]),
                )
            )
    topology = 0xCBF29CE484222325
    for cell, selected, copy in choose(seed, n):
        one = two = three = 0
        for other in selected:
            if copy:
                topology = half(half(topology, other), cell)
            else:
                topology = half(half(topology, cell), other)
                mask = direct[other]
                three |= two & mask
                two |= one & mask
                one |= mask
        if 242 <= cell < 256:
            continue
        while three:
            low = three & -three
            row = result[low.bit_length() - 1]
            row["triple"] += 1
            row["available"] += not (direct[cell] & low)
            row["with_three"] += bool(second[cell] & low)
            three ^= low
    check(layouts == {topology}, "reconstructed edges do not match")
    return result


def reconstruct(records):
    groups = defaultdict(list)
    for key in sorted(records):
        data = records[key]
        j = data["job"]
        if j["seed"] != 85101 and j["arm"] in ("base", "repeat"):
            groups[(j["n"], j["seed"])].append(data)
    rows = []
    for (n, seed), group in sorted(groups.items()):
        rows.extend(targets(n, seed, group))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path, default=HERE / "results", nargs="?")
    folder = p.parse_args().out
    for stem in ("", "fresh_"):
        table = reconstruct(lab.load(folder / (stem + "raw.json.gz")))
        write(folder, stem + "contacts.csv.gz", table)
