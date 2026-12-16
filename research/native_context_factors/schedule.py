"""Balanced physical stimulus interventions for the native graph."""

from random import Random

from native_context.schedule import CONTEXT_US, CUE_US, TARGET_US

DOSES = (8, 16, 24)
OVERLAPS = (0, 50, 100)
TIMINGS = ("simultaneous", "split", "swapped_phase")


def request(seed, family, dose, overlap, timing, learned):
    rng = Random(family)
    coords = rng.sample(range(256), 256)
    common_count = dose * overlap // 100
    exclusive_count = dose - common_count
    shared = coords[:common_count]
    unique = (coords[24 : 24 + exclusive_count], coords[48 : 48 + exclusive_count])
    cue = coords[72:80]
    outputs = (coords[80:96], coords[96:112])
    mapping = rng.sample(range(2), 2)
    contexts = []
    for i, reserved in enumerate(unique):
        if timing == "simultaneous":
            pulses = [(CONTEXT_US, cell) for cell in (*shared, *reserved)]
        else:
            early = [*shared[: common_count // 2], *reserved[: exclusive_count // 2]]
            late = [*shared[common_count // 2 :], *reserved[exclusive_count // 2 :]]
            if timing == "swapped_phase" and i == 1:
                early, late = late, early
            pulses = [
                *((CONTEXT_US - 500, j) for j in early),
                *((CONTEXT_US + 500, j) for j in late),
            ]
        contexts.append(sorted(pulses))

    # Each cell sees the same bounded perturbation in both contexts.
    offsets = {j: rng.randint(-50, 50) for j in coords[:72]}
    order = [rng.sample(range(2), 2) for _ in range(12)]
    frames = []
    probes = []

    def frame(ctx, include_cue, target=(), probe=False):
        afferents = list(ctx)
        if include_cue:
            afferents.extend((CUE_US, i) for i in cue)
        afferents.extend((TARGET_US, i) for i in target)
        frames.append({"pulses": sorted(afferents), "probe": probe, "cut": []})

    def test(phase):
        for i, ctx in enumerate(contexts):
            for mode in ("full", "alone", "jitter"):
                probes.append(
                    (len(frames), phase, mode, i, mapping[i] if mode != "alone" else -1)
                )
                pulses = (
                    [(t + offsets[j], j) for t, j in ctx] if mode == "jitter" else ctx
                )
                frame(pulses, mode != "alone", probe=True)
        for mode, cued in (("cue", True), ("blank", False)):
            probes.append((len(frames), phase, mode, -1, -1))
            frame([], cued, probe=True)

    test("before")
    for pair in order:
        for i in pair:
            frame(contexts[i], True, target=outputs[mapping[i]])
    test("after")
    return (
        {"seed": seed, "plastic": learned, "frames": frames},
        probes,
        outputs,
        contexts,
    )
