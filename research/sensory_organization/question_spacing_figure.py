"""Plot the spacing search across both orderings of the second visual rule."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wie lange sollten alte und neue Fragen abwechseln?",
        "Beide Regeln vollständig richtig · je 108 Fälle · drei Starts und zwei Zuordnungen von u und f",
    )
    sizes = (1, 4, 12, 24, 48, 96)
    for i, rate in enumerate(("source", "reverse")):

        def value(t, rate=rate):
            total = len(x["starts"]) * sum(
                x["means"][f"{rate}-{o}-{t}"]["joint"] for o in ("flip", "original")
            )
            if not 0 <= total <= 108 or len(x["starts"]) != 3:
                raise ValueError("unexpected number of complete cases")
            return round(total)

        left = 0.095 + 0.474 * i
        fig.text(
            left,
            0.758,
            ("Gleiche Lernraten", "Regional verschiedene Lernraten")[i],
            size=13,
            weight="bold",
        )
        a = fig.add_axes((left, 0.26, 0.368, 0.44))
        a.set_xlim(-0.55, 5.55)
        a.set_ylim(0, 115)
        a.set_xticks(range(len(sizes)), list(map(str, sizes)))
        a.set_yticks([0, 27, 54, 81, 108])
        a.tick_params(pad=8)
        a.set_xlabel("Übungen bis zum Wechsel", labelpad=9, color=DIM)
        for y in (0, 27, 54, 81, 108):
            a.axhline(y, color=GRAY, lw=0.8, zorder=0)
        a.axhline(value("long"), color=INK, ls="--", lw=1.5)
        for name, offset, col in [("old", -0.19, TEAL), ("new", 0.19, RUST)]:
            for j, n in enumerate(sizes):
                y = value(name + str(n))
                a.bar(j + offset, y, width=0.34, color=col)
                a.text(
                    j + offset,
                    y + 3,
                    str(y),
                    ha="center",
                    va="bottom",
                    fontsize=9.4,
                    color=col,
                    weight="bold",
                )
        a.text(
            2.5,
            value("long") - 5,
            f"Nur neue Fragen · {value('long')}",
            ha="center",
            va="top",
            size=10.6,
            bbox={"pad": 2, "color": "white"},
        )
    fig.text(0.17, 0.069, "●", color=TEAL, size=14)
    fig.text(0.193, 0.069, "Ab Übung 193 zuerst alte Fragen", size=11.5)
    fig.text(0.54, 0.069, "●", color=RUST, size=14)
    fig.text(0.563, 0.069, "Ab Übung 193 zuerst neue Fragen", size=11.5)
    save(fig, "question-spacing")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/question-spacing-estimates.json.gz"))
