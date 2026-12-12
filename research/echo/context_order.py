"""E6c. Force recorded physical pairs in either order in frozen offline probes."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import tempfile

from observatory import journal
from .audit import require
from .context_bound import EXTRA, WIDTHS, projection, volley
from .context_scale import recording, screens, WINDOW
from .sequence import pulses
from .sequence_audit import select


def fragments(rows):
    first = defaultdict(list)
    for row in rows:
        if row["phase"] == "practice" and row["trial"] < 16:
            first[row["trial"]].append(row)
    require(set(first) == set(range(16)), "incomplete first epoch")
    triples = [group for group in first.values() if len(group) == 3]
    require(len(triples) == 8 and all([r["slot"] for r in g] == [0,1,2] for g in triples),
            "missing or unordered demonstration")
    return triples


def probe(query, pair, images, table, gap):
    for i, row in enumerate(pair):
        span = gap if not i else WINDOW - gap
        net = query(images[row["before"]], images[row["after"]], row["port"], span)
        require(not (net["formed"] or net["removed"] or net["movement"]), "plastic sample")
        spikes = [(t-net["start"], c) for t,c in net["spikes"] if c >= EXTRA]
        require(all(i == 1 and t == 10 for t,c in spikes), "unexpected timing")
    p = select(net["drive"])
    require(p == net["choice"], "incorrect readout")
    return dict(order="".join(row["sent"] for row in pair), response=table[p] if p is not None else None,
                ids=sorted(c for _,c in spikes), drive=net["drive"])


def assess(records):
    require(len(records) == 8, "eight probes required")
    result = {}
    for gap in (600,1200):
        cases = [r[gap] for r in records]
        result[gap] = dict(same_cells=sum(c["original"]["ids"] == c["swapped"]["ids"] for c in cases),
                           spikes=sum(len(c["original"]["ids"]) for c in cases),
                           swapped_spikes=sum(len(c["swapped"]["ids"]) for c in cases),
                           same_choice=sum(c["original"]["response"] == c["swapped"]["response"] for c in cases),
                           same_drive=sum(c["original"]["drive"] == c["swapped"]["drive"] for c in cases),
                           learned=sum(r[gap]["original"]["response"] == r["third"] for r in records),
                           repeated=sum(r[gap]["swapped"]["response"] == r["third"] for r in records))
    return result


def inspect(parent, folder, binary):
    meta, table, rows, _ = recording(parent, folder, binary)
    require(meta.get("normalize") and meta["motor_tau"] == 300 and meta["hidden"] == WIDTHS[-1]
            and meta["wiring"] == 91, "E6c live state needed")
    triples = fragments(rows)
    state = folder/"learned.nvm"
    graph = json.loads(subprocess.check_output([binary, "--inspect", state]))
    targets, _ = projection(graph)
    records = []
    with tempfile.TemporaryDirectory() as work:
        images = screens(folder, [r for g in triples for r in g[:2]], Path(work)/"pairs")
        with pulses(binary, state, freeze=True, context=True, block="normalize") as (query, _):
            for a,x,c in triples:
                item = dict(third=c["sent"], rows=[a["i"], x["i"]])
                for gap in (600,1200):
                    original = probe(query, (a,x), images, table, gap)
                    swapped = probe(query, (x,a), images, table, gap)
                    expected = sorted(volley(targets, a["port"], x["port"])) if gap == 600 else []
                    item[gap] = dict(original=original, swapped=swapped,
                                     both_match=original["ids"] == expected == swapped["ids"])
                records.append(item)
    return dict(seed=meta["seed"], checkpoint=meta["checkpoint"], statistics=assess(records),
                prediction_matches=sum(c[g]["both_match"] for c in records for g in (600,1200)),
                records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    print(journal.compact(inspect(args.parent, args.folder, args.binary.resolve())))
