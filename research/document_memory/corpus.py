"""Split reading tests into a shuffled bank, anonymous probes and a separate scoring key."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import random
import time

import numpy as np

from passage_memory import corpus as c, encode

XQUAD = "990b5d746746ed65ed4702ea5f35f99ffa4e2f1c390c07d003642acd937916f9"
REVISION = "7d30520c717524000f0d9d2f9c10a069acd9d285"


@dataclass(frozen=True)
class Case:
    key: str
    title: str
    text: str
    question: str
    targets: tuple


def load(base, xquad, part, labels=False):
    cases = []
    if part == "xquad":
        c.verify(xquad, XQUAD)
        for article in json.loads(xquad.read_bytes())["data"]:
            for passage in article["paragraphs"]:
                for item in passage["qas"]:
                    gold = tuple((v["text"],v["answer_start"]) for v in item["answers"]) if labels else ()
                    cases.append(Case("x"+item["id"],article["title"],passage["context"],item["question"],gold))
    else:
        for r in c.read(base, part, labels):
            cases.append(Case("g"+str(r.identity),c.article(r.prompt.context),
                              r.prompt.context,r.prompt.question,r.targets))
    c.check(len({v.key for v in cases}) == len(cases),"duplicate case")
    if labels:
        c.check(all(v.targets and all(v.text[a:a+len(s)]==s for s,a in v.targets)
                    for v in cases),"incorrect answer offsets")
    return cases


def write(path, data):
    tmp = path.with_suffix(path.suffix+".part")
    c.check(not path.exists(), "refusing to overwrite "+str(path))
    with tmp.open("x", encoding="utf-8") as file:
        json.dump(data,file,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    tmp.rename(path)


def read(path):
    return json.loads(path.read_bytes())


def question_order(cases):
    return sorted(cases,key=lambda v:c.digest("7100:"+v.key))


def prepare(base, xquad, out):
    sets = {k:load(base,xquad,k) for k in ("fit","dev","test","xquad")}
    texts = {k:{v.text for v in rows} for k,rows in sets.items()}
    normalized = {k:{" ".join(v.question.casefold().split()) for v in rows} for k,rows in sets.items()}
    counts = {}
    for k,rows in sets.items():
        counts[k] = dict(questions=len(rows),passages=len(texts[k]),
                         distinct_questions=len(normalized[k]),articles=len({r.title for r in rows}))
        for j in sets:
            if j<k:
                c.check(not texts[k]&texts[j],"overlapping passages")
                c.check(not normalized[k]&normalized[j],"overlapping questions")
    c.check([len(sets[x]) for x in sets]==[10541,977,2204,1190],"wrong splits")
    banks = [texts["fit"],texts["fit"]|texts["dev"],set.union(*texts.values())]
    c.check(list(map(len,banks))==[2322,2540,3254],"wrong bank sizes")
    for bank,kind in zip(banks,["fit","dev","mixed"],strict=True):
        write(out/(kind+"-bank.json"), sorted(bank,key=c.digest))
    sample = random.Random(7101).sample(sorted(sets["fit"],key=lambda v:v.key),1024)
    write(out/"lessons.json", [[v.question,c.digest(v.text)] for v in sample])
    for k in ("dev","test","xquad"):
        write(out/(k+"-questions.json"),[v.question for v in question_order(sets[k])])
    write(out/"counts.json",counts)
    print(counts,flush=True)


def embed(base,xquad,old,out):
    gathered = [v for k in ("fit","dev","test","xquad") for v in load(base,xquad,k)]
    texts = sorted({s for row in gathered for s in (row.text,row.question)},key=c.digest)
    start = time.perf_counter()
    encoder = None
    out.mkdir()
    known = 0
    for i,text in enumerate(texts,1):
        target = encode.cache(out,text)
        source = encode.cache(old,text) if old else None
        if source and source.is_file():
            vector = np.load(source,allow_pickle=False)
            known += 1
        else:
            if encoder is None:
                encoder = encode.Encoder(base/"representation",threads=2)
            vector = encoder(text)
        c.check(vector.dtype == np.float16 and vector.shape == (len(c.words(text)),384)
                and np.isfinite(vector).all(), "bad vectors")
        with target.open("xb") as file:
            np.save(file,vector,allow_pickle=False)
        if i%2000==0 or i==len(texts):
            print(i,known,len(texts),round(time.perf_counter()-start,1),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base","xquad","out"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--old",type=Path)
    args = parser.parse_args()
    prepare(args.base,args.xquad,args.out)
    embed(args.base,args.xquad,args.old,args.out/"vectors")
