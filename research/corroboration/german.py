"""Audit provenance and earlier fluency judgements under English-only calibration."""

import argparse
from pathlib import Path
from answer_memory import corpus, review
from capability_lab.experiment import check, signature, save
from .text_model import Observer, tokens
from .pairs import pairs, votes
from .field import channel, training
from .synapses import learn, probe, advantage
from .evaluate import write, read


def calibrate(binary, root, model):
    rows = pairs(root)
    m = read(model / "probabilities.json")
    check(m["inputs"] == signature([(p.text, p.hypothesis) for p in rows]), "pair mismatch")
    obs = {k: channel(v) for k, v in m["outputs"].items()}
    lessons = training(votes(root), sorted(obs), obs)
    (weights,) = learn(binary, [(20, lessons)])
    return weights


def window(tok, doc, excerpt, claim):
    whole = tok.encode(doc, claim)
    if len(whole.ids) <= 512:
        return doc, False
    key = doc.find(excerpt)
    check(key >= 0, "missing German span")
    offsets = tok.encode(doc, add_special_tokens=False).offsets
    i = next(i for i, (_, b) in enumerate(offsets) if b > key)
    j = 1 + max(i for i, (a, _) in enumerate(offsets) if a < key + len(excerpt))
    limit = 512 - len(tok.encode("", claim).ids)
    check(j - i <= limit, "claim and source too long")
    for count in range(limit, j - i - 1, -1):
        left = max(0, min(len(offsets) - count, (i + j - count) // 2))
        part = doc[offsets[left][0] : offsets[left + count - 1][1]]
        if excerpt in part and len(tok.encode(part, claim).ids) <= 512:
            return part, True
    raise ValueError("unusable evidence window")


def cases(tok, raw, base, blind, prior):
    rows = corpus.german(raw, base, "test", labels=True, contexts=True)
    ref = review.reference(prior, "real", rows)
    writers = {w["key"]: w["sentence"] for w in read(blind / "real" / "both-11701.json")["items"]}
    items = []
    for i, r in enumerate(rows):
        other = next(a for a in rows[i + 1 :] + rows[:i] if a.group != r.group)
        for tag, source, sentence in [
            ("assigned", r, r.target),
            ("other", other, r.target),
            ("writer", r, writers[r.key]),
            ("qwen", r, ref[r.key]),
        ]:
            doc = source.contexts[0]
            text, cut = window(tok, doc, source.prompt.evidence[0], sentence)
            items.append(
                dict(key=r.key, tag=tag, cut=cut, claim=sentence, text=text, origin=source.key)
            )
    return items


def review_table(raw, base, blind, prior, ratings):
    picked, packet = review.sample("real", raw, base, None, None, blind, prior)
    marks = read(ratings)["real"]
    review.assess("real", picked, packet, marks)
    scores = {}
    for row, v in zip(picked, marks["marks"], strict=True):
        if review.switched(row.key):
            v = v[2:] + v[:2]
        scores[row.key] = dict(writer=v[:2], qwen=v[2:])
    return scores


def run(binary, root, source, model, raw, base, blind, prior, ratings, out, device, prepare):
    items = cases(tokens(model), raw, base, blind, prior)
    judges = review_table(raw, base, blind, prior, ratings)
    print(
        "counts",
        len(items),
        len(judges),
        sum(r["cut"] for r in items),
        sum(not r["claim"].strip() for r in items),
        flush=True,
    )
    if prepare:
        return
    state = calibrate(binary, root, source)
    write(out / "calibration.json", state)
    batch = [(r["text"], r["claim"]) for r in items if r["claim"].strip()]
    predictions = Observer(model, device).predict(batch)
    signals = [channel(v) for v in predictions]
    (result,) = probe(binary, [(state["weights"], signals)])
    values = iter(zip(predictions, result["volts"], strict=True))
    stats = {}
    for r in items:
        bit = r["claim"].strip()
        if bit:
            v, w = next(values)
            r.update(probs=v, volts=w, raw=bool(channel(v)[0][1]), learned=advantage(w) > 0)
        else:
            r.update(raw=False, learned=False)
    check(next(values, None) is None, "leftover")
    save(out / "german.json.gz", items)
    for name in ("assigned", "other", "writer", "qwen"):
        rows = [r for r in items if r["tag"] == name]
        d = stats[name] = dict(
            total=len(rows),
            empty=sum(not r["claim"].strip() for r in rows),
            cut=sum(r["cut"] for r in rows),
        )
        for mode in ("raw", "learned"):
            s = d[mode] = dict(supported=sum(r[mode] for r in rows))
            if name in ("writer", "qwen"):
                chosen = [(r[mode], judges[r["key"]][name]) for r in rows if r["key"] in judges]
                s["reviewed"] = len(chosen)
                s["accepted"] = sum(y for y, _ in chosen)
                s["accepted_good"] = sum(y and m == "11" for y, m in chosen)
                s["accepted_meaning"] = sum(y and m[1] == "1" for y, m in chosen)
                s["good"] = sum(m == "11" for _, m in chosen)
    write(out / "german.json", stats)
    print(stats["assigned"], stats["other"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in (
        "binary",
        "root",
        "source",
        "model",
        "raw",
        "base",
        "blind",
        "prior",
        "ratings",
        "out",
    ):
        p.add_argument(name, type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    p.add_argument("--prepare", action="store_true")
    run(**vars(p.parse_args()))
