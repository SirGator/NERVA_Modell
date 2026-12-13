"""Descriptive comparison only on the 48 existing shared GermanQuAD cases."""
import argparse
from pathlib import Path

from passage_memory import corpus as c, measure, reference
from document_memory import corpus as docs
from . import pairs, score


def compare(base, questions, blind, answers):
    rows = c.read(base,"test",True)
    cases = reference.sample(rows)
    positions = {row.identity:i for i,row in enumerate(rows)}
    inputs = docs.read(questions)
    records = docs.read(blind/"decisions.json")
    key = docs.read(blind/"audit.json")["modes"]["selected"]
    info = docs.read(answers/"settings.json")
    c.check(info["options"]==reference.OPTIONS,"different reference options")
    labels,credits = [],{k:[] for k in ("first","second","selected","qwen")}
    quoted = 0
    for row in cases:
        j = positions[row.identity]
        text,q = inputs[j]
        prompt = c.Input(text,q)
        task = c.Example(row.identity,prompt,())
        item = docs.read(answers/f"{row.identity}.json")
        c.check(q==row.prompt.question and item["model"]==info["model"]["digest"] and
                item["prompt"]==c.digest(reference.prompt(task)) and
                records[j]["key"]==pairs.address(prompt),"different question or source")
        reply = item["reply"]
        c.check(reply["done"] and reply["model"] == reference.local.MODEL,"invalid generation")
        output = reply["response"] if reply["done_reason"]=="stop" else ""
        quoted += int(bool(output) and output in text)
        labels.append(c.article(row.prompt.context))
        credits["qwen"].append(measure.credit(output,row.targets))
        for name,method in [("first","first"),("second","second"),("selected",key)]:
            v = records[j]["outputs"][method]
            c.check(text[v["start"]:v["end"]]==v["answer"],"different quote")
            credits[name].append(measure.credit(v["answer"],row.targets))
    c.check(len(set(labels))==len(cases)==48,"changed sample")
    return dict(n=len(cases),method=key,reference=info["model"]["digest"],quoted=quoted,
                results={k:measure.mean(vals) for k,vals in credits.items()},
                vs_reference=score.paired(labels,credits["selected"],credits["qwen"]),
                vs_first=score.paired(labels,credits["selected"],credits["first"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","questions","blind","answers","out"):
        p.add_argument(name,type=Path)
    args = vars(p.parse_args())
    out = args.pop("out")
    result = compare(**args)
    docs.write(out,result)
    print(result["results"])
