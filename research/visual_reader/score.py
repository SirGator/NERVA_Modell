"""Join predictions to targets only after the transcripts and answers are sealed."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import numpy as np
from rapidfuzz.distance import Levenshtein as L
from passage_memory import corpus, measure
from .answer import boxes, fields
from .image import read, write, normal, check
from .pages import data


class Bootstrap:
    def __init__(self, groups, seed):
        keys, self.labels = np.unique(groups, return_inverse=True)
        self.n = len(keys)
        self.draws = np.random.default_rng(seed).integers(self.n, size=(2000, self.n))
        self.size = np.bincount(self.labels)[self.draws].sum(1)

    def paired(self, a, b):
        x = np.asarray(a) - np.asarray(b)
        check(x.shape == self.labels.shape, "different pairing")
        stats = np.bincount(self.labels, weights=x)[self.draws].sum(1) / self.size
        return dict(
            mean=float(x.mean()),
            interval=np.quantile(stats, [0.025, 0.975]).tolist(),
            gained=int((x > 0).sum()),
            lost=int((x < 0).sum()),
            same=int((x == 0).sum()),
        )


def page_score(pages, source, meta, index):
    check(set(pages) == set(source), "missing pages")
    cer = Counter()
    changes = Counter()
    for k, page in pages.items():
        text = fields(page)
        expected = source[k]
        check(normal(text) == text, "unexpected whitespace")
        cer.update(
            chars=len(expected),
            edits=L.distance(text, expected),
            exact=int(text == expected),
            folded=L.distance(text.casefold(), expected.casefold()),
            length=len(text),
            pages=1,
        )
        if isinstance(page, dict):
            info = meta[index, k]
            check(info["sha"] == page["sha"], "image mismatch")
            cer.update(page["metrics"])
            cer.update(
                missing_lines=max(0, info["lines"] - page["detected"]),
                extra_lines=max(0, page["detected"] - info["lines"]),
                detected=page["detected"],
                reference_lines=info["lines"],
            )
            prev = 0
            pieces = []
            for row in page["lines"]:
                a, b = row["start"], row["end"]
                left, t, r, d = row["box"]
                check(
                    prev <= a < b <= len(text)
                    and 0 <= left < r <= info["width"]
                    and 0 <= t < d <= info["height"],
                    "bad visual span",
                )
                pieces.append(text[a:b])
                prev = b
            check(" ".join(pieces) == text, "incomplete line mapping")
        for op, i, j in L.editops(expected, text):
            key = (expected[i] if op != "insert" else "", text[j] if op != "delete" else "")
            changes[key] += 1
    return dict(**cer, cer=cer["edits"] / cer["chars"], common_changes=changes.most_common(10))


def results(root, folder, paths, part="test"):
    rows, keys = data(root, part, labels=True)
    truth = read(folder / "original.json")
    check(truth == {v: normal(k) for k, v in keys.items()}, "ground truth changed")
    meta = {(r["face"], r["page"]): r for r in read(folder / "pages.json")}
    questions = read(folder / "questions.json")
    check(
        questions
        == [
            dict(id=r.identity, page=keys[r.prompt.context], question=r.prompt.question)
            for r in rows
        ],
        "changed question",
    )
    check(len({r.identity for r in rows}) == len(rows), "duplicate identity")
    if part == "mlqa":
        from context_memory.external import mlqa

        articles = [r.article for r in mlqa(root, extra=True)]
        bootstrap = Bootstrap(articles, 10145)
    else:
        articles = [corpus.article(r.prompt.context) for r in rows]
        bootstrap = Bootstrap(articles, 10141)
    report = {}
    full = {}
    for tag, location in paths.items():
        path = Path(location)
        index = None if tag == "original" else int(tag.split("_")[1])
        pages = truth if index is None else read(path / "text.json")
        visual = page_score(pages, truth, meta, index)
        source = read(path / "answers.json")
        check(source["choice"] == "join-2-15", "different answer rule")
        predictions = {a["id"]: a for a in source["answers"]}
        check(len(predictions) == len(source["answers"]) == len(rows), "wrong number of responses")
        items = []
        for r in rows:
            a = predictions[r.identity]
            key = keys[r.prompt.context]
            page = pages[key]
            text = fields(page)
            val = a["answer"]
            check(
                a["page"] == key and a["digest"] == sha256(text.encode()).hexdigest(),
                "different page",
            )
            check(
                0 <= a["start"] <= a["end"] <= len(text) and text[a["start"] : a["end"]] == val,
                "missing evidence",
            )
            check(a["boxes"] == boxes(page, a), "wrong evidence box")
            score = measure.credit(val, r.targets) if val else dict(f1=0.0, exact=0, verbatim=0)
            present = any(normal(t) in text and normal(t) != "" for t, _ in r.targets)
            items.append(dict(id=r.identity, answer=val, **score, reference_present=present))
        report[tag] = dict(
            visual=visual,
            n=len(items),
            **{k: float(np.mean([v[k] for v in items])) for k in ("f1", "exact", "verbatim")},
            present=sum(int(v["reference_present"]) for v in items),
            empty=sum(int(not v["answer"]) for v in items),
        )
        full[tag] = items
    for name, items in full.items():
        comp = {}
        keys = ["original"]
        if name.startswith(("visual_", "gamma_")):
            keys.append("reference_" + name.split("_")[1])
        if name.startswith("gamma_"):
            keys.append(name.replace("gamma_", "visual_"))
        if name.startswith("level_"):
            keys.append(name.replace("level_", "visual_"))
        for ref in keys:
            if ref not in full:
                continue
            base = full[ref]
            comp[ref] = {
                k: bootstrap.paired([v[k] for v in items], [v[k] for v in base])
                for k in ("f1", "exact")
            }
            comp[ref]["equal_answers"] = sum(
                a["answer"] == b["answer"] for a, b in zip(items, base, strict=True)
            )
        report[name]["versus"] = comp
        r = report[name]
        print(
            name,
            round(100 * r["visual"]["cer"], 4),
            round(100 * r["f1"], 3),
            round(100 * r["exact"], 3),
            r["present"],
            r["empty"],
            flush=True,
        )
    return dict(n=len(rows), articles=bootstrap.n, results=report), full


def score(root, folder, paths, out, part="test"):
    summary, full = results(root, folder, read(paths), part=part)
    write(out / "report.json", summary)
    write(out / "cases.json", full)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "folder", "paths", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--part", choices=("test", "mlqa"), default="test")
    score(**vars(p.parse_args()))
