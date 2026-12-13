"""Fresh hand-written contrast set after the reference and prefix experiments."""
import argparse
from collections import Counter
import json
from pathlib import Path

from . import data, evaluate as ev, transfer


STORIES = (
    (
        "Luis startet in Bremen. Ina fährt nach Mainz. Die Reise von Alina beginnt in Passau. "
        "Sie nimmt den Koffer mit. Sie erreicht die Stadt Kiel. Sie hinterlegt den Koffer. "
        "Sie fährt nach Ulm. Luis geht nach Jena.",
        "Von Bremen aus macht sich Luis auf den Weg. Ina ist nach Mainz gefahren. "
        "Alina ist zunächst in Passau. Sie hat einen Koffer im Gepäck. In Kiel legt Alina einen Zwischenstopp ein. "
        "Den Koffer lässt sie dort im Schließfach. Sie fährt allein weiter nach Ulm. Luis landet schließlich in Jena.",
        (
            ("Wo ist Ina?", "Wo ist Ina zuletzt gewesen?", "Ina ist in Mainz."),
            ("Wo ist der Koffer?", "In welcher Stadt steht der Koffer noch?", "Der Koffer ist in Kiel."),
            ("Kurz, Wo ist Alina?", "Nur die Stadt bitte, wo ist Alina jetzt?", "Ulm."),
            ("Wo ist Luis?", "Wo ist Luis zum Schluss gelandet?", "Luis ist in Jena."),
            ("Wo sind Alina und Ina?", "Wo halten sich Alina und Ina jetzt auf?", "Alina ist in Ulm. Ina ist in Mainz."),
        ),
    ),(
        "Die Reise von Ron beginnt in Berlin. Paula startet in Bonn. Lutz startet in Trier. "
        "Er hebt den Ring auf. Er kommt in Essen an. Er behält den Ring. Er reist nach Erfurt. "
        "Nach Aachen reist Paula.",
        "Ron befindet sich in Berlin. Paula bricht von Bonn auf. Lutz ist in Trier unterwegs. "
        "Dort findet er einen Ring und steckt ihn ein. Er kommt zuerst nach Essen. "
        "Den Ring trägt er weiter bei sich. Danach gelangt Lutz nach Erfurt. Paulas Ziel ist Aachen und sie ist jetzt da.",
        (
            ("Wo ist der Ring?", "Wo befindet sich der gefundene Ring nun?", "Der Ring ist in Erfurt."),
            ("Wo befindet sich Paula?", "An welchem Ziel ist Paula eingetroffen?", "Paula ist in Aachen."),
            ("Wo ist Ron?", "Wo war Ron bei seiner letzten Erwähnung?", "Ron ist in Berlin."),
            ("Kurz, Wo ist Lutz?", "Nur den Ortsnamen, wo steckt Lutz am Schluss?", "Erfurt."),
            ("Wo sind Ron und Paula?", "Wie heißen die letzten Aufenthaltsorte von Ron und Paula?", "Ron ist in Berlin. Paula ist in Aachen."),
        ),
    ),(
        "Nora fährt nach Gera. Sie nimmt den Mantel mit. Sie geht nach Hamburg. Sie legt den Mantel ab. "
        "Tara startet in Kassel. Deniz startet in Leipzig. Er geht nach Dresden. Nora fährt nach Halle.",
        "Nora trifft in Gera ein. Sie nimmt einen Mantel auf die Reise mit. Weiter geht es für sie nach Hamburg. "
        "Der Mantel bleibt in Hamburg zurück. Tara ist in Kassel zu Hause geblieben. Deniz war erst in Leipzig. "
        "Jetzt ist er schon in Dresden. Unterdessen ist Nora in Halle eingetroffen.",
        (
            ("Wo ist der Mantel geblieben?", "Wo hat Nora den Mantel gelassen?", "Der Mantel ist in Hamburg."),
            ("Wo ist Deniz?", "In welcher Stadt finden wir Deniz inzwischen?", "Deniz ist in Dresden."),
            ("Nur der Ort, Wo ist Tara?", "Ein Ortsname genügt, wo ist Tara geblieben?", "Kassel."),
            ("Wo ist Nora?", "Wo befindet sich Nora inzwischen?", "Nora ist in Halle."),
            ("Wo sind Tara und Deniz?", "Wo befinden sich jetzt Tara und Deniz?", "Tara ist in Kassel. Deniz ist in Dresden."),
        ),
    ),(
        "Pia startet in Potsdam. Die Reise von Till beginnt in Rostock. "
        "Mara startet in Bamberg. Sie trägt den Ball. Sie kommt in Hannover an. "
        "Till fährt nach Köln. Er nimmt den Brief mit. Er fährt nach Lübeck.",
        "Pia wartet in Potsdam. In Rostock steigt Till in den Zug. Mara ist in Bamberg. "
        "Bei ihr ist ein Ball. Sie kommt samt Ball in Hannover an. Till steigt in Köln aus. "
        "Er nimmt dort einen Brief an sich. Mit diesem Brief geht seine Fahrt bis nach Lübeck.",
        (
            ("Wo ist der Ball?", "Wo steckt Maras Ball?", "Der Ball ist in Hannover."),
            ("Wo ist der Brief?", "An welchem Ort ist der Brief angekommen?", "Der Brief ist in Lübeck."),
            ("Wo ist Pia?", "In welcher Stadt wartet Pia?", "Pia ist in Potsdam."),
            ("Kurz, Wo ist Till?", "Nur den Ort, wohin ist Till zuletzt gelangt?", "Lübeck."),
            ("Wo sind Till und Mara?", "Wo soll ich Till und Mara nun suchen?", "Till ist in Lübeck. Mara ist in Hannover."),
        ),
    ),
)
CITIES = transfer.CITIES | {"hamburg","rostock","köln","lübeck"}


def cases():
    for index,(short,long,questions) in enumerate(STORIES):
        for style,text in enumerate((short,long)):
            statements = tuple(s+"." for s in text[:-1].split(". "))
            for q in questions:
                yield index,("mixed","everyday")[style],data.Example(statements,q[style],q[2])


def run(binary,before,after,work,models):
    dataset = list(cases())
    rows = [r for _,_,r in dataset]
    for row in rows:
        ev.check(row.answer.split()[-1][:-1].casefold() in CITIES,"unknown location")
    predictions = {label:ev.native(binary,path,rows,"full",ev.load(path)[0])
                   for label,path in (("before",before),("after",after))}
    predictions["qwen"] = transfer.run_reference(work,rows,models)
    scores = {}
    detail = []
    for label,actual in predictions.items():
        scores[label] = {}
        for (index,style,row),tokens in zip(dataset,actual,strict=True):
            metrics = transfer.judge(row,tokens,CITIES)
            scores[label].setdefault(style,Counter()).update(dict(total=1,**metrics))
            detail.append(dict(model=label,index=index,style=style,tokens=tokens,question=row.question,
                               answer=row.answer,**metrics))
    with (work/"report.json").open("x") as f:
        json.dump(dict(results=scores,detail=detail),f,indent=2,ensure_ascii=False)
    print(json.dumps(scores))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","before","after","work"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--models",type=Path,default=Path.home()/".ollama/models")
    args = parser.parse_args()
    run(args.binary.resolve(),args.before,args.after,args.work,args.models.resolve())
