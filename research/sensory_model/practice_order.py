"""Interleave equally long streams without changing the order within either one."""


def weave(old, new, spacing):
    if (
        type(spacing) is not int
        or not spacing
        or not old
        or len(old) != len(new)
        or len(old) % abs(spacing)
    ):
        raise ValueError(
            "Für den Wechsel werden zwei gleich lange Folgen und eine passende Blockgröße gebraucht."
        )
    first, second = (new, old) if spacing > 0 else (old, new)
    size = abs(spacing)
    output = []
    for j in range(0, len(old), size):
        output.extend(first[j : j + size])
        output.extend(second[j : j + size])
    return output
