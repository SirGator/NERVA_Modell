"""Two sensory roles and bounded recall. No hidden target or example ID on the input side."""

from hashlib import sha256
from math import sqrt

from allocation.ask import LIMIT
from allocation.corpus import words
from allocation.storage import plan
from capability_lab.choice import call
from capability_lab.experiment import check
from .policy import choose, mix, rank, request

SIDE = 1 << 47
# Relay an existing 60-way decision into the native fast circuit. Index 60 is silent.
RELAY = dict(outputs=60, rows=[[[i, 1.0]] for i in range(60)] + [[]])


def channels(text, later=False):
    tokens = words(text)
    check(
        0 < len(tokens) <= 256 and len(text) <= 2048,
        "Bitte 1 bis 256 Wörter und höchstens 2048 Zeichen eingeben.",
    )
    offset = SIDE if later else 0
    code = sorted(
        offset + int.from_bytes(sha256(f"{i}:{token}".encode()).digest()[:6], "big") % SIDE
        for i, token in enumerate(tokens)
    )
    check(len(code) == len(set(code)), "Adresskollision.")
    return code


def cue(a, b, fallback):
    return [[60 if fallback is None else fallback], a + b]


def project(image, a):
    """Read candidate classes for a prefix, never use plain one-turn lessons as hints."""
    pool = set()
    for slot in image["traces"]:
        if slot is None:
            continue
        senders = slot["senders"]
        if len(senders) > len(a) and senders[: len(a)] == a and senders[len(a)] >= SIDE:
            pool.add(slot["receiver"])
    return sorted(pool)


def route(binary, prior, lessons, probes):
    job = dict(
        op="stream",
        state=RELAY,
        plans=[plan("always", LIMIT)],
        prior=prior,
        phases=[dict(lessons=lessons, probes=probes)],
    )
    ((result,),) = call(binary, "allocate", [job])
    image = result["image"]
    frame = result["frames"][0]
    if prior is not None and not lessons:
        check(image == prior, "Abruf änderte den Speicher.")
    for (relay, _), r in zip(probes, frame["probes"], strict=True):
        expected = None if relay == [60] else relay[0]
        check(r["base"] == expected, "Falsche Weiterleitung.")
        check(r["exact"] is not None or r["choice"] == expected, "Unvollständiger Reiz.")
    return image, frame


def cosine(a, b):
    def norm(row):
        return sqrt(sum(z * z for z in row))

    return sum(x * y for x, y in zip(a, b, strict=True)) / max(1e-12, norm(a) * norm(b))


def restricted(v, pool):
    check(len(pool) >= 2, "Zu wenig gelernte Bedeutungen.")
    # Keep the tie convention of the 60-way model.
    return choose([x if i in pool else min(v) - 1.0 for i, x in enumerate(v)])


def ask(row, gate, pool, exact):
    mode = gate["chosen"]
    return len(pool) >= 2 or (exact is None and request(row, mode, gate["limits"][mode]))


def resolve(a, b, pool, gate, guard):
    """Apply the development-selected rule before the exact fast-memory override."""
    if len(pool) >= 2:
        i, j = rank(b)[:2]
        if choose(b) in pool and b[i] - b[j] > -gate["limits"]["margin"]["level"]:
            return i, "context"
        return None, "open"
    check(guard["chosen"] == "cosine", "Andere Prüfregel ausgewählt.")
    if cosine(a, b) >= guard["limits"]["cosine"]:
        return choose(mix(a, b, gate["weight"])), "joined"
    return choose(a), "rejected"
