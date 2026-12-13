"""Answer scoring follows SQuAD v1.1 with maximum credit over references."""
from collections import Counter
import re
import string


def normalize(text):
    text = text.lower().translate(str.maketrans("","",string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b"," ",text).split())


def credit(answer,targets):
    candidate = normalize(answer)
    words = candidate.split()
    counts = Counter(words)
    out = dict(f1=0.,exact=0,verbatim=0)
    for gold,_ in targets:
        target = normalize(gold)
        shared = (counts & Counter(target.split())).total()
        if shared:
            out["f1"] = max(out["f1"],2*shared/(len(words)+len(target.split())))
        out["exact"] |= int(candidate==target)
        out["verbatim"] |= int(answer==gold)
    return out


def mean(items):
    return {key:sum(row[key] for row in items)/len(items) for key in ("f1","exact","verbatim")}
