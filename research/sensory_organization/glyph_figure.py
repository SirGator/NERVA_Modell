"""Plot by-role accuracy for the two sets of previously unused images."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    labels = {
        "legacy": "Lokal",
        "single": "Eine Karte",
        "broad": "Zwei breite",
        "focal": "Zwei schmale",
        "paired": "Gemischt",
    }
    fig = plt.figure(figsize=(12, 6.65))
    title(
        fig,
        "Funktioniert die Bildmessung bei neuen Buchstaben?",
        "Je 35 Gruppen geübter Zeichen · pro Messung und Gruppe 336 Entscheidungen in jeder der beiden Fragebedeutungen",
    )
    for j, key in enumerate(("adklotv", "benpqsz")):
        vals = x["groups"][key]["means"]
        ax = fig.add_axes((0.148 + j * 0.473, 0.265, 0.334, 0.465))
        ax.set_xlim(55, 111)
        ax.set_ylim(-0.48, 4.48)
        ax.set_xticks(range(60, 101, 10), [f"{i} %" for i in range(60, 101, 10)])
        ax.set_yticks(range(4, -1, -1), list(labels.values()))
        ax.tick_params(pad=7)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRAY, lw=0.85)
        ax.axhspan(-0.43, 0.43, color="#e7f6f1", zorder=-1)
        fig.text(0.045 + 0.473 * j, 0.773, "  ".join(key), weight="bold", size=14)
        ax.text(105.5, 4.94, "Mittel", size=10, va="center", ha="center", weight="bold", color=DIM)
        for i, k in enumerate(labels):
            a = vals[k]
            y = 4 - i
            left, right = 100 * a["novel"], 100 * a["familiar"]
            ax.plot((left, right), (y, y), color="#96afba", lw=2.3)
            ax.plot(right, y, marker="o", ms=9.4, color=TEAL, mec="white", mew=1)
            ax.plot(left, y, marker="D", ms=8.3, color=RUST, mec="white", mew=1)
            ax.text(
                106,
                y,
                number(a["balanced"] * 100),
                weight="bold",
                ha="center",
                va="center",
                size=11,
                color=INK,
            )
        fig.text(0.045 + j * 0.473, 0.11, "Gemischt gegenüber lokal", color=DIM, size=11)
        fig.text(
            0.29 + j * 0.473,
            0.11,
            number(x["means"][key]["balanced"] * 100, True) + " Punkte",
            size=12,
            weight="bold",
            color=TEAL,
        )
    fig.text(0.045, 0.044, "●", color=TEAL, size=13)
    fig.text(0.063, 0.044, "Richtige Bewegung bei geübtem Zeichen", size=10, color=DIM)
    fig.text(0.518, 0.044, "◆", color=RUST, size=13)
    fig.text(0.536, 0.044, "Stille bei ungeübtem Zeichen", size=10, color=DIM)
    save(fig, "glyphs")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/glyph-roles-estimates.json.gz"))
