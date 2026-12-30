"""Plot measured pixel changes and three native neural populations on the same coordinates."""

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .foreground import KEYS, VIEWS, raw
from .trials import read


def plot(rows, results):
    view = "bold"
    key = "x"

    def select(k):
        return next(
            r["records"][0]["response"]
            for r in rows
            if r["description"]["name"] == k and r["description"]["seed"] == VIEWS.index(view)
        )

    data = select("both")
    i = KEYS.index(key)
    tsp = {t: int(b, 16) for t, b in data["tests"][i]["events"]}
    original = {p: rgb[0] / 255 for p, rgb in raw("stimuli")[view, key]}
    pred = {
        p: ((tsp[201] >> (4 + 8 * j)) & 1) - ((tsp[201] >> (6 + 8 * j)) & 1)
        for j, p in enumerate(data["pixels"])
    }

    def sign(r):
        return {abs(p) - 1: 1 if p > 0 else -1 for p in r["signal"]}

    cleaned = sign(data["tests"][i])
    reference = sign(select("fixed")["tests"][10 + i])
    if cleaned != reference:
        raise ValueError("the illustrated case is not recovered")
    first = min(p % 1280 for p in original)
    upper = min(p // 1280 for p in original)
    cmap = LinearSegmentedColormap.from_list("signed", [RUST, "#f2f6f7", TEAL])
    fig = plt.figure(figsize=(12, 7.7))
    title(
        fig,
        "Wie die Vorstufe das verdeckte x wiederfindet",
        "Fettdruck  ·  alle Ausschnitte zeigen dieselben Pixel  ·  Grün bedeutet heller, Orange dunkler",
    )
    panels = [
        ("1   RGB-Änderung", original),
        ("2   Vorhersage", pred),
        ("3   Restaktivität", cleaned),
        ("4   Ruhige Referenz", reference),
    ]
    for j, (label, values) in enumerate(panels):
        x = 0.045 + 0.235 * j
        fig.text(x, 0.79, label, size=12.4, weight="bold")
        ax = fig.add_axes((x, 0.435, 0.203, 0.32))
        img = np.array(
            [
                [values.get(y * 1280 + c, 0) for c in range(first - 1, first + 21)]
                for y in range(upper - 1, upper + 20)
            ]
        )
        ax.pcolormesh(img[::-1], vmin=-1, vmax=1, cmap=cmap, shading="flat")
        ax.set_aspect("equal")
        ax.set_axis_off()
    fig.text(
        0.045,
        0.375,
        "Genaue Übereinstimmungen nach drei unbeschrifteten Änderungen je Ansicht",
        size=13,
        weight="bold",
    )
    for j, (k, label) in enumerate(
        (
            ("both", "Beide Vorzeichen"),
            ("either", "Ein Vorzeichen genügt"),
            ("point", "Ohne Nachbarwege"),
            ("fixed", "Lernen aus"),
        )
    ):
        y = 0.29 - 0.064 * j
        fig.text(0.045, y, label, size=10.6, color=INK, va="center")
        for a, (src, c) in enumerate((("stimuli", TEAL), ("still", INK))):
            x = 0.258 + 0.37 * a
            ax = fig.add_axes((x, y - 0.012, 0.204, 0.023))
            value = round(results[k][src]["exact"] * 42)
            ax.barh([0], [42], height=1, color=GRAY)
            ax.barh([0], [value], height=1, color=c)
            ax.set_xlim(0, 42)
            ax.set_axis_off()
            fig.text(x + 0.218, y, f"{value} / 42", weight="bold", color=c, size=11, va="center")
    fig.text(0.258, 0.326, "Cursor bewegt", size=10.5, weight="bold", color=TEAL)
    fig.text(0.628, 0.326, "Cursor ruht", size=10.5, weight="bold", color=INK)
    fig.text(
        0.045,
        0.023,
        "Jedes Netz sieht beide Aufnahmen. Geprüft werden jeweils alle 24 Elektroden der sechs zurückgehaltenen Zeichen.",
        size=10.6,
        color=DIM,
    )
    save(fig, "foreground")


if __name__ == "__main__":
    plot(read(DATA / "polar.json.gz"), read(DATA / "polar-estimates.json.gz")["means"])
