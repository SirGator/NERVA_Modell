"""Frozen visual families and their analytic frontal centroid bearings."""

SCENES = {
    "arcs": {
        "panels": (
            ("cyan", "octagon", -0.177, 0.054, ((0.018, 0.21, 0.51), (0.065, 0.65, 0.88)), 31),
            ("amber", "wedge", 0.174, -0.049, ((0.52, 0.145, 0.02), (0.94, 0.29, 0.066)), 43),
        ),
        "order": ("up", "wait", "down"),
    },
    "prongs": {
        "panels": (
            ("amber", "cross", -0.154, 0.086, ((0.62, 0.21, 0.055), (0.95, 0.44, 0.085)), 57),
            ("cyan", "fork", 0.187, -0.060, ((0.02, 0.32, 0.65), (0.085, 0.67, 0.95)), 79),
        ),
        "order": ("down", "wait", "up"),
    },
}
DEPTHS = {"near_left": (4, 8), "near_right": (8, 4)}
CASE = (
    ("arcs", "translation", "near_left"), ("arcs", "translation", "near_right"),
    ("prongs", "translation", "near_left"), ("prongs", "translation", "near_right"),
    ("arcs", "rotation", "near_left"), ("arcs", "rotation", "near_right"),
)
TICK = 0.02


def occupied(shape, i, j):
    x, y = i - 3.5, j - 3.5
    match shape:
        case "octagon":
            return abs(x) + abs(y) <= 6
        case "wedge":
            return abs(x) <= 2.4 + j * 0.24
        case "cross":
            return abs(x) < 2.1 or abs(y) < 1.9
        case "fork":
            return y <= -0.5 or abs(x) >= 1.5
        case _:
            raise ValueError(f"unknown silhouette {shape}")


def cells(shape):
    return [(x, y) for y in range(8) for x in range(8) if occupied(shape, x, y)]


def bearing(panel):
    _, shape, x, _, _, _ = panel
    area = cells(shape)
    return x + TICK * sum(i - 3.5 for i, _ in area) / len(area)
