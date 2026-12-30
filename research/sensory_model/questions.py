"""Persist the source limit and show rasterized questions within each recorded cursor."""

from functools import cache

from sensory_organization.alignment import shift
from sensory_organization.foreground import raw

from .glyph_inputs import ALL, ALPHABETS, inputs
from .glyph_inputs import QUESTIONS as EXTRA

NEW_PAIRS = tuple("".join(pair) for pair in zip(*ALPHABETS, strict=True))
PAIRS = ("wg", EXTRA, EXTRA[::-1], *NEW_PAIRS, *(pair[::-1] for pair in NEW_PAIRS))
RATES = {
    "source": None,
    "uniform": (255, 255, 0.75),
    "low": (15, 15, 0.5),
    "high": (240, 240, 0.5),
    "reverse": (240, 15, 0.5),
}
PROFILES = (*RATES, "target", "threshold")


def configure(settings, profile):
    if profile not in PROFILES:
        raise ValueError("Unbekannte Einstellungen der Frageverbindungen.")
    settings["threshold"] = 1.025
    settings["regulator"].update(low=0.21, high=0.45)
    if profile in ("target", "threshold"):
        # Match the total allowed weight at the 64 targets or keep the
        # smaller original caps, with the same threshold distribution.
        scale = 5.2 / (1.075 + 1.0) if profile == "target" else 1.0
        settings["maintenance"]["caps"] = {"gate": 1.075 * scale, "prediction": scale, "motor": 0.5}
        return
    settings["maintenance"]["caps"] = {"motor": 0.5, "question": 1.3}
    if rate := RATES[profile]:
        gate, prediction, scale = rate
        settings["slow"] = {"gate": gate, "prediction": prediction, "scale": scale}


@cache
def displacement(view):
    # The moving and resting h share their glyph. Their difference gives
    # the measured signed cursor displacement for this view.
    frames = [{p: c[0] for p, c in raw(key)[view, "h"]} for key in ("stimuli", "still")]
    moving, still = frames
    cursor = {p: moving.get(p, 0) - still.get(p, 0) for p in set(moving) | set(still)}
    if set(cursor.values()) - {-255, 0, 255}:
        raise ValueError("Uneindeutiger Cursor in der Aufnahme.")
    return {p: d for p, d in cursor.items() if d}


@cache
def picture(view, letter, moving):
    if letter not in ALL:
        return raw("stimuli" if moving else "still")[view, letter]
    if view not in inputs():
        raise ValueError("Für diese Ansicht fehlen die gerasterten Fragen.")
    cursor = displacement(view)
    template = inputs()[view][letter]

    def center(points):
        y, x = zip(*(divmod(i, 1280) for i in points), strict=True)
        return (min(x) + max(x)) // 2, (min(y) + max(y)) // 2

    cx, cy = center(p for p, d in cursor.items() if d < 0)
    x, y = center(p for p, _ in template)
    letter_pixels = shift(template, cx - x, cy - y)
    if not moving:
        return letter_pixels
    result = cursor.copy()
    for p, rgb in letter_pixels:
        # Some bold glyphs extend one column past the vacated cursor.
        # Preserve these physical pixels on the unchanged background.
        result[p] = result.get(p, 0) + rgb[0]
        if result[p] > 255:
            raise ValueError("Frage überdeckt den neuen Cursor.")
    return [[p, [d] * 3] for p, d in sorted(result.items()) if d]
