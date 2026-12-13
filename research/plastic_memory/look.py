"""Aus einem Hinweis das nächste sichtbare Feld wählen und den Inhalt deuten."""
import argparse
from pathlib import Path

from . import exploration, focus, noise


def demo(binary, seed, context, disturbance):
    task,tests,known = focus.environment(seed)
    learning = noise.distort(task,seed,disturbance)
    trained = focus.call(binary,"plastic",dict(rate="fast_pairs",**learning))
    weights = trained["blocks"][0]["weights"]
    motor = focus.plan(binary,weights)
    choice = motor["actions"][context]
    print(f"Kontext {context} nach 256 Beobachtungen. Die drei Felder sind verdeckt.")
    for i,score in enumerate(motor["potentials"][context]):
        mark = "  gewählt" if i==choice else ""
        print(f"  Feld {i+1}   {score:6.3f}{mark}")
    print(f"Geöffnet wird nur Feld {choice+1}.\n",flush=True)
    held = [r for r in tests if r["cue"][0]==context]
    visible = focus.expose([r["cue"] for r in held],[choice]*len(held))
    potentials = focus.sense(binary,weights,visible)
    print("Felder 1 2 3     Potenzial A  Potenzial B     Ausgabe    Soll")
    correct = 0
    for scene,record,(a,b) in zip(visible,held,potentials,strict=True):
        fields = " ".join("·" if x is None else str(x) for x in scene["fields"])
        expected = "AB"[record["later"]]
        response = "A" if a>b else "B" if a<b else "·"
        correct += int(response==expected)
        print(f"       {fields}       {a:8.3f}     {b:8.3f}           {response}       {expected}")
    print(f"\nKontrolle nach der Abfrage. Feld {known[context]+1} enthält den Hinweis.")
    print(f"{correct} von {len(held)} Ausgaben stimmen. Ein Punkt kennzeichnet verdeckte Felder oder Gleichstand.")


def limited(binary, seed, context):
    batches, locations = focus.scenes_by_round(seed,10)
    test = [r for r in batches[-1] if r["cue"][0]==context]
    labels = {"learned":"Nur gelernte Stärke", "visits":"Nur Besuchszahl",
              "combined":"Beide Antriebe"}
    print(f"Kontext {context} mit einem sichtbaren Feld je Erfahrung.")
    print("                      Feld je Lerndurchgang   Testblick    Richtig")
    for policy in exploration.POLICIES:
        states,_ = exploration.interact(binary,policy,batches[:-1])
        path = " ".join(str(s["actions"][context]+1) for s in states[:-1])
        weights = states[-1]["weights"]
        aim = focus.plan(binary,weights)["actions"][context]
        visible = focus.expose([r["cue"] for r in test],[aim]*len(test))
        outputs = focus.sense(binary,weights,visible)
        correct = sum((b-a)*(2*r["later"]-1)>0 for (a,b),r in zip(outputs,test,strict=True))
        print(f'{labels[policy]:<22}{path}            {aim+1}         {correct}/8')
    print(f"Kontrolle nach den Abfragen. Für diesen Kontext war Feld {locations[context]+1} relevant.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary",required=True,type=Path)
    parser.add_argument("--startwert",type=int,default=6700)
    parser.add_argument("--kontext",type=int,choices=range(8),default=0)
    parser.add_argument("--erkunden",action="store_true",
                        help="Auch beim Lernen jeweils nur ein Feld ansehen und drei Regeln vergleichen.")
    parser.add_argument("--stoerung",type=str,choices=("0","12,5","25","50"),default="0",
                        help="Anteil vertauschter Impulsfolgen in Prozent.")
    args = parser.parse_args()
    if args.erkunden:
        if args.stoerung != "0":
            parser.error("Die Erkundungsreihe verwendet unveränderte Impulsfolgen.")
        limited(args.binary,args.startwert,args.kontext)
    else:
        demo(args.binary,args.startwert,args.kontext,{"0":0,"12,5":2,"25":4,"50":8}[args.stoerung])
