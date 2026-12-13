"""Private, explicitly constructed syntax lessons. No parser or templates at inference."""

import random
from .corpus import Case, Prompt, SLOTS, words, check

NAMES = {
    "fit": (
        "Lena Paul Nora Amir Erik Julia Anke Emma Bruno David Lea Ralf Hannah Mila Lars Jon Ida Anton Laura",
        "Weber Berger Schmidt Sommer Keller König Lange Fuchs Graf Hahn Roth Otto Maurer Becker Hartmann Seifert",
    ),
    "dev": ("Miriam Marcel Richard Jona Tarek", "Schiffer Wiegand Höfer Klose Meister"),
    "test": (
        "Amira Viktor Selma Lina Ruben Jakob Edda Milena Timo Janina Komal Isabell Karim Leila Elin",
        "Falk Ufer Wiese Stein Kurz Kiefer Stark Drost Bär Mertens Blum Ulrich Rode Brück Hagen",
    ),
}
TOPICS = {
    "fit": (
        "die Schule|die Kirche|das Krankenhaus|die Bücherei|das Studio|der Bahnhof|die Bühne|die Halle|der Sportplatz|das Büro|das Theater|die Ausstellung|das Museum|der Tierpark|die Villa|das Rathaus|der Garten|der Turm|die Fabrik|die Zentrale|die Straße|das Denkmal",
        "Ulm Bonn Aachen Kassel Passau Herford Hamburg Berlin Brühl Wien Dresden Genf Darmstadt Basel Mainz Aarau Potsdam Kiel Essen Jena Leipzig Greiz Tübingen Münster",
    ),
    "dev": (
        "das Stadttor|der Lesesaal|das Kino|die Burg|die Anlage",
        "Weimar Bregenz Oslo Riga Paris Frankfurt",
    ),
    "test": (
        "die Wetterstation|das Hafenamt|der Leuchtturm|die Sternwarte|der Wasserturm|die Markthalle|das Archiv|das Café|die Bibliothek|der Stadtpark|das Labor|die Holzbrücke|der Bahnhofsturm|die Kunsthalle|das Schwimmbad|die Papiermühle",
        "Felsenau Lindenau Bergheim Bachstedt Görlitz Marburg Oberhausen Heidelberg Ilmenau Gera Erlangen Bamberg Magdeburg Lüneburg Gotha Haldenau",
    ),
}
VERBS = {
    "fit": (
        "gebaut|baute eröffnet|eröffnete gegründet|gründete geplant|plante entworfen|entwarf errichtet|errichtete renoviert|renovierte gestaltet|gestaltete geleitet|leitete finanziert|finanzierte übernommen|übernahm gekauft|kaufte"
    ),
    "dev": ("erneuert|erneuerte gestaltet|gestaltete restauriert|restaurierte"),
    "test": (
        "modernisiert|modernisierte umgebaut|baute restauriert|restaurierte eingeweiht|weihte vergrößert|vergrößerte saniert|sanierte"
    ),
}
COUNTS = {"fit": (2400, 1600), "dev": (130, 100), "test": (0, 200)}
START = {"fit": 11711, "dev": 11712, "test": 11713}


def realize(pieces, evidence):
    return " ".join(evidence[SLOTS.index(t)] if t in SLOTS else t for t in pieces[:-1]) + pieces[-1]


def cap(s):
    return s[:1].upper() + s[1:]


def actor_object(subject):
    return "den " + subject[4:] if subject.startswith("der ") else subject


def single(i, subject, place, name, year, verb, active):
    object_ = actor_object(subject)
    building = cap(subject)
    choices = [
        (f"Wann wurde {subject} {verb}?", year, f"{building} wurde @ {verb}"),
        (f"Von wem wurde {subject} {verb}?", name, f"{building} wurde von @ {verb}"),
        (f"Wer {active} {object_}?", name, f"@ {active} {object_}"),
        (f"In welchem Jahr {active} {name} {object_}?", year, f"{name} {active} @ {object_}"),
        (f"Wo befindet sich {subject}?", f"in {place}", f"{building} befindet sich @"),
        (f"In welcher Stadt liegt {subject}?", place, f"{building} liegt in @"),
        (
            f"Wer leitet {object_}?",
            name,
            f"@ leitet {object_}",
        ),
        (f"Was {active} {name} in {place}?", object_, f"{name} {active} in {place} @"),
        (f"Wodurch ist {place} bekannt?", f"durch {object_}", f"{place} ist @ bekannt"),
        (f"Wer hat {object_} {verb}?", name, f"@ hat {object_} {verb}"),
        (f"Seit wann gibt es {object_}?", f"seit {year}", f"{building} existiert @"),
        (f"Wie alt ist {subject}?", f"{int(year) % 90 + 10} Jahre", f"{building} ist @ alt"),
        (f"Wo wurde {name} geboren?", f"in {place}", f"{name} wurde @ geboren"),
        (f"Wann wurde {name} geboren?", f"am 7. Mai {year}", f"{name} wurde @ geboren"),
        (f"Wie viele Räume hat {subject}?", str(int(year) % 47 + 1), f"{building} hat @ Räume"),
        (
            f"Wie groß ist die Fläche von {place}?",
            f"{int(year) % 74 + 2} Quadratkilometer",
            f"Die Fläche von {place} ist @ groß",
        ),
        (f"Welche Stadt ist der Wohnort von {name}?", place, f"Der Wohnort von {name} ist @"),
        (
            f"Wie lange lebte {name} in {place}?",
            f"{int(year) % 47 + 2} Jahre",
            f"{name} lebte @ in {place}",
        ),
        (f"Für wen wurde {subject} {verb}?", f"für {name}", f"{building} wurde @ {verb}"),
        (f"Wer war für {object_} zuständig?", name, f"@ war für {object_} zuständig"),
    ]
    q, a, s = choices[i % len(choices)]
    plan = tuple(SLOTS[0] if t == "@" else t for t in words(s + "."))
    return Prompt((q,), (a,)), plan


def joint(subject, verb, name, year, reverse, *, novel=False, shift=False):
    first = f"Von wem wurde {subject} {verb}?"
    second = f"Wann wurde {subject} {verb}?"
    if novel:
        first = f"Von welcher Person wurde {subject} {verb}?"
        second = f"In welchem Jahr wurde {subject} {verb}?"
    answers = (name, year)
    if shift:
        given, surnames = [s.split() for s in NAMES["test"]]
        a, b = name.split()
        other = (
            given[(given.index(a) + 1) % len(given)]
            + " "
            + surnames[(surnames.index(b) + 1) % len(surnames)]
        )
        answers = (other, str(int(year) + 3))
    order = (1, 0) if reverse else (0, 1)
    qs = tuple((first, second)[j] for j in order)
    facts = tuple(answers[j] for j in order)
    plan = (*words(cap(subject)), "wurde", SLOTS[order[1]], "von", SLOTS[order[0]], verb, ".")
    # Each source contains one of the values. Both mention the same event.
    docs = (
        f"{cap(subject)} wurde von {answers[0]} {verb}. Das Projekt war Teil eines lokalen Programms.",
        f"{cap(subject)} wurde {answers[1]} {verb}. Der genaue Tag ist unbekannt.",
    )
    return Prompt(qs, facts), plan, tuple(docs[j] for j in order)


def samples(split, *, novel=False, flip=False, shift=False):
    singles, pairs = COUNTS[split]
    seed = START[split]
    rng = random.Random(seed)
    given, surnames = [x.split() for x in NAMES[split]]
    topics, cities = TOPICS[split]
    topics = topics.split("|")
    cities = cities.split()
    vocab = VERBS[split if novel else "fit"].split()
    out = []
    seen = set()
    for i in range(singles + pairs):
        first = rng.choice(given)
        name = first + " " + rng.choice(surnames)
        place = rng.choice(cities)
        year = str(rng.randint(1850, 2008))
        verb, active = rng.choice(vocab).split("|")
        obj = rng.choice(topics)
        subject = obj + " in " + place
        if i < singles:
            if i % 20 in (4, 5, 7, 10):
                subject = obj
            prompt, plan = single(i, subject, place, name, year, verb, active)
            docs = ()
        else:
            if split == "test":
                # Deterministic grid without repeated topics in the same set.
                index = (i * 47 + 5) % (len(topics) * len(cities))
                subject = topics[index % len(topics)] + " in " + cities[index // len(topics)]
                check(subject not in seen, "repeated test event")
                seen.add(subject)
            prompt, plan, docs = joint(
                subject, verb, name, year, bool(i % 2) ^ flip, novel=novel, shift=shift
            )
        target = realize(plan, prompt.evidence)
        out.append(Case(f"{split}-{i}", subject, split, prompt, target, docs, plan))
    return out
