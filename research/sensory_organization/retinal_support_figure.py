"""Show individual lost strokes and admitted noise beside the complete-image counts."""

from itertools import product

from matplotlib.patches import Rectangle

from sensory_model.cohort import records
from sensory_model.retinal_support import KEYS, MODES

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x, examples):
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wenn die Nachbarschaft einen Strich rettet",
        "63 Bilder pro Spalte   ·   identische Bewegungsübung am Cursor   ·   gleiche Zahl von Zellen und Kontakten",
    )
    fig.text(0.045, 0.758, "Ein i am früheren Cursorort", size=13.3, weight="bold")
    fig.text(0.045, 0.696, "Zwei negative Störpixel oben links", size=10.6, color=DIM)
    for i, (k, label) in enumerate((("core", "Kern"), ("two", "Mit Rand"), ("learn", "Gelernt"))):
        left = 0.045 + 0.135 * i
        ax = fig.add_axes((left, 0.285, 0.115, 0.325), aspect="equal")
        ax.set(xlim=(-0.7, 9.7), ylim=(13.7, -0.7), xticks=[], yticks=[])
        ax.set_title(label, pad=7, fontsize=10.5, weight="bold")
        frame = examples[k]
        seen = set(frame["supported"])
        raw = {p for p in frame["signal"] if p > 0}
        for col, row in product(range(10), range(14)):
            p = (264 + row) * 1280 + 381 + col + 1
            color = TEAL if p in seen else RUST if -p in seen else "white"
            line = RUST if p in raw - seen else GRAY if color == "white" else color
            ax.add_patch(
                Rectangle(
                    (col - 0.405, row - 0.405),
                    0.81,
                    0.81,
                    facecolor=color,
                    edgecolor=line,
                    lw=1.3 if p in raw - seen else 0.55,
                )
            )
        ax.text(
            0.5,
            -0.13,
            f"{len(raw - seen)} fehlen   ·   {len(seen - raw)} extra",
            size=9.6,
            color=DIM,
            ha="center",
            transform=ax.transAxes,
        )
    fig.text(0.045, 0.146, "Grün zeigt übertragene Zeichenpixel.", size=10.2, color=TEAL)
    fig.text(0.045, 0.09, "Orange zeigt fehlende oder zusätzliche Pixel.", size=10.2, color=RUST)
    fig.text(0.488, 0.758, "Bilder mit unverändertem Muster", size=13.3, weight="bold")
    fig.text(0.488, 0.696, "Alle 24 Elektroden müssen übereinstimmen.", size=10.6, color=DIM)
    modes = ("move", "off", "two_off", "known_off", "line")
    labels = ("Ohne", "1 fern", "2 fern", "2 alt", "3 Reihe")
    conditions = (
        ("relay", "Direkt"),
        ("one", "Ein Nachbar"),
        ("core", "Kern"),
        ("two", "Mit Rand"),
        ("learn", "Gelernt"),
        ("three", "Drei Nachbarn"),
    )
    ax = fig.add_axes((0.617, 0.22, 0.346, 0.389))
    ax.set(
        xlim=(0, len(modes)),
        ylim=(len(conditions), 0),
        xticks=[i + 0.5 for i in range(len(modes))],
        xticklabels=labels,
        yticks=[i + 0.5 for i in range(len(conditions))],
        yticklabels=[label for k, label in conditions],
    )
    ax.xaxis.tick_top()
    ax.tick_params(pad=5, labelsize=10.3)
    for j, (k, label) in enumerate(conditions):
        for i, m in enumerate(modes):
            y = x["means"][k][m]["exact"]
            face, ink = (TEAL, "white") if y == 63 else ("#e5eff1", INK) if y else ("#f7e6dd", RUST)
            ax.add_patch(
                Rectangle((i + 0.025, j + 0.046), 0.95, 0.908, facecolor=face, edgecolor="none")
            )
            ax.text(
                i + 0.5,
                j + 0.5,
                str(y),
                ha="center",
                va="center",
                color=ink,
                size=11,
                weight="bold",
            )
    fig.text(0.488, 0.146, "„Alt“ bezeichnet den früheren Cursorort.", size=10.2, color=DIM)
    fig.text(0.488, 0.09, "Die Dreierreihe erscheint bei ruhendem Cursor.", size=10.2, color=DIM)
    save(fig, "retinal_support")


if __name__ == "__main__":
    directory = DATA.parent.parent / "sensory_model/results"
    index = list(product(MODES, KEYS)).index(("known_off", "i"))
    pictures = {}
    for row in records(directory / "retinal-support.jsonl.xz"):
        d = row["description"]
        if d["seed"] != 0:
            break
        pictures[d["name"]] = row["records"][0]["response"]["tests"][index]
    plot(read(directory / "retinal-support-estimates.json.gz"), pictures)
