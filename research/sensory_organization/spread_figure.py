"""Show what changes at each phase for the single h exposure at double zoom."""

import numpy as np
from matplotlib.colors import ListedColormap

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .foreground import VIEWS
from .trials import read


def plot(rows, summary):
    # In this view the first test is i. Use only its own prediction spikes
    # and the preceding unlabelled exposure for the upper panels.
    r = next(
        item["records"][0]["response"]
        for item in rows
        if item["description"]["name"] == "fast-h"
        and item["description"]["seed"] == VIEWS.index("zoom2")
    )

    def pixels(trace):
        values = {}
        for t, b in trace["events"]:
            events = int(b, 16)
            for i, p in enumerate(r["pixels"]):
                if events & (3 << (2 + 8 * i)):
                    values[p] = t
        return values

    exposure = pixels(r["exposure"][0])
    test = pixels(r["tests"][0])
    x = min(p % 1280 for p in exposure)
    y = min(p // 1280 for p in exposure)
    fields = [
        ("Beim ersten Bild", {p: 1 for p, t in exposure.items() if t == 301}),
        ("Am Ende der Übung", {p: 1 if t == 301 else 2 for p, t in exposure.items()}),
        (
            "Zu Beginn des Tests",
            {p: 1 if exposure[p] == 301 else 2 for p, t in test.items() if t == 101},
        ),
        (
            "30 µs später",
            {
                p: 3 if t == 131 else 1 if exposure[p] == 301 else 2
                for p, t in test.items()
                if t <= 131
            },
        ),
    ]
    fig = plt.figure(figsize=(12, 7.8))
    title(
        fig,
        "Wie die Nachbarn die letzten sechs Lücken schließen",
        "Eine Übung mit h  ·  erster Test mit i  ·  zweifacher Zoom  ·  jede Kachel entspricht einer Pixelposition",
    )
    for j, (label, field) in enumerate(fields):
        left = 0.045 + j * 0.234
        fig.text(left, 0.79, label, size=12.3, weight="bold")
        ax = fig.add_axes((left, 0.445, 0.205, 0.316))
        a = np.array(
            [
                [field.get(1280 * row + col, 0) for col in range(x, x + 28)]
                for row in range(y, y + 28)
            ]
        )
        if np.count_nonzero(a) != len(field):
            raise ValueError("unexpected projection outside crop")
        ax.pcolormesh(a[::-1], cmap=ListedColormap(["#f6efe5", INK, TEAL, RUST]), vmin=0, vmax=3)
        ax.set_aspect("equal")
        ax.set_axis_off()
        fig.text(left, 0.409, f"{len(field)} aktive Zellen", size=11, weight="bold")
    for col, name, color in [
        (0.045, "Durch den Pixelreiz aktiviert", INK),
        (0.37, "Während der Übung ergänzt", TEAL),
        (0.685, "Beim Abruf ergänzt", RUST),
    ]:
        fig.text(col, 0.354, "■  " + name, color=color, weight="bold", size=11)
    fig.text(
        0.045,
        0.271,
        "In wie vielen Fällen stimmen alle acht übrigen Zeichen?",
        weight="bold",
        size=13.2,
    )
    for i, (k, label) in enumerate(
        [
            ("fast", "Übung und Abruf"),
            ("learning", "Nur Übung"),
            ("recall", "Nur Abruf"),
            ("cut", "Beide aus"),
        ]
    ):
        y = 0.217 - i * 0.047
        n = round(summary[k]["stimuli"]["complete"] * 63)
        fig.text(0.045, y, label, size=10.6, va="center")
        ax = fig.add_axes((0.253, y - 0.01, 0.57, 0.02))
        ax.barh([0], [63], height=1, color=GRAY)
        ax.barh([0], [n], height=1, color=TEAL)
        ax.set_xlim(0, 63)
        ax.set_axis_off()
        fig.text(0.846, y, f"{n} / 63", size=11, weight="bold", va="center")
    fig.text(
        0.045,
        0.015,
        "Die Balken fassen die neun möglichen Übungsbilder in sieben Ansichten zusammen. Geprüft werden beide Vorzeichen.",
        size=10.3,
        color=DIM,
    )
    save(fig, "spread")


if __name__ == "__main__":
    plot(read(DATA / "once.json.gz"), read(DATA / "once-estimates.json.gz")["means"])
