"""Compare both inputs with two separately trained single-input readers."""

import argparse
from pathlib import Path
import numpy as np
from rapidfuzz.distance import Levenshtein as L
from passage_memory import corpus
from .image import read, write, normal, check
from .pages import data
from .score import Bootstrap, page_score


def intervals(bootstrap, counts, length):
    by_article = np.bincount(bootstrap.labels, weights=counts)
    size = np.bincount(bootstrap.labels, weights=length)
    return np.quantile(
        by_article[bootstrap.draws].sum(1) / size[bootstrap.draws].sum(1), [0.025, 0.975]
    ).tolist()


def comparison(root, folder, paths, fit, level, change, out):
    _, keys = data(root, "test")
    truth = read(folder / "original.json")
    check(truth == {key: normal(t) for t, key in keys.items()}, "changed source")
    meta = {(r["face"], r["page"]): r for r in read(folder / "pages.json")}
    base = read(paths)
    inputs = {"both": fit, "level": level, "change": change}
    development = {}
    for mode, directory in inputs.items():
        spec = read(directory / "fit.json")
        check(
            spec.get("signals", "both") == mode
            and spec["seed"] == 10103
            and len(spec["history"]) == 8
            and spec["params"] == 250025,
            "unknown training",
        )
        best = min(spec["history"], key=lambda e: e["edits"])
        check(spec["chosen"] == best["epoch"], "different selection")
        development[mode] = best
    bootstrap = Bootstrap([corpus.article(t) for t in keys], 10144)
    length = np.array([len(truth[k]) for k in keys.values()])
    results = {}
    for face in (0, 4, 11):
        entries = {}
        control = None
        counts = None
        for mode, directory in inputs.items():
            path = (
                Path(base[f"visual_{face}"]) / "text.json"
                if mode == "both"
                else directory / f"face-{face}.json"
            )
            pages = read(path)
            stats = page_score(pages, truth, meta, face)
            traces = {
                k: (p["detected"], p["metrics"]["spikes"], p["metrics"]["ticks"])
                for k, p in pages.items()
            }
            if mode == "both":
                control = traces
            check(traces == control and stats["clipped"] == 0, "different observation or clipping")
            errors = np.array([L.distance(pages[k]["text"], truth[k]) for k in keys.values()])
            check(int(errors.sum()) == stats["edits"], "different count")
            if counts is None:
                counts = errors
            diff = errors - counts
            entries[mode] = dict(
                edits=stats["edits"],
                cer=stats["cer"],
                exact=stats["exact"],
                improvement_pages=int((diff < 0).sum()),
                worse_pages=int((diff > 0).sum()),
                difference=float(diff.sum() / length.sum()),
                interval=intervals(bootstrap, diff, length),
            )
        results[face] = entries
    write(
        out,
        dict(
            articles=bootstrap.n, chars=int(length.sum()), development=development, results=results
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "folder", "paths", "fit", "level", "change", "out"):
        p.add_argument(name, type=Path)
    comparison(**vars(p.parse_args()))
