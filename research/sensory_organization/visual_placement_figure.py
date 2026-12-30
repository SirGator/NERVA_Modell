"""Separate changes to the chosen keys from changes to the core spike train."""

from .figures import DATA, DIM, GRAY, INK, TEAL, plt, save, title
from .trials import read


def plot(x):
    if len(x["starts"]) != 24 or any(t["cases"] != 1152 for t in x["decisions"].values()):
        raise ValueError("unexpected visual placement cohort")
    fig = plt.figure(figsize=(12, 6.35))
    title(
        fig,
        "Was verändert die Reaktion des visuellen Modells?",
        "24 Netzstarts je Profil · dieselben 48 Bilder pro Start · Zahl der Bilder mit einer anderen Reaktion von 1.152",
    )

    def panel(x0, heading, note, labels, fields, metric, limit, ticks):
        fig.text(x0, 0.764, heading, weight="bold", size=13)
        fig.text(x0, 0.717, note, color=DIM, size=10.4)
        ax = fig.add_axes((x0 + 0.138, 0.214, 0.292, 0.47))
        ax.set_ylim(3.55, -0.55)
        ax.set_yticks(range(4), labels)
        ax.set_xlim(0, limit)
        ax.set_xticks(ticks)
        ax.tick_params(pad=6, labelsize=10)
        ax.grid(axis="x", color=GRAY, lw=1, zorder=0)
        ax.axhline(1.5 if metric == "keys" else 2.5, color=GRAY, lw=1, zorder=0)
        for i, k in enumerate(fields):
            for name, offset, color in (("cortical", -0.16, INK), ("hippocampal", 0.16, TEAL)):
                n = x["means"][name][k][metric]
                ax.barh(i + offset, n, height=0.28, color=color, zorder=3)
                ax.text(
                    n + limit * 0.016,
                    i + offset,
                    str(n),
                    size=10,
                    va="center",
                    weight="bold",
                    color=color,
                )

    panel(
        0.046,
        "Andere Tasten nach Verschieben",
        "Verglichen mit demselben Netz vor dem Eingriff",
        ["Gelernt\nEingänge", "Gelernt\nInnen", "Ohne Lernen\nEingänge", "Ohne Lernen\nInnen"],
        [
            "learned_rotate_visual",
            "learned_rotate_inner",
            "frozen_rotate_visual",
            "frozen_rotate_inner",
        ],
        "keys",
        615,
        range(0, 601, 150),
    )
    panel(
        0.534,
        "Andere Impulsfolge im Kern",
        "Verglichen mit gleich vielen Bildern ohne Lernen",
        ["Zurückgesetzt\n100 ms", "Zurückgesetzt\n1 s", "Zurückgesetzt\n5 s", "Beibehalten\n5 s"],
        ["reset_100", "reset_1000", "reset_5000", "learning_5000"],
        "core",
        1050,
        range(0, 1001, 250),
    )

    fig.text(0.046, 0.107, "■  Kortikales Profil", color=INK, size=11, weight="bold")
    fig.text(0.26, 0.107, "■  Hippocampales Profil", color=TEAL, size=11, weight="bold")
    fig.text(
        0.046,
        0.042,
        "Rechts werden alle Gewichte auf die Anfangswerte zurückgesetzt oder beibehalten. Die Zeit gibt die gesamte Bildpause an.",
        color=DIM,
        size=10,
    )
    save(fig, "visual-placement")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/visual-placement-estimates.json.gz"))
