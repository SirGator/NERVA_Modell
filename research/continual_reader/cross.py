"""Cross the two trained readouts, without a new choice of policy."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save
from corroboration.evaluate import read as load, write
from role_feedback.assessment import paired, simple, summarize
from role_feedback.corpus import fingerprint
from .corpus import LANGUAGES, sample
from .inference import resumed, interpret


def predict(binary, data, stored, direct, local, out):
    info, di, dr = resumed(stored, direct)
    other, li, lr = resumed(stored, local)
    check(
        other == info
        and load(direct / "training.json")["method"] == "direct"
        and load(local / "training.json")["method"] == "local",
        "invalid intervention",
    )
    del other
    parts = {}
    for lang in LANGUAGES:
        lines, _ = sample(data, lang, "test")
        parts[lang] = dict(inputs=fingerprint(lines))
        for key, a, b in (("DL", di, lr), ("LD", li, dr)):
            parts[lang][key] = interpret(binary, lines, info, a, b)[0]
            print(lang, key, len(lines), flush=True)
    save(out / "hybrids.json.gz", dict(names=info["intents"], parts=parts))


def consistency(answers):
    for first, last, combo in (("DD", "LL", "DL"), ("LL", "DD", "LD")):
        for x, y, z in zip(answers[first], answers[last], answers[combo], strict=True):
            check(z[0] == x[0] and (x[0] != y[0] or z == y), "intervention changed unrelated step")


def contrasts(hits, groups):
    vals = {k: int(v[:, 0].sum()) for k, v in hits.items()}
    effect = {
        a + " vs " + b: paired(hits[a], hits[b], groups)
        for a, b in (("LD", "DD"), ("LL", "DL"), ("DL", "DD"), ("LL", "LD"), ("LL", "routed"))
    }
    return dict(
        n=len(groups),
        counts=vals,
        difference=effect,
        interaction=vals["LL"] + vals["DD"] - vals["LD"] - vals["DL"],
    )


def assess(data, lang, source, other, direct, local, out):
    stored = read(out / "hybrids.json.gz")
    info = {
        k: read(folder / "answers.json.gz")
        for k, folder in (("old", source), ("new", other), ("DD", direct), ("LL", local))
    }
    names = stored["names"]
    check(all(d["names"] == names for d in info.values()), "changed labels")
    report = {}
    scores = {}
    qs = {}
    for k in LANGUAGES:
        lines, truth = sample(data, k, "test", True)
        qs[k] = lines
        hybrid = stored["parts"][k]
        records = {j: v["parts"][k + "_test"] for j, v in info.items()}
        fp = fingerprint(lines)
        check(
            hybrid["inputs"] == fp and all(d["inputs"] == fp for d in records.values()),
            "changed ordering",
        )
        answers = {j: records[j]["rows"] for j in ("DD", "LL")}
        answers.update({j: hybrid[j] for j in ("DL", "LD")})
        answers["routed"] = records["old" if k == lang else "new"]["rows"]
        consistency(answers)
        hits = {j: summarize(lines, a, truth, names) for j, a in answers.items()}
        scores[k] = hits
        report[k] = contrasts(hits, [q.group for q in lines])
        report[k]["metrics"] = {j: simple(v) for j, v in hits.items()}
        report[k]["changed_intent"] = sum(
            x[0] != y[0] for x, y in zip(answers["DD"], answers["LL"], strict=True)
        )
    index = {q.key: i for i, q in enumerate(qs["en"])}
    ids = [index[q.key] for q in qs["de"]]
    joint = {j: (a[:, 0] * scores["en"][j][ids, 0])[:, None] for j, a in scores["de"].items()}
    report["paired"] = contrasts(joint, [q.group for q in qs["de"]])
    for k, v in report.items():
        print(k, v["counts"], v["interaction"])
    write(out / "cross.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, params in (
        (predict, "binary data stored direct local out"),
        (assess, "data lang source other direct local out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in params.split():
            if k == "lang":
                cmd.add_argument(k, choices=LANGUAGES)
            else:
                cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
