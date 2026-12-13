"""bAbI 1–3. Train a shared sentence inventory and select operations by answer supervision."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tarfile

DIGEST = "84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c"
NAMES = ("qa1_single-supporting-fact","qa2_two-supporting-facts","qa3_three-supporting-facts")
SKIP = 9999


def check(ok, issue):
    if not ok:
        raise ValueError(issue)


def load(archive, split):
    groups = []
    with tarfile.open(archive, "r:gz") as raw:
        for name in NAMES:
            member = raw.getmember(f"tasks_1-20_v1-2/en/{name}_{split}.txt")
            check(member.isfile() and member.size < 2**20, "unexpected dataset member")
            stories = []
            for line in raw.extractfile(member).read().decode("utf-8").splitlines():
                sentence, *info = line.split("\t")
                index, content = sentence.split(" ",1)
                if index == "1":
                    stories.append([])
                query = content.rstrip().endswith("?")
                check(len(info) == (2 if query else 0), "invalid split format")
                # The support column is discarded, even when learning.
                tokens = tuple(re.findall("[A-Za-z]+",content))
                stories[-1].append((query,tokens,info[0] if query else None))
            check(sum(q for story in stories for q,_,_ in story)==1000, "missing questions")
            groups.append(stories)
    return groups


def syntax(training):
    by_length = defaultdict(list)
    roles = set()
    for story in training:
        for question, words, answer in story:
            if question:
                roles.add(answer)
                by_length[len(words)].append(words)
    for group in by_length.values():
        for column in zip(*group,strict=True):
            if len(set(column))>1:
                roles.update(column)
    templates = [set(),set()]
    for story in training:
        for question, words, _ in story:
            pattern = tuple("*" if w in roles else w for w in words)
            check(pattern.count("*") in ((1,2) if question else (2,)), "training roles ambiguous")
            templates[int(question)].add(pattern)
    return [sorted(patterns) for patterns in templates]


def match(templates, words):
    fits = [(i, [w for w,s in zip(words,p) if s=="*"]) for i,p in enumerate(templates)
            if len(p)==len(words) and all(s=="*" or s==w for s,w in zip(p,words))]
    return fits[0] if len(fits)==1 else (SKIP, [])


def encode(stories, grammar):
    result, labels, vocabulary = [], [], []
    for story in stories:
        ids = {}
        events = []
        for question, words, answer in story:
            kind, variables = match(grammar[question],words)
            slots = [ids.setdefault(w,len(ids)) for w in variables] or [0]
            check(max(slots)<16, "episode capacity exceeded")
            events.append(dict(question=question,kind=kind,x=slots[0],y=slots[-1]))
            if question:
                # The target never introduces a new variable.
                labels.append(ids.get(answer,-1))
                vocabulary.append(tuple(ids))
        result.append(events)
    return result, labels, vocabulary


def rename(stories, grammar):
    literals = {w for patterns in grammar for template in patterns for w in template if w!="*"}
    def token(w):
        return w if w is None or w in literals else "z_"+sha256(w.encode()).hexdigest()[:20]
    return [[(q, tuple(map(token,words)),token(y)) for q, words, y in story] for story in stories]


def replay(stories, program, control="table"):
    actions, queries = program["actions"], program["queries"]
    predictions = []
    for story in stories:
        graph, previous = {}, {}

        def read(x):
            if control=="one_hop":
                return graph.get(x)
            visited = set()
            while x in graph:
                if x in visited:
                    return None
                visited.add(x)
                x = graph[x]
            return x if visited else None

        for event in story:
            x,y,k = (event[field] for field in ("x","y","kind"))
            if k==SKIP:
                if event["question"]:
                    predictions.append(None)
            elif event["question"]:
                mode = queries[k]
                if mode%2:
                    x,y = y,x
                predictions.append(read(x) if mode<2 else previous.get((x,y)))
            else:
                op = 0 if control=="uniform" else actions[k]
                if op==4:
                    continue
                if op%2:
                    x,y = y,x
                val = read(y) if op>=2 else y
                if val is None:
                    continue
                before = {s:read(s) for s in graph}
                graph[x] = val
                if control!="no_history":
                    for s, old in before.items():
                        new = read(s)
                        if old is not None and new is not None and old!=new:
                            previous[s,new] = old
    return predictions


def invoke(binary, command, payload):
    raw = json.dumps(payload,separators=(",",":"))
    return json.loads(subprocess.check_output([binary,command], input=raw,text=True))


def count(predictions, labels):
    return sum(a==b for a,b in zip(predictions,labels,strict=True))


def learn(archive, binary):
    check(sha256(archive.read_bytes()).hexdigest()==DIGEST,"changed archive")
    training = [s for group in load(archive,"train") for s in group]
    grammar = syntax(training)
    events, labels, _ = encode(training,grammar)
    check(min(labels)>=0, "missing training target")
    learned = invoke(binary, "read-learn", dict(statements=len(grammar[0]),questions=len(grammar[1]),
                                               stories=events, targets=labels))
    check(count(replay(events,learned),labels)==learned["hits"],"induction mismatch")
    return dict(grammar=grammar, learned=learned, binary=sha256(binary.read_bytes()).hexdigest())


def test(archive, binary, frozen):
    check(sha256(archive.read_bytes()).hexdigest()==DIGEST,"changed archive")
    check(sha256(binary.read_bytes()).hexdigest()==frozen["binary"],"changed reader")
    grammar, program = frozen["grammar"], frozen["learned"]
    results = {}
    for task, stories in zip(NAMES,load(archive,"test"),strict=True):
        events, labels, vocab = encode(stories,grammar)
        new, y, renamed = encode(rename(stories,grammar),grammar)
        check(new==events and y==labels and all(set(a).isdisjoint(b) for a,b in zip(vocab,renamed,strict=True)),
              "renaming failed")
        # Identical requests share one native execution. Words are decoded independently.
        output = invoke(binary,"read-test",dict(actions=program["actions"],queries=program["queries"],
                                                stories=events))
        check(output==replay(events,program),"native memory differs from symbolic replay")
        controls = {k:count(replay(events,program,k),labels) for k in ("uniform","one_hop","no_history","table")}
        for cases,tokens in ((stories,vocab),(rename(stories,grammar),renamed)):
            targets = [a for s in cases for q,_,a in s if q]
            words = [None if p is None else v[p] for v,p in zip(tokens,output,strict=True)]
            check(count(words,targets)==controls["table"],"surface answer mismatch")
        results[task] = dict(correct=count(output,labels),questions=len(labels),stories=len(events),
                             silent=output.count(None),unknown=sum(e["kind"]==SKIP for s in events for e in s),
                             controls=controls, output=output, targets=labels)
    return results


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("binary",type=Path)
    parser.add_argument("--frozen",type=Path)
    args = parser.parse_args()
    model = args.binary.resolve()
    result = (test(args.archive,model,json.loads(args.frozen.read_text())) if args.frozen
              else learn(args.archive,model))
    print(json.dumps(result,indent=2,allow_nan=False))
