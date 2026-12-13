"""Bounded local roles. The word address and the predicted intent are the only cues."""

from hashlib import sha256
from capability_lab.choice import call
from capability_lab.experiment import check

POLICIES = ("shared", "separate", "recheck")


def word_id(word):
    return int.from_bytes(sha256(("role/1:" + word).encode()).digest()[:6], "big")


def context(label):
    return 60 if label is None else label


def job(policy, n, lessons, probes, prior=None):
    return dict(op="roles", policy=policy, capacity=n, prior=prior, lessons=lessons, probes=probes)


def question(image, word):
    group = [t for t in image["traces"] if t and t["word"] == word]
    tags = {t["kind"]: t for t in group}
    if "anchor" not in tags:
        return None
    return tags["anchor"], tags["pending"]


def read_after(binary, requests):
    results = call(binary, "allocate", requests)
    restore = [
        job(r["policy"], r["capacity"], [], r["probes"][::-1], s["image"])
        for r, s in zip(requests, results, strict=True)
    ]
    replay = call(binary, "allocate", restore)
    for r, s in zip(results, replay, strict=True):
        check(s["image"] == r["image"] and s["choices"][::-1] == r["choices"], "unstable recall")
    return results
