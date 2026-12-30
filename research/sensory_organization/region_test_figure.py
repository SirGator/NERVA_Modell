"""Plot the spatial control, including every tested region, after a cue delay."""

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from sensory_model.region_local import ARCHIVE, COUNTS, summarize

from .figures import DIM, INK, TEAL, plt, save, title
from .trials import read


def plot():
    data = summarize(read(ARCHIVE))["means"]
    fig = plt.figure(figsize=(13, 6.65))
    title(
        fig,
        "Wo bleibt der Hinweis nach der Pause erkennbar?",
        "24 neue Netzstarts  ·  48 verschobene Bildpaare je Feld  ·  identisches Folgebild  ·  64 Zellen je Teil",
    )
    names = {
        "same": "Keine",
        "dispersed": "64 verteilt",
        "local": "64 in Teil 2",
        "distant": "64 in Teil 4",
        "slow": "Alle 256",
    }
    fig.text(0.045, 0.75, "Längere Membranzeit", size=12, weight="bold")
    palette = LinearSegmentedColormap.from_list("memory", ["#eef5f7", "#a2dcd1", TEAL, "#064a49"])
    for x, gap in [(0.235, 16), (0.606, 80)]:
        fig.text(x, 0.75, f"Nach {gap} ms", size=13, weight="bold")
        ax = fig.add_axes((x, 0.235, 0.335, 0.42))
        values = np.array(
            [
                [data[f"part{i}_{gap}"][list(COUNTS).index(arm)] for i in range(1, 5)]
                for arm in names
            ]
        )
        ax.imshow(values, cmap=palette, aspect="auto", vmin=0, vmax=1)
        ax.set_xticks(range(4), [f"Teil {i}" for i in range(1, 5)])
        ax.xaxis.tick_top()
        ax.set_yticks(range(5), list(names.values()) if gap == 16 else [""] * 5)
        ax.tick_params(pad=8)
        ax.set_xticks(np.arange(0.5, 3.8, 1), minor=True)
        ax.set_yticks(np.arange(0.5, 4.8, 1), minor=True)
        ax.tick_params(which="minor", length=0)
        ax.grid(which="minor", color="white", linewidth=2)
        for (i, j), rate in np.ndenumerate(values):
            ax.text(
                j,
                i,
                str(round(rate * 48)),
                ha="center",
                va="center",
                weight="bold",
                size=13,
                color="white" if rate >= 0.54 else INK,
            )
    fig.text(
        0.045,
        0.126,
        "Jede Zahl zählt Paare, bei denen beide Hinweise am Impulsmuster des jeweiligen Teils erkennbar waren.",
        color=DIM,
        size=11,
    )
    fig.text(
        0.045,
        0.068,
        "Bei längerer Membranzeit in Teil 2 steigen die Treffer nach 80 ms von 2 auf 20. Die stabile Tastenwahl bleibt bei 0 von 24 Starts.",
        color=INK,
        size=10.6,
        weight="bold",
    )
    return fig


if __name__ == "__main__":
    save(plot(), "region-test")
