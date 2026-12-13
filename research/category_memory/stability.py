"""Follow the frozen categorization rule to stationarity, separately from role training."""

import argparse
from collections import Counter
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from .learn import assign, mass, sums
from .features import dictionary


def represent(profiles, trace, width):
    result = [
        str(width)
        + " "
        + str(trace["size"])
        + " "
        + str(len(profiles))
        + " "
        + str(len(trace["labels"]))
    ]

    def row(seq):
        return " ".join(map(str, seq))

    result.extend(row([mass(cue), *cue]) for cue in profiles)
    result.append(row(trace["seeds"]))
    result.extend(row(labels) for labels in trace["labels"])
    return "\n".join(result) + "\n"


def extend(binary, groups, out):
    info = dictionary(groups)
    profiles = read(groups / "learning.json.gz")
    width = len(profiles["vocab"])
    cues = profiles["cues"]
    totals = []
    for j, record in enumerate(profiles["records"]):
        size = record["size"]
        labels = [frame["labels"] for frame in record["frames"]]
        first = labels[-1]
        check(first == [info["groups"][w][j] for w in profiles["words"]], "bad snapshot")
        for t in range(128):
            net, norms = sums(cues, labels[-1], size, width)
            new = assign(binary, cues, net, norms, labels[-1])
            changes = sum(a != b for a, b in zip(labels[-1], new, strict=True))
            if t == 0:
                check(changes == record["frames"][-1]["pending"], "different next assignment")
            print(size, len(labels) - 1, changes, flush=True)
            if changes == 0:
                break
            labels.append(new)
        check(changes == 0, "unfinished diagnostic")
        trace = dict(size=size, seeds=record["seeds"], labels=labels)
        save(out / f"trace{size}.json.gz", trace)
        (out / f"profile{size}.txt").write_text(represent(cues, trace, width))
        totals.append(
            dict(
                size=size,
                steps=len(labels) - 1,
                changed=sum(a != b for a, b in zip(first, new, strict=True)),
                active=len(Counter(new)),
                distinct=len(set(map(tuple, labels))),
            )
        )
        check(len(labels) == totals[-1]["distinct"], "cycle")
    write(out / "stability.json", dict(source=signature(info), reports=totals))
    print(totals)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "groups", "out"):
        p.add_argument(name, type=Path)
    extend(**vars(p.parse_args()))
