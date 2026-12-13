"""Join the order readout, learned forms and optional bilingual reader."""

from unicodedata import normalize

from capability_lab.experiment import check, read, signature
from continual_reader.boundaries import automatic
from continual_reader.index import infer
from corroboration.evaluate import read as load
from role_feedback.ask import parse_text
from .corpus import frame
from .order import display, structure
from .phrases import Speaker


def concept(item):
    if item is None:
        return None
    return (
        item["service"],
        tuple(item["actions"]),
        tuple(sorted((k, normalize("NFC", v).casefold()) for k, v in item["slots"])),
    )


class Reader:
    def __init__(self, binary, folder):
        self.binary = binary
        self.folder = folder
        bank = read(folder / "boundaries.json.gz")
        check(
            bank["previous"] == load(folder / "selection.json")["previous"],
            "Falscher Zeichenleser.",
        )
        self.boundaries = bank["after"]

    def decode(self, texts, langs):
        docs = []
        for start in range(0, len(texts), 2400):
            lines = [parse_text(t, key=str(i)) for i, t in enumerate(texts[start : start + 2400])]
            check(all(len(q.terms) <= 256 for q in lines), "Höchstens 256 Wörter und Satzzeichen.")
            lines = automatic(self.binary, lines, self.boundaries)
            check(all(len(q.terms) <= 256 for q in lines), "Höchstens 256 Wörter und Satzzeichen.")
            _, batch = infer(self.binary, self.folder, lines, "after")
            docs.extend(batch)
        return [
            frame(lang, "mtop", [doc["intent"]], [(v["role"], v["text"]) for v in doc["arguments"]])
            if doc["intent"]
            else None
            for lang, doc in zip(langs, docs, strict=True)
        ]


def alternatives(speaker, f, path, kind):
    common = speaker.common(structure(f))
    return [
        dict(method=name, order=order, **speaker.say(f, order, style, True))
        for name, order, style in (
            ("chosen", path, kind),
            ("pieces", path, "pieces"),
            ("common", common, kind),
        )
    ]


def decide(options, item, lookup):
    index = 0
    for i, option in enumerate(options):
        text = option["text"]
        other = lookup.get(text) if text else None
        option["read"] = other
        option["match"] = other is not None and concept(other) == concept(item)
        if option["match"] and not options[index]["match"]:
            index = i
    return index


class Writer:
    def __init__(self, binary, study, static, history):
        policy = load(study / "policy.json")
        self.binary = binary
        self.policy = policy["choices"]
        self.paths = dict(static=static, history=history)
        self.nets = policy["nets"]
        self.plans = {}
        words = read(study / "words.json.gz")
        check(signature(words) == policy["words"], "Falscher Formenspeicher.")
        self.speaker = Speaker(words)

    def plan(self, mode):
        if mode not in self.plans:
            net = read(self.paths[mode] / "plan.json.gz")
            check(net["mode"] == mode and signature(net) == self.nets[mode], "Falsche Gewichte.")
            self.plans[mode] = net
        return self.plans[mode]

    def write(self, items, reader=None):
        output = [dict(frame=f, options=[], selected=None) for f in items]
        for mode in self.paths:
            ids = [
                j
                for j, f in enumerate(items)
                if f is not None and len(f["slots"]) <= 9 and self.policy[f["source"]][0] == mode
            ]
            if not ids:
                continue
            steps, _ = display(self.binary, self.plan(mode), [items[j] for j in ids])
            for i, step in zip(ids, steps, strict=True):
                item = items[i]
                kind = self.policy[item["source"]][1]
                options = alternatives(self.speaker, item, step["long"], kind)
                output[i].update(options=options, selected=0, mode=mode)
        if reader is not None:
            rows = [r for r in output if r["options"] and r["frame"]["source"] != "sgd"]
            # The reader is language-independent. The language only labels the returned frame.
            texts = list(dict.fromkeys(q["text"] for r in rows for q in r["options"] if q["text"]))
            lookup = dict(zip(texts, reader.decode(texts, ["mtop"] * len(texts)), strict=True))
            for r in rows:
                r["selected"] = decide(r["options"], r["frame"], lookup)
        return output


def result(doc, index=None):
    if index is None:
        index = doc["selected"]
    if not doc["options"]:
        return dict(text="", trace=[], origin="absent", read=None, match=False)
    return doc["options"][index]
