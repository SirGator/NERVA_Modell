"""Teach extra input words from demonstrations while keeping all existing vectors."""
import argparse
import json
from pathlib import Path
import unicodedata

from . import data, evaluate


def lessons(lines,model):
    rows = []
    vocab = set(model["vocabulary"][4:])
    for number,line in enumerate(lines,1):
        try:
            item = json.loads(line)
            if set(item)!={"sentences","question","answer"} or not isinstance(item["sentences"],list):
                raise ValueError("expected sentences, question, answer")
            text = [*item["sentences"],item["question"],item["answer"]]
            if not all(isinstance(s,str) and data.words(s) for s in text):
                raise ValueError("each entry must be nonempty text")
            *history,question,answer = [unicodedata.normalize("NFC",s.strip()) for s in text]
            if not 1<=len(history)<=128 or not question.endswith("?"):
                raise ValueError("expected 1 to 128 statements and a question")
            row = data.Example(tuple(history),question,answer)
            request = row.request()
            tokens = data.words(answer)
            addresses = evaluate.entries(request)
            if (max(map(len,[*request["sentences"],request["question"]]))>128 or
                    len(addresses)+len(model["vocabulary"])>256 or len(tokens)>=24 or
                    any(len(w.encode())>256 for w in addresses)):
                raise ValueError("lesson too large")
            if set(tokens)-set(addresses)-vocab:
                raise ValueError("answer contains a word that cannot be emitted or copied")
            rows.append(row)
        except (ValueError,TypeError,KeyError) as error:
            raise ValueError(f"line {number}: {error}") from error
    if not rows:
        raise ValueError("empty lesson file")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint",type=Path)
    parser.add_argument("examples",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("words",nargs="+")
    args = parser.parse_args()
    base,_ = evaluate.load(args.checkpoint)
    try:
        if args.out.exists():
            raise ValueError("choose a new output file")
        with args.examples.open(encoding="utf-8") as lines:
            rows = lessons(lines,base)
        from . import adapt
        adapt.torch.set_num_threads(3)
        new,loss = adapt.fit(base,rows,only=[unicodedata.normalize("NFC",w) for w in args.words])
        adapt.save(args.out,new)
        print(f"{len(rows)} Beispiele, Verlust im ersten Schritt {loss[0]:.4f}, zuletzt {loss[-1]:.4f}")
    except (OSError,ValueError) as error:
        parser.error(str(error))


if __name__=="__main__":
    main()
