"""Plot measured graph reachability in the archived VGA cohort."""

import numpy as np

from sensory_model.region_paths import ESTIMATES
from sensory_model.region_turnover import ESTIMATES as TURNOVER

from .figures import DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot():
    data = read(ESTIMATES)["starts"]
    times = read(TURNOVER)
    fig = plt.figure(figsize=(13, 6.6))
    title(
        fig,
        "Wie viele Zellpaare verbindet ein gerichteter Weg?",
        "256 Kernzellen  ·  65.280 mögliche Paare  ·  24 Starts pro Schaltung  ·  regulärer VGA-Gast",
    )
    fig.text(0.045, 0.773, "Vier Teile mit gemischter Verschaltung", weight="bold", size=13)
    fig.text(0.533, 0.773, "Nach zwei Modellsekunden mit Umbau", weight="bold", size=13)
    fig.text(0.045, 0.724, "Je Start eine Linie, Median in Orange", color=DIM, size=10.6)
    fig.text(0.533, 0.724, "Je Start ein Punkt, Median als Strich und Zahl", color=DIM, size=10.6)
    left = fig.add_axes((0.084, 0.224, 0.358, 0.438))

    def percent(v):
        return 100 * v["reachable"] / 65280

    series = np.array(
        [
            [
                percent(row["h4"]["start"]),
                *[percent(times[s]["h4"][t]) for t in ("300", "400", "2000")],
            ]
            for s, row in data.items()
        ]
    )
    left.set_axisbelow(True)
    left.grid(axis="y", color=GRAY)
    left.plot(series.T, color=TEAL, lw=1, alpha=0.27)
    med = np.median(series, axis=0)
    left.plot(med, "o-", lw=2.4, color=RUST)
    left.set_xticks(range(4), ["Start", "300 ms", "400 ms", "2 s"])
    left.set_yticks(range(0, 101, 20), [f"{i} %" for i in range(0, 101, 20)])
    left.set_ylim(-1, 106)
    left.set_xlim(-0.15, 3.15)
    for i in (0, 1, 2, 3):
        left.annotate(
            number(med[i]) + " %",
            (i, med[i]),
            ha="center",
            textcoords="offset points",
            xytext=(0, -18 if i < 2 else 35),
            color=RUST,
            weight="bold",
            size=10,
        )
    right = fig.add_axes((0.647, 0.225, 0.25, 0.444))
    names = ["native", "h1", "h2", "h3", "h4", "h4_layers", "h4_clusters", "h6", "h8", "h16"]
    labels = [
        "Räumlich",
        "1 Teil",
        "2 Teile",
        "3 Teile",
        "4 Teile",
        "4 mit Schichten",
        "4 mit Gruppen",
        "6 Teile",
        "8 Teile",
        "16 Teile",
    ]
    for i, k in enumerate(names):
        x = sorted(percent(r[k]["end"]) for r in data.values())
        right.scatter(
            x, [i + 0.15 * ((j % 3) - 1) for j in range(len(x))], color=TEAL, s=13, alpha=0.52, lw=0
        )
        right.plot(np.median(x), i, "|", markersize=13, color=INK, mew=2.5)
        right.text(
            46,
            i,
            number(np.median(x)) + " %",
            ha="left",
            va="center",
            color=INK,
            weight="bold",
            size=10,
        )
    right.set_yticks(range(10), labels, fontsize=10)
    right.set_xticks(range(0, 41, 10), [f"{i} %" for i in range(0, 41, 10)])
    right.set_xlim(0, 44)
    right.set_ylim(9.6, -0.6)
    right.set_axisbelow(True)
    right.grid(axis="x", color=GRAY)
    fig.text(
        0.045,
        0.104,
        "Links sind die Messpunkte gleichmäßig angeordnet. Rechts ist die Skala vergrößert. Die feste Vierergruppe blieb bei 100 %.",
        color=DIM,
        size=10.4,
    )
    fig.text(
        0.045,
        0.060,
        "Ein Weg zählt unabhängig von Gewicht, Hemmung und Schwelle. Die Grafik misst keine richtige Handlung.",
        color=DIM,
        size=10.4,
    )
    return fig


if __name__ == "__main__":
    save(plot(), "region-paths")
