"""Randomized, unmarked image onsets. No frame identity is sent to the simulation."""

import random
from collections import defaultdict

from sensory_organization.trials import NOVEL, bank

MODES = ("nominal", "varied", "edge", "overload")
EXTENDED = (
    "lead14",
    "lead15",
    "lead16",
    "lead17",
    "split16",
    "sweep",
    "lead18",
    "lead19",
    "lead20",
    "lead21",
    "lead22",
    "lead23",
    "split22",
    "sweep22",
)
CHALLENGES = MODES[1:] + EXTENDED
INTERRUPTED = ("abort1", "abort2")


def challenge(probes, seed, mode):
    """Stress only the link from the sensor to the graph, after RGB transduction."""
    if mode not in CHALLENGES + INTERRUPTED:
        raise ValueError("Unbekannte zeitliche Störung.")
    disturbed = []
    for i, probe in enumerate(probes):
        if not probe["cue"] and not probe["frames"]:
            disturbed.append(probe)
            continue
        if sum(i < 128 for i in probe["cue"]) != 24 or any(
            t["at"] not in (2400, 3600) for t in probe["frames"]
        ):
            raise ValueError(
                "Der Zeittest setzt 24 aktive Elektroden im ersten Feld bei 0 µs und weitere Bilder nur bei 2.400 oder 3.600 µs voraus."
            )
        disturbed.append(perturb(probe, seed, i, mode))
    return disturbed


def perturb(probe, seed, index, mode):
    if mode in INTERRUPTED:
        # Stop sending signals after the first or second fragment. The
        # preceding portion must be identical to its completed counterpart.
        partial = perturb(probe, seed, index, "lead22")
        return partial | {"frames": partial["frames"][: int(mode[-1])]}
    if mode not in CHALLENGES:
        raise ValueError("unrecognized fragment condition")
    rng = random.Random(f"timing/{seed}/{index}")
    start = rng.randint(1200, 2200)
    lag = rng.randint(150, 230)
    end = rng.randint(320, 440)
    first = rng.randint(9, 11)
    second = first + rng.randint(8, 9)
    # Only the primary measurement drives the clock. Keep all its random
    # draws paired between one- and two-field simulations.
    cue = [i for i in probe["cue"] if i < 128]
    other = [i for i in probe["cue"] if i >= 128]
    secondary = random.Random(f"secondary/{seed}/{index}")
    rng.shuffle(cue)
    secondary.shuffle(other)
    selection = rng.choice((range(128), bank("still")[rng.choice(NOVEL), rng.choice("hry")]))
    precursor = rng.sample(selection, 13)
    # Draw once, then vary the prefix without changing the later images.
    size = rng.randint(1, 12)
    take = {"varied": size, "edge": 12, "overload": 13}.get(mode)
    if take is None:
        # Preserve every existing random draw, including all later
        # picture times. The 13 original inputs remain a common prefix.
        extra = random.Random(f"precursor/{seed}/{index}")
        precursor.extend(extra.sample(sorted(set(selection) - set(precursor)), 4))
        if mode in ("sweep", "sweep22"):
            take = (index + seed) % (16 if mode == "sweep" else 22) + 1
        else:
            take = int(mode[-2:])
        if take > 17:
            precursor.extend(extra.sample(sorted(set(selection) - set(precursor)), 6))
    frames = defaultdict(list)
    if mode in ("split16", "split22"):
        frames[180] = precursor[take // 2 : take]
        take //= 2
    frames[start] = cue[:first] + other[:first]
    frames[start + lag] = cue[first:second] + other[first:second]
    frames[start + end] = cue[second:] + other[second:]
    for image in probe["frames"]:
        for electrode in image["cue"]:
            source = rng if electrode < 128 else secondary
            delta = source.randint(-400, -330 if mode == "edge" else 400)
            frames[start + image["at"] + delta].append(electrode)
    return {
        "cue": sorted(precursor[:take]),
        "frames": [{"at": t, "cue": sorted(v)} for t, v in sorted(frames.items())],
    }
