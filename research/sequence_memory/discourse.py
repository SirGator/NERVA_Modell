"""Stories with changing focus. No coreference label is part of an example."""
from pathlib import Path
import argparse
import random

from . import data


START = ("{a} startet in {b}.","Die Reise von {a} beginnt in {b}.","{a} fährt nach {b}.")
MOVE = (("{a} kommt in {b} an.","{a} erreicht die Stadt {b}.","{a} reist nach {b}.",
         "{a} fährt nach {b}.","{a} geht nach {b}.","{a} ist nun in {b}.",
         "Am Abend kommt {a} in {b} an.","Als Nächstes erreicht {a} die Stadt {b}.",
         "Die Fahrt von {a} endet in {b}.","Heute geht {a} nach {b}.",
         "Nach {b} reist {a}.","{a} radelt nach {b}."),
        ("Heute kommt {a} in {b} an.","Am Abend erreicht {a} die Stadt {b}.",
         "Als Nächstes reist {a} nach {b}.","{a} geht nun nach {b}."))
TAKE = (("{a} nimmt den {b} mit.","{a} trägt den {b}.","{a} hat den {b} dabei.",
         "{a} nimmt den {b} an sich.","{a} hebt den {b} auf.","{a} behält den {b}.",
         "{a} hat den {b} weiterhin bei sich."),
        ("{a} nimmt nun den {b} mit.","{a} hat jetzt den {b} dabei."))
DROP = (("{a} legt den {b} ab.","{a} hinterlegt den {b}.","{a} gibt den {b} zur Aufbewahrung ab.",
         "{a} lässt den {b} zurück.","Dort gibt {a} den {b} zur Aufbewahrung ab."),
        ("{a} legt nun den {b} ab.","{a} gibt jetzt den {b} zur Aufbewahrung ab."))
SINGLE = (data.ASK[0]+("Wo ist {x} angekommen?","Wo ist {x} geblieben?",
                        "In welcher Stadt hält sich {x} zum Schluss auf?", "Wo ist {x} zuletzt?"),
          ("Wo ist {x} zum Schluss?","In welcher Stadt ist {x} zuletzt?"))
BOTH = (data.PAIR[0]+("Wo sind am Ende {x} und {y}?",),
        ("Wo befinden sich am Ende {x} und {y}?",))
SHORT = ("Nur der Ort, ","Kurz, ","Bitte nur den Ort, ")


def narrative(split,i,style=0,explicit=False):
    a,b,x,y,p,q,r,s,t,u,v,missing = data.names(split,i,offset=5)
    plan = random.Random(data.SEEDS[split]*227+i)
    form = random.Random(data.SEEDS[split]*97+i)
    kind = data.KINDS[i%len(data.KINDS)]
    release = kind=="left" or (kind!="carried" and plan.random()<.5)
    # Each list is ordered. The extra actor can temporarily change the subject.
    main = [(None,a,p),(TAKE,a,x),(MOVE,a,q)]
    if release:
        main.append((DROP,a,x))
    main.append((MOVE,a,t))
    second = [(None,b,r),(TAKE,b,y),(MOVE,b,s)]
    if plan.random()<.5:
        second.append((MOVE,b,v))
    loc_b = second[-1][-1]
    other = plan.randrange(1,len(main)+1)
    events = main[:other]+second+main[other:] if plan.random()<.6 else second+main
    possible = [j for j in range(1,len(events)) if events[j-1][1]==events[j][1]]
    pronominal = {j for j in possible if plan.random()<.62}
    if not pronominal:
        pronominal.add(plan.choice(possible))
    pronouns = dict(zip((a,b),plan.sample(("Sie","Er"),2),strict=True))
    sentences = []
    for j,(templates,actor,obj) in enumerate(events):
        alternatives = START if templates is None else templates[style]
        if j in pronominal:
            alternatives = [f for f in alternatives if f.startswith("{a}")]
        sentence = form.choice(alternatives)
        subject = pronouns[actor] if j in pronominal and not explicit else actor
        sentences.append(sentence.format(a=subject,b=obj))
    if kind=="pair":
        who = [(a,t),(b,loc_b)]
        plan.shuffle(who)
        question = form.choice(BOTH[style]).format(x=who[0][0],y=who[1][0])
        answer = " ".join(f"{name} ist in {place}." for name,place in who)
    else:
        obj = kind in ("left","carried") or (kind in ("short","missing") and plan.random()<.5)
        entity = missing if kind=="missing" else (x if obj else a)
        prefix = "der " if obj else ""
        place = q if obj and release else t
        question = form.choice(SINGLE[style]).format(x=prefix+entity)
        answer = ("Der " if obj else "")+entity+" ist in "+place+"."
        if kind=="short":
            question = form.choice(SHORT)+question
            answer = place+"."
        if kind=="missing":
            answer = "Unbekannt."
    return data.Example(tuple(sentences),question,answer)


def switch(i,unaffected=False,explicit=False):
    a,b,other,x,p,q,r,s,t,*_ = data.names("test",i,offset=6)
    rng = random.Random(9387+i)
    moves = [f for f in MOVE[0] if f.startswith("{a}")]
    history = [rng.choice(START).format(a=name,b=place)
               for name,place in ((a,p),(b,q),(other,r))]
    rng.shuffle(history)
    before = rng.choice(MOVE[0])
    after = rng.choice(moves)
    pronoun = rng.choice(("Er","Sie"))
    question = rng.choice(data.ASK[0]).format(x=other if unaffected else a)
    pair = []
    for focus in (a,b):
        story = (*history,before.format(a=focus,b=s),after.format(a=focus if explicit else pronoun,b=t))
        answer = f"{other} ist in {r}." if unaffected else f"{a} ist in {t if focus==a else p}."
        pair.append(data.Example(story,question,answer))
    return pair


def corpus():
    def sample(split,old,new):
        return ([data.example(split,i,(i//len(data.KINDS))%3) for i in range(old)]
                + [narrative(split,i) for i in range(new)])
    return sample("train",6144,6144),sample("dev",192,384)


if __name__=="__main__":
    from . import train
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--local",action="store_true")
    args = parser.parse_args()
    train.fit(args.out,corpus=corpus(),reference=not args.local,seed=3491)
