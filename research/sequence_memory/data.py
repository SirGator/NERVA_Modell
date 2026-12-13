"""Generate paired German stories. Only sentences, question and answer reach training."""
from dataclasses import dataclass
import random
import re
import unicodedata

TRAIN = 6144
DEV = 384
TEST = 384
KINDS = ("person","short","carried","left","pair","missing")
STYLES = ("familiar","composition","new_words")
SEEDS = {"train":8301, "dev":8302, "test":8303, "new_train":8304, "new_test":8305}


@dataclass(frozen=True)
class Example:
    sentences: tuple[str,...]
    question: str
    answer: str

    def request(self):
        return dict(sentences=[words(s) for s in self.sentences], question=words(self.question))


def words(text):
    return re.findall(r"[^\W\d_]+|\d+|[^\w\s]",unicodedata.normalize("NFC",text),flags=re.UNICODE)


def token(value):
    out = ""
    for _ in range(5):
        value, digit = divmod(value,26)
        out += chr(97+digit)
    if value:
        raise ValueError("name pool exhausted")
    return "Z"+out


def names(split, i, offset=0):
    # The role of each symbol changes independently of its spelling.
    stream = list(range(12))
    random.Random(SEEDS[split]*211+i).shuffle(stream)
    base = (SEEDS[split]-8301+offset*4)*100_000+12*i
    return tuple(token(base+j) for j in stream)


MOVE = (
    ("{a} fährt nach {b}.","{a} reist nach {b}.","Heute fährt {a} nach {b}.",
     "Nach {b} reist {a}.","{a} geht nach {b}.","Jetzt reist {a} nach {b}.",
     "Nach {b} geht {a}.","{a} fährt heute nach {b}."),
    ("Heute geht {a} nach {b}.","Nach {b} fährt {a}.","Jetzt fährt {a} nach {b}.",
     "{a} reist heute nach {b}."),
    ("{a} wandert nach {b}.","Nach {b} fliegt {a}.","{a} radelt nach {b}.",
     "Heute spaziert {a} nach {b}."),
)
TAKE = (
    ("{a} nimmt den {b} mit.","Den {b} nimmt {a} mit.","{a} trägt den {b}.",
     "Heute trägt {a} den {b}.","Jetzt nimmt {a} den {b} mit."),
    ("Heute nimmt {a} den {b} mit.","Jetzt trägt {a} den {b}.","Den {b} trägt {a}."),
    ("{a} schnappt sich den {b}.","{a} hebt den {b} auf.","Den {b} packt {a} ein."),
)
DROP = (
    ("{a} legt den {b} ab.","Den {b} legt {a} ab.","{a} lässt den {b} zurück.",
     "Jetzt lässt {a} den {b} zurück.","Heute legt {a} den {b} ab."),
    ("Jetzt legt {a} den {b} ab.","Heute lässt {a} den {b} zurück.","Den {b} lässt {a} zurück."),
    ("{a} deponiert den {b}.","{a} stellt den {b} ab.","Den {b} hinterlässt {a}."),
)
ASK = (
    ("Wo ist {x}?","Wo befindet sich {x}?","In welcher Stadt ist {x}?",
     "Wo ist {x} jetzt?","In welcher Stadt befindet sich {x} heute?"),
    ("Wo befindet sich {x} jetzt?","In welcher Stadt ist {x} heute?","Wo ist {x} heute?"),
    ("Wo steckt {x}?","An welchem Ort ist {x}?","In welcher Stadt verweilt {x}?"),
)
PAIR = (
    ("Wo sind {x} und {y}?","Wo befinden sich {x} und {y}?",
     "In welcher Stadt sind {x} und {y} jetzt?"),
    ("Wo sind {x} und {y} jetzt?","In welcher Stadt befinden sich {x} und {y}?"),
    ("Wo stecken {x} und {y}?","An welchen Orten sind {x} und {y}?"),
)


def example(split, i, style=0, edit=False, rename=False):
    """Every condition changes the same late destination, never the question or its format."""
    if style not in range(3) or split not in SEEDS:
        raise ValueError("unknown condition")
    plan = random.Random(SEEDS[split]*100_003+i)
    form = random.Random(SEEDS[split]*400_009+i)
    kind = KINDS[i%len(KINDS)]
    a,b,item,other,p,q,r,s,t,u,v,missing = names(split,i,int(rename))
    finish = u if edit else t
    leave = kind=="left" or (kind not in ("carried","short") and bool(plan.randrange(2)))
    main = [(MOVE,a,p),(TAKE,a,item),(MOVE,a,q)]
    if leave:
        main.append((DROP,a,item))
    main.append((MOVE,a,finish))
    distractors = [(MOVE,b,r)]
    if plan.random()<.7:
        distractors.append((TAKE,b,other))
    distractors.append((MOVE,b,s))
    if plan.random()<.5:
        distractors.append((MOVE,b,v))
    loc_b = distractors[-1][2]
    # Shuffle statements across the two subjects, preserving each local order.
    story = []
    while main or distractors:
        source = main if plan.randrange(len(main)+len(distractors))<len(main) else distractors
        forms, first, second = source.pop(0)
        story.append(form.choice(forms[style]).format(a=first,b=second))
    if kind=="pair":
        subjects = [(a,finish),(b,loc_b)]
        plan.shuffle(subjects)
        question = form.choice(PAIR[style]).format(x=subjects[0][0],y=subjects[1][0])
        answer = " ".join(f"{who} ist in {place}." for who,place in subjects)
    else:
        obj = kind in ("left","carried") or (kind in ("short","missing") and bool(plan.randrange(2)))
        target = missing if kind=="missing" else (item if obj else a)
        x = "der "+target if obj else target
        question = form.choice(ASK[style]).format(x=x)
        value = q if obj and leave else finish
        if kind=="short":
            question = form.choice(("Nur der Ort, ","Kurz, "))+question
            answer = value+"."
        elif kind=="missing":
            answer = "Unbekannt."
        else:
            answer = ("Der " if obj else "")+target+" ist in "+value+"."
    return Example(tuple(story),question,answer)


def rows(split):
    return [example(split,i) for i in range({"train":TRAIN,"dev":DEV,"test":TEST}[split])]
