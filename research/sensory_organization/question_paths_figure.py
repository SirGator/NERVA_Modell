"""Show the paired overlap of two recovery measurements on the same states."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read

KEYS = ("shift_only", "shared", "cap_only", "neither")
COLORS = (TEAL, "#79588a", RUST, GRAY)


def plot(x):
    if len(x["counts"]) != 24:
        raise ValueError("unexpected number of starts")
    fig = plt.figure(figsize=(12, 6.7))
    title(
        fig,
        "Zwei Eingriffe erreichen meist verschiedene Fälle",
        "24 Starts · dieselben 864 Fälle · Rückkehr der eigenen alten Regel in zwei entgegengesetzten Vorgeschichten",
    )
    labels = ("Nur höhere Schwelle", "Beide einzeln", "Nur Gewichtsgrenze", "Keine Rückkehr")
    for pos, k, c in zip((0.045, 0.294, 0.487, 0.739), labels, COLORS, strict=True):
        fig.text(pos, 0.77, "■", color=c, size=14)
        fig.text(pos + 0.023, 0.771, k, size=10.4)

    ax = fig.add_axes((0.143, 0.235, 0.335, 0.408))
    fig.text(0.045, 0.677, "Nach Ansicht", size=13, weight="bold")
    conditions = ("all", "bold", "joint", "zoom2")
    ax.set_yticks(range(4), ["Alle", "bold", "joint", "zoom2"])
    ax.set_ylim(3.55, -0.56)
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "25", "50", "75", "100 %"])
    for i, k in enumerate(conditions):
        z = x["means"][k]["correct"]
        total = sum(z[t] for t in KEYS)
        at = 0
        for key, c in zip(KEYS, COLORS, strict=True):
            n = z[key]
            if n:
                ax.barh(i, n / total, height=0.56, left=at, color=c)
                if n / total >= 0.045:
                    ax.text(
                        at + n / (2 * total),
                        i,
                        str(n),
                        ha="center",
                        va="center",
                        size=10,
                        weight="bold",
                        color=INK if c == GRAY else "white",
                    )
                else:
                    ax.annotate(
                        str(n),
                        xy=(at + n / (2 * total), i - 0.18),
                        xytext=(0, 12),
                        textcoords="offset points",
                        ha="center",
                        size=9.6,
                        color=c,
                        weight="bold",
                    )
            at += n / total
    ax.tick_params(pad=7)
    ax.set_xlabel("Anteil je Zeile", labelpad=9, color=DIM)
    fig.text(0.56, 0.677, "Nach Netzstart", size=13, weight="bold")
    b = fig.add_axes((0.605, 0.235, 0.344, 0.408))
    b.set_ylim(0, 36)
    b.set_xlim(-0.75, 23.75)
    b.set_yticks([0, 12, 24, 36])
    b.tick_params(pad=6)
    b.set_xticks([0, 6, 12, 18, 23], ["31580", "31586", "31592", "31598", "31603"])
    b.set_xlabel("36 Fälle pro Start", labelpad=9, color=DIM)
    for i, block in enumerate(x["counts"].values()):
        at = 0
        for key, c in zip(KEYS, COLORS, strict=True):
            n = block["all"]["correct"][key]
            b.bar(i, n, bottom=at, width=0.8, color=c)
            at += n
        if at != 36:
            raise ValueError("unmatched cases")
    z = x["means"]["all"]["correct"]
    total = z["shared"] + z["shift_only"] + z["cap_only"]
    fig.text(
        0.045,
        0.046,
        f"Mindestens ein Eingriff hilft in {total} Fällen. Nur {z['shared']} davon bestehen beide getrennten Prüfungen.",
        size=11,
        color=DIM,
    )
    save(fig, "question-paths")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/question-paths-estimates.json.gz"))
