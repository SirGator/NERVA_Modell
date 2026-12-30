"""Reconstruct all four native triggers with spatial attenuation and membrane decay."""

from argparse import ArgumentParser
from collections import Counter
from itertools import chain
from pathlib import Path

from .audit_return import wiring
from .trials import read
from .trigger_period import predicted_triggers


def recount(rows):
    counts = Counter()
    for row in rows:
        meta = row["description"]
        setup = meta["spec"]
        source = setup["forecast"]["actuation"]
        reply = setup.get("response", {})
        period = reply.get("refractory_us", 32000)
        ports, _ = wiring(meta["seed"])
        for rec in row["records"]:
            counts["runs"] += 1
            g = rec["response"]["forecast"]
            practice = (
                {"before": t["spikes"], "after": []} for t in g.get("reply", {}).get("trials", [])
            )
            for f in chain(g["exposure"], practice, *(b["tests"] for b in g["batches"])):
                spikes = f["before"] + f["after"]
                actual = sorted((t, c) for c, t in spikes if 640 <= c < 644)
                expected = []
                for group, wait in ((ports[:2], 32000), (ports[2:], period)):
                    local = [p - 640 for p in group]
                    times = predicted_triggers(f, local, wait, source, after=0)
                    expected.extend((t, group[j]) for t, j in times)
                if actual != sorted(expected):
                    raise ValueError((meta["seed"], meta["name"], actual, expected))
                counts["frames"] += 1
                counts["spikes"] += len(actual)
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path, nargs="+")
    for path in p.parse_args().archive:
        print(path.name, recount(read(path)), flush=True)
