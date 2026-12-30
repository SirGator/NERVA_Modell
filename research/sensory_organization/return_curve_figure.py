"""Plot matched changes in complete cases and the surviving differences in spike trains."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 7.3))
    title(
        fig,
        "Wie lange hilft die frühere Übung beim Wiederlernen?",
        "12 Starts · 96 erneute Übungen je Rückkehrversuch · gleiche Beispiele in derselben Reihenfolge",
    )
    points = sorted(map(int, x["means"]["rule"]))
    columns = range(len(points))
    for j, key in enumerate(("rule", "motor")):
        pos = 0.080 + 0.482 * j
        fig.text(pos, 0.785, ("Positionsregel", "Bewegung")[j], size=13, weight="bold")
        vals = [x["means"][key][str(k)]["96"] for k in points]
        ax = fig.add_axes((pos, 0.492, 0.39, 0.244))
        sub = fig.add_axes((pos, 0.237, 0.39, 0.193))
        for a in (ax, sub):
            a.set_xlim(-0.53, len(points) - 0.47)
            a.set_axisbelow(True)
            a.grid(axis="y", color=GRAY, lw=0.8)
            a.set_xticks(columns)
            a.tick_params(pad=6)
        ax.set_xticklabels([])
        ax.set_ylim(-4, 144)
        ax.set_yticks([0, 40, 80, 120])
        delta = [m["previous"] - m["control"] for m in vals]
        ax.bar(columns, delta, color=TEAL, width=0.68)
        sub.set_ylim(-0.9, 28)
        sub.set_xticklabels(points, size=10)
        sub.set_yticks([0, 8, 16, 24])
        trials = [m["different_pairs"] for m in vals]
        sub.plot(columns, trials, "o-", color=RUST, lw=2, ms=5)
        for i, v in enumerate(delta):
            ax.text(i, v + 4, str(v), ha="center", color=TEAL, weight="bold", size=10.4)
        for i, v in enumerate(trials):
            sub.text(
                i,
                v + (1.9 if v < 20 else -5),
                str(v),
                ha="center",
                color=RUST,
                weight="bold",
                size=10.4,
            )
        sub.set_xlabel("Gegenübungen vor der Rückkehr", size=11, color=DIM, labelpad=9)
        if j == 0:
            ax.set_ylabel("Vorsprung bei 216 Fällen", size=10.5, color=DIM, labelpad=8)
            sub.set_ylabel("Paare von 24", size=10.5, color=DIM, labelpad=10)
    fig.text(0.045, 0.102, "●", color=TEAL, size=14)
    fig.text(
        0.069,
        0.102,
        "Zusätzliche vollständige Fälle gegenüber der Kontrolle mit durchgehender Gegenübung",
        size=11,
        color=INK,
    )
    fig.text(0.045, 0.050, "●", color=RUST, size=14)
    fig.text(
        0.069,
        0.050,
        "Netzpaare mit mindestens einem abweichenden Impuls in den 157 Prüfungen",
        size=11,
        color=INK,
    )
    save(fig, "visual-return")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/visual-return-estimates.json.gz"))
