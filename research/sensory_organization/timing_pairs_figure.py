"""Plot measured correct trigger fractions in the exploratory timing comparison."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    means = x["means"]
    if len(x["starts"]) != 3 or len(means) != 22:
        raise ValueError("unexpected exploratory timing cohort")

    def pct(k, mode="lead22"):
        return means[k][mode]["timely"] * 100

    fig = plt.figure(figsize=(12, 6.65))
    title(
        fig,
        "Wann löst die Zeitregion am dritten Fragment aus?",
        "Drei Starts · 468 Folgen je Bedingung · alle Schaltungen haben 1.513 Zellen und 29.664 Kontakte",
    )
    fig.text(0.047, 0.758, "22 gleichzeitige Störimpulse", size=13, weight="bold")
    a = fig.add_axes((0.095, 0.245, 0.37, 0.445))
    a.set_xlim(-0.48, 2.48)
    a.set_xticks(range(3), ["0,10", "0,12", "0,13"])
    a.set_ylim(0, 110)
    a.set_yticks(range(0, 101, 20), [f"{i} %" for i in range(0, 101, 20)])
    a.tick_params(pad=7)
    a.grid(axis="y", color=GRAY, lw=0.9, zorder=0)
    for k, color, offset in (
        ("fixed", INK, -0.28),
        ("input", RUST, 0),
        ("both", TEAL, 0.28),
    ):
        vals = [pct(key) for key in ("h4" if k == "both" else k, k + "12", k + "13")]
        a.bar([i + offset for i in range(3)], vals, color=color, width=0.25, zorder=3)
        for i, v in enumerate(vals):
            a.text(
                i + offset,
                v + 4,
                number(v),
                va="center",
                ha="center",
                color=color,
                size=9.4,
                weight="bold",
            )
    a.set_xlabel("Gewicht der hemmenden Ausgänge", color=DIM, labelpad=9)
    fig.text(0.55, 0.758, "Aufteilung bei einem Gewicht von 0,10", size=13, weight="bold")
    b = fig.add_axes((0.604, 0.245, 0.342, 0.445))
    b.set_xlim(-0.35, 6.35)
    b.set_ylim(0, 110)
    b.set_xticks(range(7), list(map(str, (1, 2, 3, 4, 6, 8, 16))))
    b.set_yticks(range(0, 101, 20), [f"{i} %" for i in range(0, 101, 20)])
    b.tick_params(pad=7)
    b.grid(axis="y", color=GRAY, lw=0.9)
    for mode, color, shape, y in (("lead22", TEAL, "D", 6), ("split22", DIM, "o", -6)):
        vals = [pct(f"h{k}", mode) for k in (1, 2, 3, 4, 6, 8, 16)]
        b.scatter(range(7), vals, s=48, marker=shape, color=color, zorder=3)
        for i, v in enumerate(vals):
            b.text(
                i, v + y, number(v), color=color, size=9.4, weight="bold", ha="center", va="center"
            )
    b.set_xlabel("Hemisphären der Zeitregion", color=DIM, labelpad=9)
    fig.text(0.046, 0.108, "■  Fest", color=INK, size=10.4)
    fig.text(0.126, 0.108, "■  Eingänge lernen", color=RUST, size=10.4)
    fig.text(0.287, 0.108, "■  Beide Gruppen lernen", color=TEAL, size=10.4)
    fig.text(0.568, 0.108, "◆  22 gleichzeitig", color=TEAL, size=10.4)
    fig.text(0.742, 0.108, "●  Zweimal elf", color=DIM, size=10.4)
    fig.text(
        0.046,
        0.042,
        "Links bleiben vier Hemisphären fest. Rechts lernen sowohl die Eingänge als auch die inneren Kontakte.",
        size=10.4,
        color=DIM,
    )
    save(fig, "timing-pairs")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/timing-pairs-estimates.json.gz"))
