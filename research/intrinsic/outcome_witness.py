"""H207. Exhaust short re-orderings of recorded own Enter effects, entirely offline."""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import outcome_history as history, outcome_separation as source, terminal_audit as k
from .damped_contacts import DampedContacts
from .local_pattern import D
from .provisional_contact import Provisional

EMPTY = (0, 0, 0, 0, 0)
WITNESS = (32, 169, 237, 48, 49)


def pack(fields):
    result = 0
    for i in fields:
        i = int(i)
        require(0 <= i < D and not result & (1 << i), "invalid or repeated contact")
        result |= 1 << i
    return result


def update(state, image):
    """Four nested sets for weight >= 1, 2, 3, 4 and a provisional switch.

    When the input is absent an old weight k+1 reaches k. When present
    even weight k-1 reaches k. No target, score or index enters this step.
    """
    a, b, c, d, on = state
    first = image | b
    second = (image & a) | c
    return first, second, (image & b) | d, image & c, (second | (first & on)) if b else first


def response(mask, target):
    return target.bit_count() - 16 * (target ^ mask).bit_count()


def verify(seq, images, targets):
    """Compare every prefix to both original local contact models."""
    cell = source.ENTER
    base, live, state = DampedContacts(), Provisional(), EMPTY
    trace = []
    for key in seq:
        fields = images[key]
        gate = live.step(fields, cell)
        base.advance(fields, cell)
        require(np.array_equal(base.w, live.w), "unequal reference weights")
        require(gate == bool(state[1]), "old gate")
        state = update(state, pack(fields))
        masks = tuple(pack(np.flatnonzero(base.w[cell] >= n)) for n in range(1, 5))
        require(state == (*masks, pack(np.flatnonzero(live.on[cell]))), "contact replay")
        trace.append(dict(index=key, confirmed=gate, drive=[
            {name:response(mask, target) for name, target in targets.items()}
            for mask in (state[0], state[4])]))
    return state, trace


def sequences(images, length, state=EMPTY, prefix=()):
    if not length:
        yield prefix, state
        return
    for key, image in images.items():
        yield from sequences(images, length-1, update(state, image), prefix+(key,))


def enumerate_pool(images, targets, limit):
    packed = {key:pack(v) for key,v in images.items()}
    y = targets["Y"]
    rows, hits = [], []
    for size in range(limit+1):
        checked, count = 0, [0, 0, 0]
        for seq, state in sequences(packed, size):
            checked += 1
            base, live = state[0], state[4]
            scores = [response(m, y) for m in (base, live)]
            a, b = [v >= source.THRESHOLD for v in scores]
            if not (a or b):
                continue
            original, _ = verify(seq, images, targets)
            require(original == state, "reference mismatch")
            count[0] += a
            count[1] += b
            count[2] += a and b
            hits.append(dict(indices=seq, drive=scores,
                             x=[response(m, targets["X"]) for m in (base, live)],
                             own=[[k for k,t in packed.items() if response(m,t) >= source.THRESHOLD]
                                  for m in (base,live)]))
        require(checked == len(images)**size, "sequence count")
        rows.append(dict(length=size, checked=checked, base=count[0], live=count[1], both=count[2]))
    return rows, hits


def pool(data, field):
    """Use one representative H199 index per pattern, checking all H203 aliases."""
    groups = {}
    for study in ("H199", "H203"):
        for arm in ("view", "reset"):
            for event in data["recordings"][study]["arms"][arm]["own"]:
                fields = tuple(event[field])
                groups.setdefault(fields, []).append((study, event["index"], event["reset"]))
    require(all(g[0][0]=="H199" for g in groups.values()), "unrepresented H203 pattern")
    images = {g[0][1]:list(fields) for fields,g in groups.items()}
    require(len(images) == len(groups), "ambiguous index")
    return images, {g[0][1]:g for g in groups.values()}


def measure(root):
    ref = root/"setup-H205/results.json"
    old = root/"setup-H206/results.json"
    data, proof = k.read(ref), k.read(old)
    require(data["protocol"] == "H205" and proof["protocol"] == "H206" and
            proof["H205"] == journal.fingerprint(ref) and
            data["source"] == journal.fingerprint(Path(source.__file__)) and
            proof["source"] == journal.fingerprint(Path(history.__file__)), "outcome provenance")
    goals = {t:data["templates"][t] for t in "XY"}
    targets = {t:pack(fields) for t,fields in goals.items()}
    observed, labels = pool(data, "active")
    clean, _ = pool(data, "after")
    require((len(observed),len(clean)) == (9,7), "unexpected repertoire")
    for tag,group in (("observed",observed), ("before_reset",clean)):
        outcome = proof["summaries"][tag]["pooled"]["outcomes"]
        for key,goal in goals.items():
            current = history.bound(list(group.values()),goal)
            require(journal.compact(current) == journal.compact(outcome[key]), "H206 certificate")
    removed = {key:history.bound([v for i,v in observed.items() if i!=key],goals["Y"])["upper"]
               for key in observed}
    counts, hits = enumerate_pool(observed, targets, len(WITNESS))
    other, clean_hits = enumerate_pool(clean, targets, len(WITNESS))
    require(not clean_hits, "contradicts before-reset bound")
    state, steps = verify(WITNESS, observed, targets)
    require(any(h["indices"] == WITNESS and min(h["drive"]) >= source.THRESHOLD for h in hits),
            "example absent")
    control = {e["index"]:e["after"] for arm in data["recordings"]["H199"]["arms"].values()
               for e in arm["own"]}
    _, corrected = verify(WITNESS, control, targets)
    # The first window is the most significant bit, as in CheckOutcomeWitness.lean.
    profiles = Counter((sum((i in observed[key]) << j for j,key in enumerate(reversed(WITNESS))),
                        i in goals["Y"]) for i in range(D))
    result = dict(protocol="H207", source=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H207.md")),
                  H206=journal.fingerprint(old), aliases=labels, upper_without=removed,
                  counts=counts, hits=hits, before_reset=other, example=steps, corrected=corrected,
                  contacts=[state[i].bit_count() for i in (0,4)],
                  profiles=[[code,profiles[code,False],profiles[code,True]]
                            for code in sorted({c for c,_ in profiles})])
    return result


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent==root/"setup-H207"),"preserve archives")
    data = measure(root)
    output.parent.mkdir(exist_ok=True,parents=True)
    with output.open("x") as stream:
        stream.write(journal.compact(data))
    for key in ("counts","upper_without","example","corrected","profiles"):
        print(key, data[key])
    print(journal.fingerprint(output))
