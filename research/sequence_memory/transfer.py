"""Small paired German paraphrase test, frozen before querying the systems."""
from collections import Counter
import json
from pathlib import Path
import argparse
from hashlib import sha256, file_digest

from fast_memory import local_reference as ref
from . import data, evaluate as ev


WORLDS = (
    ("Klara", "Timo", "Koffer", "Rucksack", "Halle", "Bonn", "Bremen", "Kiel", "Potsdam", "Emil"),
    ("Oskar", "Nina", "Ball", "Mantel", "Erfurt", "Ulm", "Essen", "Trier", "Bamberg", "Lena"),
    ("Hanna", "Erik", "Brief", "Korb", "Dresden", "Gera", "Mainz", "Passau", "Hannover", "Jan"),
    ("Milan", "Rosa", "Schal", "Ring", "Aachen", "Jena", "Kassel", "Berlin", "Leipzig", "Anna"),
)
CITIES = frozenset(city.casefold() for world in WORLDS for city in world[4:9])
KINDS = ("person", "left", "carried_short", "pair", "missing")
OPTIONS = dict(ref.OPTIONS, num_predict=80)
PROMPT = """Lies die Geschichte in zeitlicher Reihenfolge. Eine Person nimmt getragene Gegenstände auf Reisen mit, bis sie abgelegt werden. Gib den letzten bekannten Ort an. Antworte nur auf die letzte Frage, ohne Erklärung oder Einleitung. Verwende genau das Format der Beispiele.
Wo ist Alex? → Alex ist in Weimar.
Wo ist der Stift? → Der Stift ist in Weimar.
Kurz, Wo ist der Stift? → Weimar.
Wo sind Eva und Ben? → Eva ist in Weimar. Ben ist in Celle.
Wenn der Ort nicht aus der Geschichte hervorgeht, antworte mit Unbekannt.

Geschichte
"""


def cases():
    for index,(a,b,x,y,p,q,r,s,t,missing) in enumerate(WORLDS):
        compact = (
            f"{a} fährt nach {p}.", f"{a} nimmt den {x} mit.",
            f"{b} radelt nach {q}.", f"{b} hebt den {y} auf.",
            f"Nach {r} reist {a}.", f"{a} hinterlegt den {x}.",
            f"{b} behält den {y}.", f"Heute geht {a} nach {s}.",
            f"{b} reist nach {t}.",
        )
        pronoun, other = ("Sie","Er") if index%2==0 else ("Er","Sie")
        prose = (
            f"Die Reise von {a} beginnt in {p}.", f"{pronoun} hat den {x} dabei.",
            f"{b} startet in {q}.", f"{other} nimmt den {y} an sich.",
            f"Als Nächstes erreicht {a} die Stadt {r}.", f"Dort gibt {a} den {x} zur Aufbewahrung ab.",
            f"{b} hat den {y} weiterhin bei sich.", f"Am Abend kommt {a} in {s} an.",
            f"Die Fahrt von {b} endet mit dem {y} in {t}.",
        )
        questions = (
            (f"Wo ist {a} heute?",f"In welcher Stadt hält sich {a} zum Schluss auf?",f"{a} ist in {s}."),
            (f"Wo steckt der {x}?",f"Wo ist der {x} geblieben?",f"Der {x} ist in {r}."),
            (f"Kurz, Wo ist der {y}?",f"Bitte nur den Ort, wo ist der {y} zuletzt?",f"{t}."),
            (f"Wo sind {b} und {a}?",f"Wo sind am Ende {b} und {a}?",f"{b} ist in {t}. {a} ist in {s}."),
            (f"Wo ist {missing}?",f"Wo ist {missing} angekommen?","Unbekannt."),
        )
        for form,story in enumerate((compact,prose)):
            for kind,question in zip(KINDS,questions,strict=True):
                yield index,("compact","free")[form],kind,data.Example(story,question[form],question[2])


def prompt_for(row):
    return PROMPT+"\n".join(row.sentences)+"\nFrage\n"+row.question+"\nAntwort\n"


def judge(row,tokens,cities=CITIES):
    target = data.words(row.answer)
    def places(seq):
        return [w.casefold() for w in seq if w.casefold() in cities]
    unknown = "unbekannt" in [w.casefold() for w in tokens or ()]
    wanted = places(target)
    return dict(exact=tokens==target, locations=tokens is not None and
                places(tokens)==wanted and unknown==(not wanted))


def combine(base,expressions,verbs):
    for model in (expressions,verbs):
        ev.check({k:v for k,v in model.items() if k!="extension"}==base,"different base")
    words = expressions["extension"].copy()
    for word in ("behält","hinterlegt"):
        ev.check(word not in words,"overlapping extensions")
        words[word] = verbs["extension"][word]
    return dict(base,extension=words)


def run_reference(work, rows, models):
    manifest = models/"manifests/registry.ollama.ai/library/qwen2.5-coder/7b"
    checksum = sha256(manifest.read_bytes()).hexdigest()
    datafile = json.loads(manifest.read_bytes())
    allowed = {checksum}
    for layer in [datafile["config"],*datafile["layers"]]:
        algo,digest = layer["digest"].split(":")
        ev.check(algo=="sha256" and len(digest)==64 and all(c in "0123456789abcdef" for c in digest),
                 "invalid digest")
        with (models/"blobs"/("sha256-"+digest)).open("rb") as stream:
            ev.check(file_digest(stream,"sha256").hexdigest()==digest,"changed reference weights")
        if layer["mediaType"].endswith("manifest.v2+json"):
            allowed.add(digest)
    answers = []
    with ref.local(models,work) as (port,meta):
        ev.check(meta["digest"] in allowed,"unverified model")
        details = dict(model=meta,manifest=checksum,options=OPTIONS,server=ref.request(port,"/api/version"))
        path = work/"settings.json"
        if path.exists():
            ev.check(json.loads(path.read_text())==details,"changed reference details")
        else:
            path.write_text(json.dumps(details,indent=2))
        for i,row in enumerate(rows):
            prompt = prompt_for(row)
            target = work/f"{i:02d}.json"
            if target.exists():
                item = json.loads(target.read_text())
                ev.check(item["prompt"]==prompt and item["digest"]==meta["digest"],"changed request")
            else:
                reply = ref.request(port,"/api/generate",dict(model=ref.MODEL,prompt=prompt,stream=False,
                                                              options=OPTIONS,keep_alive="2m"))
                ev.check(reply["done"] and reply["model"]==ref.MODEL,"generation failed")
                item = dict(digest=meta["digest"],prompt=prompt,
                            reply={k:v for k,v in reply.items() if k!="context"})
                tmp = target.with_suffix(".part")
                tmp.write_text(json.dumps(item,indent=2,ensure_ascii=False))
                tmp.replace(target)
            reply = item["reply"]
            answers.append(data.words(reply["response"]) if reply["done_reason"]=="stop" else None)
            print(i, reply["done_reason"], flush=True)
    return answers


def run(binary,checkpoints,out,models):
    dataset = list(cases())
    rows = [row for *_,row in dataset]
    base = checkpoints/"model.json"
    combined = combine(*(ev.load(checkpoints/name)[0] for name in
                         ("model.json","expressions-48.json","meaning-2.json")))
    output = out/"combined.json"
    if output.exists():
        ev.check(ev.load(output)[0]==combined,"changed combined weights")
    else:
        output.write_text(json.dumps(combined,ensure_ascii=False,allow_nan=False,separators=(",",":")))
    predictions = {label:ev.native(binary,path,rows,"full",ev.load(path)[0])
                   for label,path in (("base",base),("combined",output))}
    predictions["qwen"] = run_reference(out,rows,models)
    scores = {}
    detail = []
    for label,actual in predictions.items():
        scores[label] = {}
        for (index,style,kind,row),tokens in zip(dataset,actual,strict=True):
            metrics = judge(row,tokens)
            scores[label].setdefault(style,Counter()).update(dict(total=1,**metrics))
            detail.append(dict(model=label,index=index,style=style,kind=kind,tokens=tokens,
                               answer=row.answer,**metrics))
    with (out/"report.json").open("x") as f:
        json.dump(dict(results=scores,detail=detail),f,indent=2,ensure_ascii=False)
    print(json.dumps(scores))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("checkpoints",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--models",type=Path,default=Path.home()/".ollama/models")
    args = parser.parse_args()
    run(args.binary.resolve(),args.checkpoints,args.out,args.models.resolve())
