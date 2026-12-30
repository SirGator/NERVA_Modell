"""Separate a missing bridge from a missing geometric replacement in the VGA runs."""

import numpy as np

from sensory_model.region_geometry import ESTIMATES

from .figures import DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read

PARTS = (2, 3, 4, 6, 8, 16)


def measurements(data):
    absent, excluded = (
        np.array([[row[f"h{n}"][k] for row in data.values()] for n in PARTS])
        for k in ("without_next", "lost_without_candidate")
    )
    if not ((0 <= excluded) & (excluded <= absent) & (0 < absent) & (absent <= 256)).all():
        raise ValueError("unusable count of sources without a contact to the next part")
    return absent, excluded


def plot(absent, excluded):
    fig = plt.figure(figsize=(13, 6.4))
    title(
        fig,
        "Wie oft fehlt für eine neue Brücke ein naher Partner?",
        "Reguläres VGA-Modell  ·  256 Kernzellen  ·  24 Starts je Aufteilung  ·  nach zwei Modellsekunden mit Kontaktumbau",
    )
    left = fig.add_axes((0.115, 0.235, 0.315, 0.435))
    right = fig.add_axes((0.605, 0.235, 0.306, 0.435))
    fig.text(0.045, 0.761, "Ohne Brücke in den nächsten Teil", weight="bold", size=13)
    fig.text(0.045, 0.716, "Anzahl der Quellzellen von 256", color=DIM, size=11)
    fig.text(0.533, 0.761, "Davon ohne nahen Ersatzpartner", weight="bold", size=13)
    fig.text(0.533, 0.716, "Anteil unter den Zellen links, je Start berechnet", color=DIM, size=11)
    for ax, values, color, ticks, limit, unit in (
        (left, absent, TEAL, range(0, 251, 50), 256, ""),
        (right, 100 * excluded / absent, RUST, range(0, 31, 10), 32, " %"),
    ):
        for i, row in enumerate(values):
            median = np.median(row)
            ax.scatter(
                row, i + np.linspace(-0.25, 0.25, len(row)), color=color, alpha=0.56, s=14, lw=0
            )
            ax.plot(median, i, "|", color=INK, mew=2.6, markersize=15)
            ax.text(1.05 * limit, i, number(median) + unit, weight="bold", va="center", size=10)
        ax.set_yticks(range(len(PARTS)), [f"{n} Teile" for n in PARTS], fontsize=10)
        ax.set_xticks(ticks, [str(t) + unit for t in ticks], fontsize=10)
        ax.set_xlim(-limit * 0.025, limit)
        ax.set_ylim(len(PARTS) - 0.5, -0.5)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRAY)
    fig.text(
        0.045,
        0.111,
        "Ein Punkt je Start. Der dunkle Strich und die Zahl geben den Median an. Beide Diagramme zeigen dieselben Netze.",
        color=DIM,
        size=10.6,
    )
    fig.text(
        0.045,
        0.063,
        "Der Suchradius beträgt 0,25. Ein nahes Ziel ist eine räumliche Möglichkeit. Ob ein Kontakt entsteht und bleibt, hängt von weiteren Regeln ab.",
        color=DIM,
        size=10.2,
    )
    return fig


if __name__ == "__main__":
    absent, excluded = measurements(read(ESTIMATES))
    for n, a, e in zip(PARTS, absent, excluded, strict=True):
        print(f"{n} parts: {(a - e).sum()} of {a.sum()} have a nearby target")
    save(plot(absent, excluded), "region-geometry")
