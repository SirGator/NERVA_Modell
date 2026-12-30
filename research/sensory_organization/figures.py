"""Reproducible print figures for the open and held-out comparisons."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from .inputs import BASE
from .measures import average, pairs
from .survey import COUNTS, SHAPES
from .trials import read

DATA = BASE / "results"
INK = "#142e43"
DIM = "#425d70"
TEAL = "#00766c"
RUST = "#b64619"
GRAY = "#dae4e9"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "text.color": INK,
        "xtick.color": DIM,
        "ytick.color": INK,
        "font.size": 11,
        "svg.fonttype": "none",
        "svg.hashsalt": "nerva-views",
        "axes.spines.left": False,
        "axes.spines.right": False,
        "axes.spines.top": False,
        "axes.spines.bottom": False,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
    }
)


def save(fig, name):
    out = BASE / "figures"
    out.mkdir(exist_ok=True)
    path = out / (name + ".svg")
    fig.savefig(path, metadata={"Date": None})
    path.write_text("".join(line.rstrip() + "\n" for line in path.read_text().splitlines()))
    plt.close(fig)


def number(n, plus=False):
    return (f"{n:+.1f}" if plus else f"{n:.1f}").replace(".", ",").replace("-", "−")


def title(fig, main, subtitle):
    fig.text(0.045, 0.925, main, size=19, weight="bold")
    fig.text(0.045, 0.865, subtitle, size=11.5, color=DIM)


def search(means):
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wie häufig folgt die Wahl der geübten Zuordnung?",
        "Offene Suche · 8 Starts · beide Paare nach dem Weiterlernen · neue Ansichten · Wechsel in Prozent",
    )
    palette = LinearSegmentedColormap.from_list("blue", ["#f0f7f8", "#95d8cd", TEAL, "#05444c"])
    palette.set_bad("#f4f4f4")
    bridge = [
        [means[f"h{h}b{b}"]["both"] * 100 if h > 1 or not b else np.nan for b in (0, 1, 3, 6)]
        for h in COUNTS
    ]
    tissue = [
        [
            100 * means[f"h{h}-{key}" if key else f"h{h}b{0 if h == 1 else 3}"]["both"]
            for h in (1, 2, 4)
        ]
        for key in ("", *SHAPES)
    ]

    def heat(box, position, matrix, xlabels, ylabels, heading):
        ax = fig.add_axes(box)
        fig.text(position, 0.77, heading, weight="bold", size=13)
        values = np.array(matrix)
        ax.imshow(values, cmap=palette, vmin=56, vmax=71, aspect="auto")
        ax.set_xticks(range(len(xlabels)), xlabels)
        ax.set_yticks(range(len(ylabels)), ylabels)
        ax.xaxis.tick_top()
        ax.tick_params(pad=8)
        ax.set_xticks(np.arange(-0.5, len(xlabels), 1), minor=True)
        ax.set_yticks(np.arange(-0.5, len(ylabels), 1), minor=True)
        ax.tick_params(which="minor", length=0)
        ax.grid(which="minor", lw=2, color="white")
        for (i, j), v in np.ndenumerate(values):
            txt = number(v) if np.isfinite(v) else "–"
            ax.text(
                j,
                i,
                txt,
                ha="center",
                va="center",
                weight="bold",
                size=12,
                color="white" if v > 64.7 else INK,
            )

    heat(
        (0.105, 0.18, 0.36, 0.50),
        0.045,
        bridge,
        ["0", "1", "3", "6"],
        [f"{h} Teil" + ("e" if h != 1 else "") for h in COUNTS],
        "Brücken pro innerer Zelle",
    )
    heat(
        (0.705, 0.18, 0.253, 0.50),
        0.55,
        tissue,
        ["1 Teil", "2 Teile", "4 Teile"],
        [
            "Gemischt",
            "Sechs Felder",
            "Nachbarschichten",
            "Dichte Gruppen",
            "Dreierzyklus",
            "Innenfelder",
            "Auffächerung",
        ],
        "Innere Form bei fester Teilung",
    )
    fig.text(
        0.045,
        0.093,
        "Dunkler bedeutet mehr Wechsel. Ein Wechsel erfordert zwei richtige Antworten auf dasselbe Bild bei vertauschtem Ziel.",
        size=10,
        color=DIM,
    )
    fig.text(
        0.045,
        0.052,
        "Rechts haben geteilte Netze drei Brücken pro Zelle. Die Auswahl der beiden Folgeversuche beruht auf diesen acht Starts.",
        size=10,
        color=DIM,
    )
    save(fig, "survey")


def differences(x):
    fig = plt.figure(figsize=(12, 6.65))
    title(
        fig,
        "Wie viel bleibt beim Weiterlernen erhalten?",
        "48 neue Starts · Anteil aller Fälle des ersten Paars, die vor und nach dem zweiten Paar richtig sind",
    )
    ax = fig.add_axes((0.37, 0.205, 0.44, 0.53))
    ax.set_xlim(-19, 12)
    ax.set_ylim(-0.6, 5.55)
    ax.axvspan(-5, 5, color="#eef3f6")
    ax.axvline(0, color="#597589", lw=1)
    ax.set_xticks(range(-15, 11, 5), [str(i).replace("-", "−") for i in range(-15, 11, 5)])
    ax.set_xlabel("Unterschied in Prozentpunkten", color=DIM, labelpad=9)
    rows = [
        ("primary", "partition", "16 Teile gegenüber einem Teil"),
        ("primary", "layers", "Schichten gegenüber gemischt · 4 Teile"),
        ("secondary", "one_part_layers", "Schichten gegenüber gemischt · 1 Teil"),
        ("secondary", "vs_no_inner", "16 Teile gegenüber Kern ohne Rückkopplung¹"),
        ("secondary", "vs_fixed_inner", "16 Teile gegenüber festem Kern¹"),
        ("secondary", "flat_vs_fixed", "Lernender gegenüber festem Kern¹"),
    ]
    ax.set_yticks([])
    for y, (family, key, label) in zip((5, 4, 2.7, 1.8, 0.9, 0), rows, strict=True):
        item = x[family][key]["kept"]
        v = 100 * item["mean"]
        a, b = [n * 100 for n in item["interval"]]
        color = TEAL if family == "primary" else RUST
        ax.axhline(y, color=GRAY, lw=0.6, zorder=0)
        ax.plot([a, b], [y, y], color=color, lw=3, solid_capstyle="round")
        ax.plot(v, y, "o", color=color, mec="white", mew=1, ms=10)
        ax.text(
            -0.035, y, label, ha="right", va="center", transform=ax.get_yaxis_transform(), size=10.4
        )
        ax.text(
            1.025,
            y,
            number(v, True) + "  [" + number(a, True) + " bis " + number(b, True) + "]",
            va="center",
            transform=ax.get_yaxis_transform(),
            size=10.5,
            weight="bold",
            color=color,
        )
    fig.text(
        0.045,
        0.082,
        "Türkis zeigt beide vorab gewählten Vergleiche mit 97,5-%-Intervallen. Orange zeigt ergänzende 95-%-Intervalle. Grau markiert ±5 Punkte.",
        size=10,
        color=DIM,
    )
    fig.text(
        0.045,
        0.041,
        "¹ Im ungeteilten Kern sind die inneren Gewichte entweder null oder auf den Anfangswert fixiert. Der Motorweg lernt in beiden Fällen.",
        size=10,
        color=DIM,
    )
    save(fig, "confirmation")


if __name__ == "__main__":
    data = read(DATA / "survey.json.gz")
    selected = [r for r in data if not r["description"]["name"].startswith("frozen-")]
    panel = pairs(selected)
    search({k: average(v) for k, v in panel.items()})
    differences(read(DATA / "confirm-estimates.json.gz"))
