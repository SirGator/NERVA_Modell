"""Induce a response template and memory actions from complete example sentences."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import unicodedata

from . import reading


def words(line, stop):
    reading.check(line.endswith(stop), "fehlendes Satzzeichen")
    tokens = tuple(unicodedata.normalize("NFC",line[:-1]).split())
    reading.check(tokens and all(t.isalpha() for t in tokens), "ein Wort je Position erwartet")
    return tokens


def lessons(lines):
    stories = []
    story = []
    for line in lines:
        text = line.strip()
        if not text:
            if story:
                stories.append(story)
                story = []
        elif "?" in text:
            q, answer = text.split("?",1)
            story.append((True,words(q+"?","?"),words(answer,".")))
        else:
            story.append((False,words(text,"."),None))
    if story:
        stories.append(story)
    reading.check(stories,"leerer Unterricht")
    return stories


def align(examples):
    """Infer a copy slot, literal or recalled value from variation in paired lines."""
    qs, answers = zip(*examples,strict=True)
    reading.check(len(answers)>1 and len({len(a) for a in answers})==1, "uneinheitliche Antwortlänge")
    sources = list(zip(*qs,strict=True))
    out = []
    for col in zip(*answers,strict=True):
        if len(set(col))==1:
            out.append(col[0])
        elif col in sources:
            reading.check(sources.count(col)==1,"mehrdeutiger Bezug zur Frage")
            out.append(sources.index(col))
        else:
            out.append(None)
    reading.check(out.count(None)==1, "ein veränderlicher gespeicherter Wert pro Antwort erwartet")
    return out


def render(template, question, value):
    if value is None:
        return None
    return " ".join(value if t is None else question[t] if isinstance(t,int) else t for t in template)+"."


def learn(binary, lines):
    corpus = lessons(lines)
    by_length = defaultdict(list)
    for story in corpus:
        for q,prompt,answer in story:
            if q:
                by_length[len(prompt)].append((prompt,answer))
    templates = {n:align(samples) for n,samples in by_length.items()}
    plain = [[(q,p,a[templates[len(p)].index(None)] if q else None) for q,p,a in story]
             for story in corpus]
    grammar = reading.syntax(plain)
    events, targets, _ = reading.encode(plain,grammar)
    reading.check(targets and min(targets)>=0, "Antwort aus der bisherigen Geschichte erwartet")
    commands = dict(stories=events,statements=len(grammar[0]),questions=len(grammar[1]),targets=targets)
    program = reading.invoke(binary,"read-learn",commands)
    reading.check(reading.count(reading.replay(events,program),targets)==program["hits"],"Abweichung beim Lernen")
    return dict(binary=sha256(binary.read_bytes()).hexdigest(), learned=program, grammar=grammar,
                questions=len(targets), output=[templates[len(p)] for p in grammar[1]])


def compile_story(lines, grammar):
    tokens = []
    for line in lines:
        text = line.strip()
        if text:
            query = text.endswith("?")
            tokens.append((query,words(text,"?" if query else "."),None))
    events, _, names = reading.encode([tokens],grammar)
    questions = []
    for i, (row, (_,prompt,_)) in enumerate(zip(events[0],tokens,strict=True),1):
        reading.check(row["kind"]!=reading.SKIP, f"unbekanntes oder mehrdeutiges Muster in Satz {i}")
        if row["question"]:
            questions.append((row["kind"],prompt))
    reading.check(questions,"keine Frage")
    return events[0], names, questions


def answer_batch(binary, frozen, episodes):
    reading.check(sha256(binary.read_bytes()).hexdigest()==frozen["binary"],"andere Programmversion")
    compiled = [compile_story(lines,frozen["grammar"]) for lines in episodes]
    program = frozen["learned"]
    events = [s for s,_,_ in compiled]
    request = dict(stories=events,actions=program["actions"],queries=program["queries"])
    output = reading.invoke(binary,"read-test",request)
    reading.check(output==reading.replay(events,program),"Abweichung beim Abruf")
    replies = []
    index = 0
    for _,names,questions in compiled:
        row = []
        for vocab,(kind,question) in zip(names,questions,strict=True):
            token = output[index]
            value = None if token is None else vocab[token]
            row.append(render(frozen["output"][kind],question,value))
            index += 1
        replies.append(row)
    reading.check(index==len(output),"abweichende Antwortzahl")
    return replies


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--teach",type=Path)
    source.add_argument("--use",type=Path)
    args = parser.parse_args()
    model = args.binary.resolve()
    try:
        if args.teach:
            print(json.dumps(learn(model,args.teach.read_text().splitlines()),indent=2,ensure_ascii=False))
        else:
            frozen = json.loads(args.use.read_text())
            for answer in answer_batch(model,frozen,[sys.stdin])[0]:
                print(answer or "[unbekannt]")
    except ValueError as exc:
        parser.error(str(exc))
