"""Plot measured contact trajectories and within-part fractions for each VGA start."""

import numpy as np

from sensory_model.audit_visual_growth import evaluate
from sensory_model.cohort import records
from sensory_model.visual_growth import ARCHIVE

from .figures import DIM, GRAY, INK, RUST, TEAL, number, plt, save, title


def plot(x):
    runs = list(x["starts"].values())
    fig = plt.figure(figsize=(13, 6.7))
    title(
        fig,
        "Wie verändert sich die anfängliche Verschaltung?",
        "Reguläres Sehmodell im VGA-Gast  ·  24 Starts pro Variante  ·  256 Kernzellen  ·  40 Fenster zu je 50 ms",
    )
    fig.text(0.045, 0.77, "Kontakte im Kern", weight="bold", size=13.3)
    fig.text(0.542, 0.77, "Anteil innerhalb derselben Hemisphäre", weight="bold", size=13.3)
    fig.text(0.045, 0.715, "Median und mittlere 50 % der Starts", color=DIM, size=10.6)
    fig.text(
        0.542,
        0.715,
        "Nach zwei Modellsekunden  ·  Punkte je Start und Median",
        color=DIM,
        size=10.6,
    )
    left = fig.add_axes((0.09, 0.28, 0.39, 0.39))
    left.set_axisbelow(True)
    left.grid(axis="y", color=GRAY)
    left.set_xlim(0, 2000)
    left.set_ylim(0, 1250)
    left.set_xticks([0, 400, 800, 1200, 1600, 2000], ["0", "0,4", "0,8", "1,2", "1,6", "2,0"])
    left.set_xlabel("Neuronale Zeit in Sekunden", color=DIM, labelpad=10)
    left.set_yticks([0, 300, 600, 900, 1200], ["0", "300", "600", "900", "1.200"])
    left.tick_params(pad=7, labelsize=10)
    instants = np.arange(0, 2050, 50)
    for name, colour, text in [
        ("native", TEAL, "Räumlich"),
        ("h4_clusters", RUST, "4 Teile mit Zellgruppen"),
    ]:
        traces = [[r[name]["initial"]["count"], *r[name]["curve"]] for r in runs]
        lo, med, hi = np.percentile(traces, [25, 50, 75], axis=0)
        left.fill_between(instants, lo, hi, color=colour, alpha=0.15, step="post")
        left.step(instants, med, where="post", color=colour, linewidth=2.2, label=text)
    fixed = {tuple(r["fixed_" + k]["curve"]) for r in runs for k in ("native", "h4_clusters")}
    if fixed != {(1024,) * 40}:
        raise ValueError("fixed topology changed")
    left.axhline(1024, color=INK, ls="--", lw=1.6, label="Fest")
    left.legend(
        ncol=3,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.31),
        frameon=False,
        handlelength=1.8,
        columnspacing=1.25,
        fontsize=10,
    )
    right = fig.add_axes((0.645, 0.28, 0.299, 0.39))
    right.set_axisbelow(True)
    right.grid(axis="x", color=GRAY)
    right.set_xlim(0, 100)
    right.set_ylim(2.62, -0.62)
    right.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100 %"])
    right.set_yticks(range(3), ["Gemischt", "Schichten", "Zellgruppen"])
    right.tick_params(pad=8, labelsize=10.3)
    right.axvline(100 * 63 / 255, color=INK, ls="--", lw=1.1, zorder=1)
    for i, layout in enumerate(("h4", "h4_layers", "h4_clusters")):
        for stage, shift, colour, label in (
            ("retained", -0.17, TEAL, "Ursprünglich und erhalten"),
            ("grown", 0.17, RUST, "Neu und erhalten"),
        ):
            values = np.array([100 * r[layout][stage]["fraction"] for r in runs])
            row = i + shift
            right.scatter(
                values,
                row + np.linspace(-0.085, 0.085, len(values)),
                s=20,
                facecolors=colour,
                alpha=0.48,
                edgecolors="none",
                label=label if not i else None,
            )
            med = np.median(values)
            right.scatter(
                med, row, s=80, marker="D", c=colour, edgecolors="white", linewidths=1.25, zorder=4
            )
            right.text(
                values.max() + 2.1,
                row,
                number(med) + " %",
                va="center",
                color=colour,
                size=10.1,
                weight="bold",
            )
    right.legend(
        loc="upper center",
        ncol=2,
        bbox_to_anchor=(0.35, -0.31),
        frameon=False,
        fontsize=10,
        columnspacing=1.4,
        handletextpad=0.1,
    )
    fig.text(
        0.045,
        0.045,
        "Die gestrichelte Linie rechts markiert 24,7 % bei zufälliger Einteilung in vier gleich große Teile. Sie dient der Orientierung.",
        size=10.3,
        color=DIM,
    )
    save(fig, "visual-growth")


if __name__ == "__main__":
    plot(evaluate(records(ARCHIVE)))
