"""DROP scoring. Use the best matching complete answer and also audit with the public scorer."""

from functools import lru_cache
import re
import string
import numpy as np

ART = re.compile(r"\b(a|an|the)\b")
STRIP = str.maketrans("", "", string.punctuation)


@lru_cache(maxsize=131072)
def numeric(word):
    try:
        return str(float(word))
    except ValueError:
        return None


@lru_cache(maxsize=131072)
def normalize(answer):
    result = []
    for token in re.split(" |-", answer.lower()):
        t = token if numeric(token) is not None else token.translate(STRIP)
        segment = " ".join(ART.sub(" ", numeric(t) or t).split())
        if segment:
            result.append(segment)
    return " ".join(result)


def credit(pred, gold):
    a = set(pred.split())
    b = set(gold.split())
    if any(numeric(w) for w in b) and not any(numeric(w) for w in a & b):
        return 0.0
    common = len(a & b)
    p = common / len(a) if a else 1.0
    r = common / len(b) if b else 1.0
    return 2 * p * r / (p + r) if p + r else 0.0


def grade(pred, answers):
    ans = [normalize(s) for s in pred]
    if not ans:
        return (0, 0.0)
    best = 0
    partial = 0.0
    for ref in answers:
        gold = [normalize(s) for s in ref]
        best = max(best, int(len(ans) == len(gold) and set(ans) == set(gold)))
        weights = np.array([[credit(a, g) for a in ans] for g in gold])
        n = max(weights.shape)
        if min(weights.shape) == 1:
            val = weights.max() / n
        else:
            from scipy.optimize import linear_sum_assignment

            i, j = linear_sum_assignment(-weights)
            matched = np.zeros(n)
            matched[i] = weights[i, j]
            val = matched.mean()
        partial = max(partial, round(val, 2))
    return best, float(partial)


def valid(answers):
    return {normalize(r[0]) for r in answers if len(r) == 1 and r[0].strip()}
