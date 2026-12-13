"""Use the previous reference prompt and model on a fixed unseen review sample."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, signature
from revision_memory.reference import prompt, run_items
from .corpus import DOMAINS, inputs


def open_sample(data):
    seen = set()
    sample = []
    x = inputs(None, data, "reviews")
    for d in DOMAINS:
        group = []
        for q in sorted(
            (v for v in x if v["domain"] == d), key=lambda v: signature([22019, v["key"]])
        ):
            if q["group"] not in seen and len(prompt(q).encode()) <= 3400:
                group.append(q)
                seen.add(q["group"])
            if len(group) == 20:
                break
        check(len(group) == 20, "not enough distinct reviews")
        sample.extend(group)
    return sample


def run(data, models, out):
    run_items(open_sample(data), models, out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "models", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
