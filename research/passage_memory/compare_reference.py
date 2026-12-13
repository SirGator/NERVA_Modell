"""Score the fixed 48 shared questions, retaining non-extractive responses verbatim."""
import argparse
import json
from pathlib import Path
from . import assess, corpus as c, reference


def compare(base,report,answers):
    rows = c.read(base,"test",True)
    cases = reference.sample(rows)
    c.check(len(cases)==48 and len({c.article(r.prompt.context) for r in cases})==48,"bad sample")
    lookup = {r.identity:i for i,r in enumerate(rows)}
    info = json.loads((answers/"settings.json").read_text())
    c.check(info["options"]==reference.OPTIONS,"changed options")
    guesses = []
    incomplete = 0
    for row in cases:
        item = json.loads((answers/f"{row.identity}.json").read_text())
        c.check(item["model"]==info["model"]["digest"] and
                item["prompt"]==c.digest(reference.prompt(row)),"changed reference prompt")
        reply = item["reply"]
        c.check(reply["done"] and reply["model"]==reference.local.MODEL,"invalid model response")
        finished = reply["done_reason"]=="stop"
        incomplete += int(not finished)
        guesses.append(reply["response"] if finished else "")
    results = dict(qwen=assess.summarize(cases,guesses))
    differences = {}
    for name in ("own","semantic"):
        values = json.loads((report/(name+"-full.json")).read_text())
        selected = [values[lookup[r.identity]] for r in cases]
        for r,v in zip(cases,selected,strict=True):
            c.check(r.prompt.context[v["start"]:v["end"]]==v["answer"],"span outside source")
        answers = [v["answer"] for v in selected]
        results[name] = assess.summarize(cases,answers)
        differences[name] = assess.paired_articles(cases,answers,guesses)
    return dict(results=results,questions=len(cases),incomplete=incomplete,minus_qwen=differences,
                ids=[r.identity for r in cases],reference=info["model"]["digest"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base","report","answers","out"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    result = compare(args.base,args.report,args.answers)
    assess.write(args.out,result)
    print(result["results"])
