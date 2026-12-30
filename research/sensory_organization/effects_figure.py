"""Plot measured activation against accurate forecast and motor execution for each topology."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    labels = [
        ("bundle", "6 zu 0"),
        ("mix1", "5 zu 1"),
        ("gain", "5 zu 1, verstärkt"),
        ("mix2", "4 zu 2"),
        ("mix3", "3 zu 3"),
        ("scrambled", "6 zu 0, Folgen gemischt"),
    ]
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wie viel Bewegungssignal erreicht die Zusatzregion?",
        "32 Netzstarts  ·  768 neue Fälle je Bedingung  ·  Die erste Handlung bleibt in allen sechs Bedingungen gleich.",
    )
    fig.text(0.303, 0.746, "Aktive Zellen von 128", weight="bold", size=13)
    fig.text(0.633, 0.746, "Handlung und Vorhersage richtig", weight="bold", size=13)
    for j, (k, pos, width, top, ticks) in enumerate(
        [("activity", 0.303, 0.215, 26, [0, 10, 20]), ("both", 0.633, 0.282, 67, [0, 20, 40, 60])]
    ):
        ax = fig.add_axes((pos, 0.245, width, 0.45))
        ax.set_xlim(0, top)
        ax.set_ylim(-0.6, len(labels) - 0.45)
        ax.set_yticks([])
        ax.set_xticks(ticks)
        ax.grid(axis="x", color=GRAY, lw=0.9)
        ax.set_axisbelow(True)
        for i, (tag, label) in enumerate(labels):
            y = len(labels) - 1 - i
            value = x["means"][tag]["400-new"][k] * (100 if j else 1)
            c = TEAL if tag in ("gain", "bundle") else RUST if tag == "mix1" else INK
            ax.barh(y, value, height=0.48, color=c, alpha=0.94)
            ax.text(
                value + top * 0.025,
                y,
                number(value) + (" %" if j else ""),
                va="center",
                color=c,
                weight="bold",
                size=11,
            )
            if j == 0:
                ax.text(-31.25, y, label, va="center", weight="bold", size=11.5, color=c)
    fig.text(0.045, 0.127, "5 zu 1, verstärkt", size=11.5, weight="bold", color=TEAL)
    fig.text(
        0.225,
        0.127,
        "Die fünf Eingänge einer Bewegung erhalten zusammen wieder die Stärke von sechs.",
        size=11,
        color=DIM,
    )
    fig.text(
        0.045,
        0.055,
        "Ein Erfolg erfordert die richtige Bewegung und die richtige Vorhersage unter beiden Lampenbelegungen.",
        size=11,
        color=DIM,
    )
    save(fig, "effects")


if __name__ == "__main__":
    plot(read(DATA / "effects-estimates.json.gz"))
