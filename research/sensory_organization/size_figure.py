"""Plot the complete size grid next to the two prespecified contrasts."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.35))
    title(
        fig,
        "Was ändert die Größe der Hemisphären?",
        "Erhalt visueller Zuordnungen nach der zweiten Aufgabe   ·   32 Netzstarts   ·   8.448 Simulationen",
    )
    fig.text(0.045, 0.758, "Anteil erhaltener Wechsel", size=13, weight="bold")
    fig.text(0.045, 0.712, "in Prozent aller Fälle der ersten Aufgabe", size=10.6, color=DIM)
    fig.text(0.536, 0.758, "Die beiden vorab festgelegten Vergleiche", size=13, weight="bold")
    fig.text(
        0.536,
        0.712,
        "Differenz in Prozentpunkten bei 240 Brücken je Richtung",
        size=10.6,
        color=DIM,
    )
    left = fig.add_axes((0.045, 0.195, 0.422, 0.47))
    left.set_xlim(-0.2, 4.03)
    left.set_ylim(-0.05, 6.15)
    left.axis("off")
    for j, key in enumerate(["Größe", "0", "240", "720"]):
        left.text(
            [-0.15, 1.14, 2.24, 3.38][j],
            5.63,
            key,
            color=DIM,
            size=11,
            weight="bold",
            ha="center" if j else "left",
            va="center",
        )
    for i, n in enumerate((240, 160, 120, 80, 60)):
        y = 4.62 - i
        left.text(-0.15, y, f"1 ∶ {480 // n - 1}", size=12, weight="bold", va="center")
        for j, b in enumerate((0, 1, 3)):
            v = x["means"][f"s{n}-{b}"]["kept"] * 100
            primary = n in (120, 240) and b == 1
            color = TEAL if primary else INK
            left.text(
                1.14 + 1.12 * j,
                y,
                number(v),
                ha="center",
                va="center",
                size=12.4,
                color=color,
                weight="bold" if primary else "normal",
            )
        left.axhline(y + 0.5, color=GRAY, lw=1)
    left.axhline(0.12, color=GRAY, lw=1)
    fig.text(0.045, 0.133, "Spalten zeigen die Zahl der Brücken je Richtung.", color=DIM, size=10)
    right = fig.add_axes((0.543, 0.25, 0.403, 0.39))
    right.set(xlim=(-8, 8), ylim=(-0.45, 2.1), xticks=range(-8, 9, 2), yticks=[])
    right.axvspan(-5, 5, color="#edf6f5")
    for z in (-5, 5):
        right.axvline(z, color=RUST, ls=(0, (3, 3)), lw=1)
    right.axvline(0, color=DIM, lw=1)
    right.tick_params(axis="x", pad=6)
    for i, (tag, label) in enumerate(
        [
            ("size", "1 ∶ 3 gegenüber 1 ∶ 1"),
            ("direction", "Lernen von klein nach groß gegenüber umgekehrt"),
        ]
    ):
        y = 1.36 - 1.28 * i
        color = TEAL if i == 0 else INK
        a = x["primary"][tag]
        lo, hi = [100 * n for n in a["interval"]]
        v = 100 * a["mean"]
        right.text(
            -7.88,
            y + 0.45,
            label,
            va="center",
            size=10.9,
            color=color,
            weight="bold",
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.92, "pad": 2},
        )
        right.plot([lo, hi], [y, y], color=color, lw=3.0, solid_capstyle="round")
        right.plot(v, y, "D", color=color, mec="white", ms=9)
        right.text(
            v,
            y - 0.18,
            number(v, True),
            ha="center",
            va="top",
            size=11,
            color=color,
            weight="bold",
            bbox={"facecolor": "#edf6f5", "edgecolor": "none", "pad": 1},
        )
    fig.text(0.54, 0.133, "◆  Mittelwert mit 97,5-%-Intervall", size=10.5, weight="bold")
    fig.text(
        0.045,
        0.043,
        "Je Start werden beide Lernreihenfolgen und beide Größenorientierungen zusammengefasst.",
        size=10.2,
        color=DIM,
    )
    fig.text(0.766, 0.043, "Markierter Bereich  ±5 Punkte", size=10.2, color=TEAL, weight="bold")
    save(fig, "unequal_sizes")


if __name__ == "__main__":
    plot(read(DATA / "asymmetry-estimates.json.gz"))
