"""One fixed question per sampled article, run only against a private local model."""
import argparse
from hashlib import file_digest,sha256
import json
from pathlib import Path

from fast_memory import local_reference as local
from . import corpus as c

OPTIONS = dict(local.OPTIONS,num_ctx=8192,num_predict=256,num_thread=3)
INSTRUCTION = ("Beantworte die Frage ausschließlich mit einem zusammenhängenden wörtlichen Ausschnitt "
               "aus dem Text. Kopiere die kürzeste vollständige Antwort exakt. Gib nur diesen Ausschnitt "
               "ohne Einleitung, Anführungszeichen oder Erklärung aus.\n\nText\n")


def sample(rows):
    names = sorted({c.article(r.prompt.context) for r in rows},key=lambda x:c.digest("5233:"+x))[:48]
    return [min((r for r in rows if c.article(r.prompt.context)==name),
                key=lambda r:c.digest(str(r.identity))) for name in names]


def prompt(row):
    return INSTRUCTION+row.prompt.context+"\n\nFrage\n"+row.prompt.question+"\n\nAntwort\n"


def manifest(models):
    path = models/"manifests/registry.ollama.ai/library/qwen2.5-coder/7b"
    record = json.loads(path.read_bytes())
    allowed = {sha256(path.read_bytes()).hexdigest()}
    for layer in [record["config"],*record["layers"]]:
        algo,digest = layer["digest"].split(":")
        c.check(algo=="sha256" and len(digest)==64 and all(t in "0123456789abcdef" for t in digest),
                "bad digest")
        with (models/"blobs"/("sha256-"+digest)).open("rb") as f:
            c.check(file_digest(f,"sha256").hexdigest()==digest,"changed reference weights")
        if layer["mediaType"].endswith("manifest.v2+json"):
            allowed.add(digest)
    return allowed


def run(base,out,models):
    rows = sample(c.read(base,"test"))
    allowed = manifest(models)
    with local.local(models,out) as (port,meta):
        c.check(meta["digest"] in allowed,"unverified model")
        details = dict(model=meta,options=OPTIONS,server=local.request(port,"/api/version"))
        path = out/"settings.json"
        if path.exists():
            c.check(json.loads(path.read_text())==details,"changed reference details")
        else:
            path.write_text(json.dumps(details,indent=2))
        for i,row in enumerate(rows):
            text = prompt(row)
            target = out/f"{row.identity}.json"
            if target.exists():
                item = json.loads(target.read_text())
                c.check(item["prompt"]==c.digest(text) and item["model"]==meta["digest"],"changed request")
            else:
                reply = local.request(port,"/api/generate",dict(model=local.MODEL,prompt=text,stream=False,
                                                               options=OPTIONS,keep_alive="2m"))
                c.check(reply["done"] and reply["model"]==local.MODEL,"incomplete response")
                c.check(reply["prompt_eval_count"]<OPTIONS["num_ctx"]-OPTIONS["num_predict"],"context limit")
                item = dict(prompt=c.digest(text),model=meta["digest"],
                            reply={k:v for k,v in reply.items() if k!="context"})
                tmp = target.with_suffix(".part")
                tmp.write_text(json.dumps(item,indent=2,ensure_ascii=False))
                tmp.replace(target)
            reply = item["reply"]
            print(i+1,reply["done_reason"],reply["prompt_eval_count"],reply["eval_count"],flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--models",type=Path,default=Path.home()/".ollama/models")
    args = p.parse_args()
    run(args.base,args.out,args.models.resolve())
