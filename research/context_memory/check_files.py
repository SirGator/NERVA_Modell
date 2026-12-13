"""Cross-check evenly spaced sealed answers through the ordinary direct file reader."""
import argparse
from pathlib import Path
import tempfile

from document_memory import corpus as docs, library
from passage_memory import corpus as c, encode
from . import ask, pairs


def check(representation,model,original,weights,learned,plan,prompts,blind,brief=None,count=16,
          edges=False,shared=False):
    rows = docs.read(prompts)
    frozen = docs.read(blind/"decisions.json")
    c.check(len(frozen)==len(rows) and 1 <= count <= len(rows),"invalid comparison size")
    encoder = encode.Encoder(representation)
    vectors = library.Vectors(encoder,None)
    sample = {(2*j+1)*len(rows)//(2*count) for j in range(count)}
    boundary = {i for i,(_,q) in enumerate(rows) if q!=q.strip()} if edges else set()
    overrides = set()
    if shared:
        modes = docs.read(blind/"audit.json")["modes"]
        key = modes["selected"] if brief else modes.get("default",modes["selected"])
        for i,row in enumerate(frozen):
            outputs = row["outputs"]
            if outputs["first"]==outputs["second"] and outputs["first"]!=outputs[key]:
                overrides.add(i)
    changes = [0,0,0]
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"Quelle.txt"
        for i in sorted(sample|boundary|overrides):
            text,q = rows[i]
            expected = frozen[i]
            c.check(pairs.address(c.Input(text,q))==expected["key"],"different inputs")
            path.write_bytes(text.encode("utf-8"))
            src = ask.Source([path],vectors,original,weights,None,direct=True)
            reader = ask.Answer(src,encoder,model,original,weights,learned,plan,style=brief)
            actual, = ask.questions([q])
            result = reader.ask(actual,prefer_shared=shared)
            wanted = expected["outputs"][reader.key]
            if shared:
                c.check(result["joint_candidate"]==wanted["answer"] and
                        result["agreement"]["changed"]==(i in overrides),"incorrect override")
                if i in overrides:
                    wanted = expected["outputs"]["first"]
            where, = result["locations"]
            c.check(result["answer"]==wanted["answer"] and
                    (where["start"],where["end"])==(wanted["start"],wanted["end"]) and
                    result["readers"]==[expected["outputs"][k]["answer"] for k in ("first","second")],
                    f"direct file differs from sealed answer at index {i}")
            if i in boundary:
                stripped = reader.ask(q.strip(),prefer_shared=shared)
                for j,(a,b) in enumerate(zip([*result["readers"],result["answer"]],
                                             [*stripped["readers"],stripped["answer"]],strict=True)):
                    changes[j] += int(a!=b)
    vectors.close()
    print(reader.key,len(rows),len(sample|boundary|overrides),"matched",len(overrides),"overrides",len(boundary),"edges",
          changes,"changed by trimming",flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("representation","model","original","weights","learned","plan","prompts","blind"):
        p.add_argument(name,type=Path)
    p.add_argument("--brief",type=Path)
    p.add_argument("--count",type=int,default=16)
    p.add_argument("--edges",action="store_true",help="Include every question with outer whitespace.")
    p.add_argument("--shared",action="store_true",help="Compare the optional shared rule and every override.")
    check(**vars(p.parse_args()))
