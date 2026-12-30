"""Identify the presynaptic visual field for each of the 4,096 motor contacts."""

from .audit_draw import Draw


def routes(seed, dual):
    if dual["routing"] not in ("mixed", "blocks", "interleaved", "segregated"):
        raise ValueError("unapproved dual field layout")
    rng = Draw(seed ^ 0x5D84FCEA)
    rows = []
    for _ in range(4):
        order = list(range(128))
        if dual["routing"] == "mixed":
            rng.shuffle(order)
        chosen = set(order[64:])
        if dual["routing"] == "interleaved":
            chosen = set(range(1, 128, 2))
        if dual["routing"] == "segregated":
            chosen = set()
        for reverse in (dual["reverse"], not dual["reverse"]):
            rows.append(tuple((i in chosen) != reverse for i in range(128)))
    return tuple(zip(*(rows * 4), strict=True))
