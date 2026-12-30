"""Show the paired reversal results and gate activity at the teaching time."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    means = x["means"]
    n = len(x["starts"])
    total = n * 18
    fig = plt.figure(figsize=(12, 6.8))
    title(
        fig,
        "Wann lässt sich die Positionsregel umkehren?",
        f"{n} Starts   ·   2 Blöcke mit der ersten Regel, 4 Blöcke mit der Gegenregel   ·   {total} vollständige Fälle möglich",
    )
    keys = [
        ("neutral", "Beide Änderungen aus"),
        ("support", "Nur stärkere Demonstration"),
        ("guard", "Nur zusätzliche Hemmung"),
        ("before", "Beide, 1 µs früher"),
        ("both", "Beide, gleichzeitig"),
        ("after", "Beide, 1 µs später"),
        ("sparse", "Begrenzung alle 12 Übungen"),
        ("free", "Ohne Begrenzung"),
    ]
    fig.text(0.045, 0.76, "Bedingung", size=12.4, weight="bold")
    fig.text(0.341, 0.76, "Impulse der Auswahlzellen", size=12.4, weight="bold")
    fig.text(0.703, 0.76, "Neue Regel vollständig", size=12.4, weight="bold")
    activity = fig.add_axes((0.342, 0.228, 0.273, 0.475))
    scores = fig.add_axes((0.703, 0.228, 0.232, 0.475))
    for ax, maximum, ticks in [
        (activity, 100, [0, 25, 50, 75, 100]),
        (scores, total, [0, 108, 216, 324, 432]),
    ]:
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRAY, lw=0.8)
        ax.set_xlim(0, maximum * 1.12)
        ax.set_ylim(len(keys) - 0.51, -0.49)
        ax.set_xticks(ticks)
        ax.set_yticks([])
    for j, (k, label) in enumerate(keys):
        active = x["training"]
        for shift, m, c in ((-0.147, "taught", TEAL), (0.147, "unpaired", RUST)):
            value = sum(block[m] for start in active.values() for block in start[k])
            pct = 100 * value / (n * 2 * 6 * 24 * 16)
            activity.barh(j + shift, pct, height=0.235, color=c)
            if pct == 0:
                activity.scatter([0], [j + shift], s=13, color=c, clip_on=False)
        activity.text(
            -7,
            j,
            label,
            ha="right",
            va="center",
            size=10.4,
            weight="bold" if k == "both" else "normal",
        )
        correct = round(means[k]["reversed"] * total)
        scores.barh(j, correct, height=0.43, color=INK)
        scores.text(correct + 8, j, str(correct), va="center", weight="bold", size=10.5)
    fig.text(
        0.045,
        0.114,
        "Impulse bei 7.401 µs in Prozent der möglichen Aktivierungen",
        size=10.3,
        color=DIM,
    )
    fig.text(0.552, 0.114, "Mit Demonstration", size=10.3, weight="bold", color=TEAL)
    fig.text(0.755, 0.114, "Ohne Demonstration", size=10.3, weight="bold", color=RUST)
    fig.text(
        0.045,
        0.055,
        "Bei jedem Fall müssen alle 24 geforderten Bewegungen und Ruheentscheidungen stimmen.",
        size=10.6,
        color=DIM,
    )
    save(fig, "reversal")


if __name__ == "__main__":
    plot(read(DATA.parents[1] / "sensory_model/results/visual-turn-estimates.json.gz"))
