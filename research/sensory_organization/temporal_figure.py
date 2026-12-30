"""Show how a correct visual route and a correct movement come apart."""

from .figures import DATA, DIM, GRAY, INK, TEAL, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.65))
    title(
        fig,
        "Was lernt NERVA aus einzelnen Zeichen?",
        "36 neue Netzstarts  ·  648 Bildpaare in neuen Ansichten  ·  für jedes Paar müssen acht Entscheidungen stimmen",
    )
    ax = fig.add_axes((0.267, 0.236, 0.53, 0.52))
    ax.set_xlim(0, 690)
    ax.set_yticks([])
    ax.set_xticks(range(0, 601, 100))
    ax.grid(axis="x", color=GRAY, lw=0.8)
    ax.set_axisbelow(True)
    fig.text(0.045, 0.79, "Schaltung und Übung", size=12.4, weight="bold")
    fig.text(0.267, 0.79, "Exaktes Muster", color=TEAL, size=12.4, weight="bold")
    fig.text(0.473, 0.79, "Richtige Bewegung", color=INK, size=12.4, weight="bold")
    fig.text(0.84, 0.79, "Neue Zeichen", size=12.4, weight="bold")
    ax2 = fig.add_axes((0.84, 0.236, 0.122, 0.52))
    ax2.set_xlim(0, 388)
    ax2.set_yticks([])
    ax2.set_xticks([0, 162, 324])
    ax2.set_axisbelow(True)
    ax2.grid(axis="x", color=GRAY, lw=0.8)
    for i, (tag, label) in enumerate(
        (
            ("paired", "Gleiche Fragebilder"),
            ("no_motor", "Motorlernen gesperrt"),
            ("no_gate", "Fragelernen gesperrt"),
            ("mixed", "Laufzeiten gemischt"),
            ("NS", "Erster Block verkehrt"),
            ("SN", "Zweiter Block verkehrt"),
            ("variable", "Neue Fragebilder"),
            ("variable_low", "Neue Frage, Schwelle 1,09"),
        )
    ):
        y = 7 - i
        ax.text(-19, y, label, ha="right", va="center", size=10.6)
        for j, (k, c) in enumerate((("exact", TEAL), ("full", INK))):
            n = round(x[tag]["new"][k] * 648)
            dy = 0.189 if j == 0 else -0.189
            ax.barh(y + dy, n, height=0.29, color=c)
            ax.text(n + 9, y + dy, str(n), color=c, weight="bold", va="center", size=9.6)
        m = round(x[tag]["unfamiliar"]["exact"] * 324)
        ax2.barh(y, m, height=0.44, color=TEAL)
        ax2.text(m + 16, y, str(m), color=TEAL, weight="bold", va="center", size=10.4)
    for r in (ax, ax2):
        r.set_ylim(-0.5, 7.5)
        r.tick_params(axis="x", labelsize=9.8)
    fig.text(
        0.045,
        0.12,
        "Links  ·  i, m, c und x wurden nur einzeln geübt. Alle Bildpaare sind neu.",
        color=DIM,
        size=11,
    )
    fig.text(
        0.045,
        0.058,
        "Rechts  ·  Bei h, r und y zählen nur die weitergeleiteten Muster. Die Übung enthielt für diese Zeichen keine Bewegung.",
        color=DIM,
        size=10.7,
    )
    save(fig, "temporal")


if __name__ == "__main__":
    plot(read(DATA / "cued-estimates.json.gz")["means"])
