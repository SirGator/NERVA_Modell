"""Identify the presynaptic field for each visual, predictive and motor contact."""

from .audit_draw import Draw


def routes(seed, dual):
    return partition(seed ^ 0x5D84FCEA, dual)


def questions(seed, dual):
    if not dual or "questions" not in dual:
        return None
    settings = dual["questions"]
    selection = partition(seed ^ 0xD8434A61, settings)
    if not settings["opposite"]:
        return selection, selection
    return selection, tuple(tuple(not v for v in row) for row in selection)


def partition(key, dual):
    if dual["routing"] not in ("mixed", "blocks", "interleaved", "segregated"):
        raise ValueError("unapproved dual field layout")
    rng = Draw(key)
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
