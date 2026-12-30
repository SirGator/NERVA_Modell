"""Plot matched recovery, weighting starts equally and using only pre-return information."""

from statistics import mean

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wie schnell kehrt die ursprüngliche Zuordnung zurück?",
        "Nur zuvor gelöste und gemeinsam verlorene Fälle   ·   24 gleich gewichtete Starts   ·   richtige Fälle in Prozent",
    )
    palette = [
        ("Frisches Netz", INK),
        ("Früher geübt, dann gewechselt", TEAL),
        ("Nur Gegenübung, gleich lang", RUST),
    ]
    for h, (label, c) in zip((0.048, 0.31, 0.663), palette, strict=True):
        fig.text(h, 0.772, "●  " + label, color=c, weight="bold", size=11.4)
    for left, tag, heading in (
        (0.083, "rule", "Positionsregel"),
        (0.566, "motor", "Bewegungsziele"),
    ):
        ax = fig.add_axes((left, 0.25, 0.377, 0.365))
        n = sum(y[tag]["eligible"].bit_count() for y in x["matched"].values())
        fig.text(left, 0.68, f"{heading}  ·  {n} Fälle", weight="bold", size=13.2)
        at = range(0, 193, 24)
        ax.set(xlim=(-2, 194), ylim=(-4, 104), xticks=at, yticks=[0, 25, 50, 75, 100])
        ax.tick_params(pad=5)
        ax.grid(axis="y", color=GRAY, lw=0.9)
        ax.axvline(96, c=GRAY, lw=1)
        for k, (_, c) in zip(("fresh", tag, tag + "_only"), palette, strict=True):
            arms = []
            for key, arms_by_history in x["starts"].items():
                eligible = x["matched"][key][tag]["eligible"]
                if eligible:
                    arms.append(
                        [
                            100
                            * (
                                arms_by_history[k]["masks"][str(t)]["correct"] & eligible
                            ).bit_count()
                            / eligible.bit_count()
                            for t in at
                        ]
                    )
            values = [mean(v) for v in zip(*arms, strict=True)]
            ax.plot(at, values, color=c, lw=2.3, marker="o", mec="white", mew=0.7, ms=6.9)
            ax.text(
                72,
                values[4] - 1,
                f"{values[4]:.1f}".replace(".", ","),
                ha="right",
                va="center",
                color=c,
                weight="bold",
            )
        ax.set_xlabel("Übungen seit der Rückkehr", size=10.4, labelpad=9, color=DIM)
    fig.text(
        0.046,
        0.047,
        "Beide vortrainierten Gruppen haben dieselben 192 Gegenübungen erhalten. Alle drei Gruppen üben anschließend in gleicher Reihenfolge.",
        color=DIM,
        size=10,
    )
    save(fig, "reacquisition")


if __name__ == "__main__":
    plot(read(DATA.parents[1] / "sensory_model/results/visual-savings-estimates.json.gz"))
