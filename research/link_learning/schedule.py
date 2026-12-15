"""Stimulus positions and external trial identities. No codebook is sent to Rust."""

from itertools import product
from random import Random


def assignments(family, overlap=0, input_only=False):
    rng = Random(family)
    ports = rng.sample(range(256), 256)
    groups = [[ports[i : i + 16] for i in range(base, base + 64, 16)] for base in range(0, 256, 64)]
    if overlap:
        for alternatives in groups[: 1 if input_only else 4]:
            for sites in alternatives[1:]:
                sites[-overlap:] = alternatives[0][-overlap:]
    maps = [rng.sample(range(4), 4) for _ in range(3)]
    order = []
    for block in range(3):
        order.append([rng.sample(range(4), 4) for _ in range(16)])
    return groups, maps, order


def selection(groups, mode):
    if mode == "all":
        return set()
    if mode not in ("exclusive", "reduced"):
        raise ValueError(mode)
    span = slice(12, None) if mode == "exclusive" else slice(4, 8)
    return {j for row in groups for sites in row for j in sites[span]}


def request(seed, family, arm, overlap=0, input_only=False, train="all", test="all"):

    groups, maps, order = assignments(family, overlap, input_only)
    frames, labels = [], []
    omitted = {False: selection(groups, train), True: selection(groups, test)}

    def add(pulses, tag=None, cut=()):
        pulses = [(t, j) for t, j in pulses if j not in omitted[tag is not None]]
        frames.append({"probe": tag is not None, "pulses": pulses, "cut": list(cut)})
        labels.append(tag)

    def probes(step):
        for start, i in product(range(3), range(4)):
            sites = groups[start][i]
            pulse = [(1000, j) for j in sites]
            add(pulse, (step, start, i, "clean"))
            add(pulse[4:], (step, start, i, "omit"))
            if start == 0 and step == 4:
                j = maps[0][i]
                for mode, index in (("cut", j), ("sham", (j + 1) % 4)):
                    add(pulse, (step, start, i, mode), groups[1][index])
        add([], (step, 0, 0, "empty"))

    probes(0)
    for block in range(3):
        for rep, stimuli in enumerate(order[block]):
            for i in stimuli:
                offset = 0
                if arm == "scramble" or arm == f"break{block}":
                    offset = rep % 4
                elif arm == f"swap{block}":
                    offset = 1
                j = (maps[block][i] + offset) % 4
                pulse = [(1000, v) for v in groups[block][i]]
                pulse.extend((3000, v) for v in groups[block + 1][j])
                add(pulse)
        for _ in range(2):
            add([])
        probes(block + 1)
    for _ in range(8):
        add([])
    probes(4)
    return {"seed": seed, "plastic": arm != "frozen", "frames": frames}, labels


def response(groups, spikes, source):
    """Count distinct cells exactly one, two or three conduction times after cue."""
    masks = []
    for target in range(source + 1, 4):
        t = 1000 + (target - source) * 1500
        active = {j for us, j in spikes if us == t}
        masks.append([len(active.intersection(sites)) for sites in groups[target]])
    return masks


def choice(counts):
    if max(counts) < 4 or counts.count(max(counts)) > 1:
        return -1
    return counts.index(max(counts))
