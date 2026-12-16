"""Generate physical pulses. The graph never receives the paired answer keys."""

from random import Random

CONTEXT_US = 16_000
CUE_US = 17_250
TARGET_US = 18_850
WINDOW_US = (17_500, 20_250)
ARMS = ("learned", "frozen", "unpaired", "swapped")
PHASES = ("before", "after", "rest", "interference", "reversal")
MODES = ("joint", "context_only", "early_context", "partial", "cue_only", "empty")


def request(seed, family, arm):
    rng = Random(family)
    coords = rng.sample(range(256), 256)
    contexts = (coords[:8], coords[32:40])
    cue = coords[64:72]
    outputs = (coords[96:112], coords[112:128])
    order = [0, 1]
    rng.shuffle(order)
    if arm == "swapped":
        order.reverse()
    frames = []
    probes = []

    def frame(*stimuli, probe=False):
        pulses = sorted((t, i) for t, cells in stimuli for i in cells)
        frames.append({"pulses": pulses, "probe": probe, "cut": []})

    def test(phase, mapping):
        for mode in MODES:
            for i, context in enumerate(contexts if mode in MODES[:4] else [()]):
                visible = mode in ("joint", "early_context", "partial", "cue_only")
                retained = context[:6] if mode == "partial" else context
                context_time = (
                    CONTEXT_US - 12_000 if mode == "early_context" else CONTEXT_US
                )
                probes.append((len(frames), phase, mode, i, mapping[i]))
                frame(
                    (context_time, retained),
                    (CUE_US, cue if visible else []),
                    probe=True,
                )

    def train(mapping):
        for _ in range(12):
            for i in rng.sample(range(2), 2):
                at = TARGET_US + (10_000 if arm == "unpaired" else 0)
                frame(
                    (CONTEXT_US, contexts[i]), (CUE_US, cue), (at, outputs[mapping[i]])
                )

    test("before", order)
    train(order)
    test("after", order)
    for _ in range(32):
        frame()
    test("rest", order)
    for _ in range(12):
        for i in rng.sample((128, 160), 2):
            frame(
                (CONTEXT_US, coords[i : i + 8]),
                (CUE_US, coords[i + 8 : i + 16]),
                (TARGET_US, coords[i + 16 : i + 32]),
            )
    test("interference", order)
    reverse = order[::-1]
    train(reverse)
    test("reversal", reverse)
    return {"seed": seed, "plastic": arm != "frozen", "frames": frames}, probes, outputs


def response(spikes, outputs):
    active = {i for t, i in spikes if WINDOW_US[0] <= t <= WINDOW_US[1]}
    counts = [len(active.intersection(group)) for group in outputs]
    choice = next(
        (i for i in range(2) if counts[i] >= 4 and counts[i] - counts[1 - i] >= 2), -1
    )
    return counts, choice
