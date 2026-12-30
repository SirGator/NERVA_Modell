"""Persist the source limit and show rasterized questions within each recorded cursor."""

from functools import cache

from sensory_organization.alignment import shift
from sensory_organization.foreground import raw

from .glyph_inputs import QUESTIONS as EXTRA
from .glyph_inputs import inputs

PAIRS = ("wg", EXTRA, EXTRA[::-1])
RATES = {
    "source": None,
    "uniform": (255, 255, 0.75),
    "low": (15, 15, 0.5),
    "high": (240, 240, 0.5),
    "reverse": (240, 15, 0.5),
}


def configure(settings, profile):
    if profile not in RATES:
        raise ValueError("Unbekannte Verteilung der Lernraten.")
    settings["threshold"] = 1.025
    settings["regulator"].update(low=0.21, high=0.45)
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
    if letter not in EXTRA:
        return raw("stimuli" if moving else "still")[view, letter]
    if view not in inputs():
        raise ValueError("Für diese Ansicht fehlen die gerasterten Fragen u und f.")
    cursor = displacement(view)
    template = inputs()[view][letter]

    def center(points):
        y, x = zip(*(divmod(i, 1280) for i in points), strict=True)
        return (min(x) + max(x)) // 2, (min(y) + max(y)) // 2

    cx, cy = center(p for p, d in cursor.items() if d < 0)
    x, y = center(p for p, _ in template)
    letter_pixels = shift(template, cx - x, cy - y)
    if any(cursor.get(p) != -255 for p, _ in letter_pixels):
        raise ValueError("Frage ragt über das Cursorfeld hinaus.")
    if not moving:
        return letter_pixels
    result = cursor.copy()
    for p, rgb in letter_pixels:
        result[p] += rgb[0]
    return [[p, [d] * 3] for p, d in sorted(result.items()) if d]
