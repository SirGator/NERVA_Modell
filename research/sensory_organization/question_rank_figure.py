"""Compare initial learning, entire joint outcomes and the matched initial successes."""

from sensory_model.rank_overlap import verify

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    matched = verify(x)
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wann entsteht der Vorsprung der langsameren unteren Ränge?",
        "24 Starts · beide Zuordnungen von u und f · gleiche mittlere Lernrate in Auswahl und Vorhersage",
    )
    panel = [
        (
            "Alle 864 Fälle",
            864,
            ["Erstes Lernen", "Nach 96 neuen Übungen", "Nach 192 neuen Übungen"],
        ),
        (
            f"Gemeinsame Ausgangsbasis von {matched['common']} Fällen",
            matched["common"],
            ["Nach 96 neuen Übungen", "Nach 192 neuen Übungen"],
        ),
    ]
    for j, (heading, limit, labels) in enumerate(panel):
        pos = (0.045, 0.54)[j]
        fig.text(pos, 0.745, heading, weight="bold", size=13)
        ax = fig.add_axes((pos, 0.197, 0.388, 0.502))
        ax.set_yticks([])
        ax.set_xticks([0, limit], ["0", str(limit)])
        ax.set_xlim(0, limit)
        ax.set_ylim(-0.4, 2.67)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRAY, lw=0.9)
        for i, label in enumerate(labels):
            y = (len(labels) - 1 - i) * (1 if j == 0 else 1.65)
            ax.text(0, y + 0.366, label, size=11, color=DIM)
            for k, (arm, color) in enumerate([("uniform", RUST), ("low", TEAL)]):
                v = x["totals"][arm]
                n = (
                    (v["initial"], v["early_correct"], v["late_correct"])[i]
                    if j == 0
                    else matched[f"{arm}_{96 * (i + 1)}_joint"]
                )
                row = y + 0.135 - k * 0.27
                ax.barh(row, n, height=0.2, color=color)
                ax.text(
                    n + limit * 0.022,
                    row,
                    str(n),
                    size=11.2,
                    weight="bold",
                    va="center",
                    color=color,
                    clip_on=False,
                )
        if j:
            ax.text(0, 0.9, "Nur Fälle, die beide Varianten anfangs lösten", color=INK, size=11)
    fig.text(0.045, 0.074, "●", color=RUST, size=15)
    fig.text(0.069, 0.074, "Alle Ränge mit Faktor 0,75", size=11)
    fig.text(0.54, 0.074, "●", color=TEAL, size=15)
    fig.text(0.564, 0.074, "Untere Hälfte 0,5 und obere Hälfte 1", size=11)
    save(fig, "question-rank")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/question-rank-estimates.json.gz"))
