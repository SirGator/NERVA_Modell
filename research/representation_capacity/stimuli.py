"""Deterministic RGB sequences with separable spatial detail and drive controls.

The physical scene is an 8 by 8 grid. Two horizontal samples per cell
make a 16 by 8 input. Fine structure has exactly zero mean within each
macrocell. A fixed transducer uses the signed deviation from RGB 128
for address, gain, and pulse latency. Scene and split metadata belong
to evaluation.
"""

import itertools
import random
from dataclasses import dataclass
from typing import Literal

MACRO_SIDE = 8
HEIGHT = MACRO_SIDE
NEUTRAL = 128
RGB = 3
POLARITIES = 2
FRAME_US = 4_000
CHARGE_UNIT = 64
LEVELS = (32, 48, 64, 48)
REPEAT_US = 1_900

Split = Literal["train", "reference", "probe"]
Pulse = tuple[int, int, float]
Feature = tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class Frame:
    rgb: bytes
    pulses: tuple[Pulse, ...]

    @property
    def charge(self) -> float:
        """Sum of nonnegative pulse amplitudes across all sign addresses."""
        return sum(amplitude for _, _, amplitude in self.pulses)


@dataclass(frozen=True, slots=True)
class Sequence:
    family: int
    split: Split
    scene: int
    variant: int
    width: int
    height: int
    frames: tuple[Frame, ...]

    def pulses(self, frame_us: int = FRAME_US) -> tuple[Pulse, ...]:
        """Concatenate all frames and preserve their relative event timing."""
        if any(t >= frame_us for frame in self.frames for t, _, _ in frame.pulses):
            raise ValueError("frame is shorter than its sensory pulse window")
        return tuple(
            (frame_us * i + t, address, amplitude)
            for i, frame in enumerate(self.frames)
            for t, address, amplitude in frame.pulses
        )


@dataclass(frozen=True, slots=True)
class Pack:
    exposure: tuple[Sequence, ...]
    references: tuple[Sequence, ...]
    probes: tuple[Sequence, ...]


def transduce(
    rgb: bytes, width: int, charge_matched: bool = True, pulses_per_address: int = 1
) -> tuple[Pulse, ...]:
    """Encode darker or brighter channels on opposite lanes with monotone latency."""
    if width not in (MACRO_SIDE, 2 * MACRO_SIDE) or len(rgb) != RGB * width * HEIGHT:
        raise ValueError("unsupported RGB grid")
    if pulses_per_address not in (1, 2):
        raise ValueError("expected one or two pulses per nonneutral address")
    samples_per_macrocell = width // MACRO_SIDE if charge_matched else 1
    scale = CHARGE_UNIT * samples_per_macrocell * pulses_per_address
    pulses = []
    for i, value in enumerate(rgb):
        contrast = value - NEUTRAL
        if contrast:
            address = POLARITIES * i + int(contrast < 0)
            strength = abs(contrast)
            latency = 250 + 12 * (NEUTRAL - strength) + 10 * (i % RGB)
            pulses.extend(
                (latency + repeat * REPEAT_US, address, strength / scale)
                for repeat in range(pulses_per_address)
            )
    return tuple(sorted(pulses))


def _feature(rng: random.Random, location: int) -> Feature:
    return location, rng.randrange(RGB), rng.choice((-1, 1))


def _frame(
    width: int,
    features: tuple[Feature, ...],
    nuisance: tuple[Feature, ...],
    level: int,
    scene: int,
    scenes: int,
    fine_detail: bool,
    charge_matched: bool,
    pulses_per_address: int,
) -> Frame:
    rgb = bytearray([NEUTRAL]) * (RGB * width * HEIGHT)
    samples = width // MACRO_SIDE
    bits = max(1, (scenes - 1).bit_length())
    for i, (loc, channel, sign) in enumerate(features + nuisance):
        y, x = divmod(loc, MACRO_SIDE)
        is_content = i < len(features)
        macro = level if is_content else level // 4
        detail = 0
        if fine_detail and is_content:
            orientation = 1 if scene & (1 << (i % bits)) else -1
            detail = orientation * (macro // 4)
        for sub in range(samples):
            deviation = macro + (detail if sub == 0 else -detail)
            rgb[(y * width + samples * x + sub) * RGB + channel] = (
                NEUTRAL + sign * deviation
            )
    image = bytes(rgb)
    return Frame(image, transduce(image, width, charge_matched, pulses_per_address))


def _variants(
    rng: random.Random,
    free: list[int],
    split: Split,
    repetitions: int,
    nuisance: int,
) -> tuple[tuple[int, tuple[Feature, ...]], ...]:
    if not nuisance:
        ids = range(repetitions)
        if split != "train":
            first = -1 if split == "reference" else -2
            ids = range(first, first - 2 * repetitions, -2)
        return tuple((i, ()) for i in ids)
    # Each third belongs to a different split. All scenes within a variant
    # share the same nuisance, including its channels and polarities.
    pairs = list(itertools.combinations(free, nuisance))
    rng.shuffle(pairs)
    if split == "train":
        start = 0
        stop = len(pairs) // 3
    elif split == "reference":
        start = len(pairs) // 3
        stop = 2 * len(pairs) // 3
    else:
        start = 2 * len(pairs) // 3
        stop = len(pairs)
    if start + repetitions > stop:
        raise ValueError("too few distinct nuisance placements in the split")
    return tuple(
        (i, tuple(_feature(rng, loc) for loc in positions))
        for i, positions in enumerate(pairs)
        if start <= i < start + repetitions
    )


def generate(
    family_seed: int,
    split: Split,
    *,
    width: int = MACRO_SIDE,
    fine_detail: bool = False,
    scenes: int = 4,
    shared: int = 12,
    exclusive: int = 2,
    repetitions: int | None = None,
    nuisance: int = 2,
    charge_matched: bool = True,
    pulses_per_address: int = 1,
) -> tuple[Sequence, ...]:
    """Produce paired sequences for one complete exposure or probe split.

    Separate family seeds change content and nuisances. Within a family, all
    resolutions share scene order, physical geometry and nuisance placements.
    Exposure order varies within each block. Reference and probe order is
    ascending by scene. With `exclusive=0`, scene-dependent information
    exists only in the fine detail. Setting `charge_matched=False` lets the
    finer grid contribute twice as much total drive under the same RGB scene.
    """
    if split not in ("train", "reference", "probe"):
        raise ValueError("unknown split")
    if width not in (MACRO_SIDE, 2 * MACRO_SIDE):
        raise ValueError("expected an 8 by 8 or 16 by 8 grid")
    if fine_detail and width == MACRO_SIDE:
        raise ValueError("fine detail requires two physical samples per macrocell")
    if scenes < 2 or min(shared, exclusive) < 0 or shared + exclusive == 0:
        raise ValueError("invalid scene sizes")
    if nuisance not in (0, 1, 2):
        raise ValueError("expected at most two nuisance sites")
    if repetitions is None:
        repetitions = 16 if split == "train" else 1
    if repetitions < 1:
        raise ValueError("each split needs at least one variant")
    if pulses_per_address not in (1, 2):
        raise ValueError("expected one or two pulses per nonneutral address")
    occupied = shared + scenes * exclusive
    if occupied + nuisance > MACRO_SIDE * MACRO_SIDE:
        raise ValueError("too many stimulus sites")

    content = random.Random(family_seed ^ 0x900C52)
    locations = list(range(MACRO_SIDE * MACRO_SIDE))
    content.shuffle(locations)
    patterns = tuple(_feature(content, loc) for loc in locations[:occupied])
    common = patterns[:shared]
    distinctive = tuple(
        patterns[shared + scene * exclusive : shared + (scene + 1) * exclusive]
        for scene in range(scenes)
    )
    variants = _variants(
        random.Random(family_seed ^ 0x91D390),
        locations[occupied:],
        split,
        repetitions,
        nuisance,
    )
    order = random.Random(family_seed ^ 0x938B11)
    sequences = []
    for variant, perturbation in variants:
        indices = list(range(scenes))
        if split == "train":
            order.shuffle(indices)
        for scene in indices:
            features = common + distinctive[scene]
            frames = tuple(
                _frame(
                    width,
                    features,
                    perturbation,
                    level,
                    scene,
                    scenes,
                    fine_detail,
                    charge_matched,
                    pulses_per_address,
                )
                for level in LEVELS
            )
            sequences.append(
                Sequence(family_seed, split, scene, variant, width, HEIGHT, frames)
            )
    return tuple(sequences)


def pack(
    family_seed: int,
    width: int,
    detail: bool = False,
    *,
    scenes: int = 4,
    shared: int = 12,
    exclusive: int = 2,
    train_repetitions: int = 16,
    test_repetitions: int = 1,
    nuisance: int = 2,
    charge_matched: bool = True,
    pulses_per_address: int = 1,
) -> Pack:
    """Build matching training, reference and probe sequences for one protocol."""
    settings = {
        "width": width,
        "fine_detail": detail,
        "scenes": scenes,
        "shared": shared,
        "exclusive": exclusive,
        "nuisance": nuisance,
        "charge_matched": charge_matched,
        "pulses_per_address": pulses_per_address,
    }
    return Pack(
        generate(family_seed, "train", repetitions=train_repetitions, **settings),
        generate(family_seed, "reference", repetitions=test_repetitions, **settings),
        generate(family_seed, "probe", repetitions=test_repetitions, **settings),
    )
