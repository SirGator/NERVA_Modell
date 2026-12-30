"""When two histories produce the same spike trains and the same learned contacts."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 7.15))
    title(
        fig,
        "Wann verschwindet der Unterschied zwischen zwei Lernverläufen?",
        "12 Starts mit je zwei Bedeutungen · identische Bilder · verschiedene Rückmeldungen während der ersten 96 Übungen",
    )
    for j, key in enumerate(("rule", "motor")):
        scores = x["means"][key]
        steps = sorted(int(k) - 96 for k in scores if int(k) <= 4704)
        values = [scores[str(i + 96)] for i in steps]
        pos = 0.081 + j * 0.48
        ax = fig.add_axes((pos, 0.40, 0.39, 0.347))
        fig.text(
            pos,
            0.783,
            "Umkehr der Positionsregel" if j == 0 else "Wechsel der Bewegung",
            weight="bold",
            size=13,
        )
        ax.set_ylim(-1.3, 25.4)
        ax.set_xlim(-80, 4760)
        ax.set_yticks(range(0, 25, 6))
        ax.set_xticks(range(0, 4609, 1152))
        ax.set_axisbelow(True)
        ax.grid(axis="both", color=GRAY, lw=0.8)
        ax.tick_params(pad=6)
        for k, color in [("identical_trials", TEAL), ("identical_weights", RUST)]:
            v = [a[k] for a in values]
            ax.plot(steps, v, "o-", color=color, ms=4.5, lw=2.3)
            ax.annotate(
                f"{v[-1]}",
                (4608, v[-1]),
                xytext=(7, -4),
                textcoords="offset points",
                weight="bold",
                color=color,
            )
        if j == 0:
            ax.set_ylabel("Identische Paare", labelpad=9, color=DIM)
        ax.set_xlabel("Gegenübungen nach dem ersten Lernen", labelpad=9, color=DIM)
    fig.text(0.067, 0.232, "●", color=TEAL, size=14)
    fig.text(0.091, 0.232, "Alle Impulse der 157 Prüfungen identisch", color=INK, size=11)
    fig.text(0.55, 0.232, "●", color=RUST, size=14)
    fig.text(0.574, 0.232, "Alle 12.288 Gewichte identisch", color=INK, size=11)
    fig.text(
        0.045,
        0.126,
        "Nach 1.152 Gegenübungen stimmen alle gemessenen Impulsfolgen überein.",
        size=12.4,
        weight="bold",
        color=TEAL,
    )
    fig.text(
        0.045,
        0.068,
        "Zu diesem Zeitpunkt unterscheiden sich die gespeicherten Gewichte noch bei jedem der 24 Paare je Wechsel.",
        color=DIM,
        size=11,
    )
    save(fig, "persistence")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/visual-persistence-estimates.json.gz"))
