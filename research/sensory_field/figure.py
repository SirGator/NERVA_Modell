"""Plot the two confirmation cohorts, one mark per network initialization."""
import argparse
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from .report import ROOT, groups, successes

LABELS = {
    "compact": "Bisherige Verdichtung",
    "regulated": "RGB, unabhängige Ziele",
    "repeated_frozen": "Wiederholt, eingefroren",
    "repeated": "Wiederholt, reguliert",
    "repeated_no_gain": "Wiederholt, ohne Zusatzregel",
    "repeated_no_gain_fixed_eye": "Ohne Zusatzregel, feste Afferenzen",
}
COLOURS = ("#007e75", "#ba4517")
INK = "#172d43"


def draw(path):
    data = groups(ROOT)
    fig, grid = plt.subplots(1, 2, figsize=(12.7, 5.85), sharey=True)
    fig.subplots_adjust(left=.275, right=.97, top=.74, bottom=.16, wspace=.12)
    fig.text(.028, .925, "Welche Information erreicht die entfernten Zellen?",
             fontsize=18, color=INK, fontweight="bold")
    fig.text(.029, .864, "Eindeutige Zuordnungen je Startwert  ·  36 Prüfungen aus vier Darstellungen  ·  9 Zeichen",
             fontsize=11, color=INK)
    for ax, name, title in zip(grid, ("check_still", "check_stimuli"),
                               ("Cursor bleibt am selben Ort", "Cursor bewegt sich mit"), strict=True):
        ax.set_title(title, fontsize=12, color=INK, fontweight="bold", loc="left", pad=10)
        ax.set_yticks(range(6), labels=LABELS.values())
        ax.set_xlim(-1, 37)
        ax.set_ylim(5.5, -.5)
        ax.set_xticks(range(0, 37, 6))
        ax.spines[:].set_visible(False)
        ax.tick_params(colors=INK, length=0, pad=8, labelsize=10)
        ax.grid(axis="x", color="#dde6ed", linewidth=.7, zorder=-3)
        ax.set_axisbelow(True)
        for i, arm in enumerate(LABELS):
            if i % 2 == 0:
                ax.axhspan(i-.5, i+.5, color="#f4f7f9", zorder=-4)
            for tag, offset, c in zip(("eye", "tissue"), (-.17, .17), COLOURS, strict=True):
                x = [successes(row, tag) for row in data[name][arm].values()]
                ranks = defaultdict(int)
                y = []
                for value in x:
                    y.append(i+offset+(ranks[value]-(x.count(value)-1)/2)*.027)
                    ranks[value] += 1
                ax.scatter(x, y, color=c, s=22, alpha=.50, linewidth=0)
                ax.scatter(sum(x)/len(x), i+offset, color=c, s=65, marker="D",
                           edgecolor="white", linewidth=.9, zorder=5)
    legend = [Line2D([], [], marker="o", markersize=7, color=c, linestyle="none", label=s)
              for c, s in zip(COLOURS, ("Rezeptorzellen bei Ankunft", "Entfernte Zellen bis 16 ms"))]
    legend.append(Line2D([], [], marker="D", color=INK, markersize=7,
                         linestyle="none", label="Mittelwert aus 12 Startwerten"))
    fig.legend(handles=legend, loc="lower left", bbox_to_anchor=(.018,.015), frameon=False,
               ncol=3, fontsize=10, labelcolor=INK, columnspacing=2.7, handletextpad=.45)
    fig.savefig(path, dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    draw(parser.parse_args().output)
