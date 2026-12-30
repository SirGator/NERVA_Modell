"""Plot matched changes for each polarity and true-stroke controls, with no averaging over sources."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.7))
    title(
        fig,
        "Welche Störungen entfernen die vier offenen Richtungen?",
        "Vollständig erhaltene Felder · je Zeichen vier Ränder, zwei Formen und beide Vorzeichen",
    )
    arms = ["disconnected", "closed", "selected", "mixed", "filled"]
    names = [
        "Ausgang getrennt",
        "Ring geschlossen",
        "Vier Richtungen",
        "Ohne schwache Nachbarn",
        "Ohne Quadratschutz",
    ]
    sides = ["left", "top", "right", "bottom"]
    tests = ["Negativ", "Positiv", "Sauber", "Quadrat"]
    for j, (source, n, m) in enumerate([("desktop", 63, 7), ("raster", 96, 6)]):
        pos = (0.26, 0.632)[j]
        fig.text(pos, 0.757, ("Debian-Aufnahmen", "Gerasterte Zeichen")[j], size=13, weight="bold")
        ax = fig.add_axes((pos, 0.284, 0.327, 0.392))
        ax.set_ylim(len(arms) - 0.5, -0.5)
        ax.set_xlim(-0.5, len(tests) - 0.5)
        ax.set_xticks(range(len(tests)), tests, size=10.5)
        ax.xaxis.tick_top()
        ax.set_yticks(range(len(arms)), names if j == 0 else [""] * len(arms))
        ax.tick_params(pad=8)
        for i, k in enumerate(arms):
            if k == "selected":
                ax.axhspan(i - 0.48, i + 0.48, color="#d8f1eb")
            else:
                ax.axhline(i + 0.5, color=GRAY, lw=0.8)
            row = x["means"][source + "-" + k]
            values = [
                sum(row[f"{s}{size}{sign}"]["passed"] for s in sides for size in (7, 8))
                for sign in "np"
            ]
            values += [row[t]["passed"] for t in ("still", "square")]
            for c, (v, maximum) in enumerate(zip(values, (8 * n, 8 * n, n, m), strict=True)):
                ax.text(
                    c,
                    i,
                    str(v),
                    ha="center",
                    va="center",
                    color=RUST if v < maximum else TEAL,
                    size=12,
                    weight="bold",
                )
        for c, maximum in enumerate((8 * n, 8 * n, n, m)):
            ax.text(c, 4.99, str(maximum), ha="center", va="center", color=INK, clip_on=False)
    fig.text(0.046, 0.237, "Anzahl der Prüfungen", color=DIM, size=11)
    fig.text(0.045, 0.116, "●", color=RUST, size=14)
    fig.text(0.069, 0.116, "Mindestens ein Fehler", size=11)
    fig.text(0.395, 0.116, "●", color=TEAL, size=14)
    fig.text(0.419, 0.116, "Alle Pixel und beide Elektrodenmuster stimmen", size=11)
    fig.text(
        0.046,
        0.045,
        "Einzeln als Zeichen gezeigte Flecken aus sieben oder acht Pixeln verschwinden in allen Varianten.",
        color=DIM,
        size=11,
    )
    save(fig, "field-edges")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/field-edges-estimates.json.gz"))
