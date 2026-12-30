"""Plot paired differences against the same recipient/sign quotas."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    labels = [
        ("repeat", "both", "A und B im Mittel"),
        ("repeat", "target", "A wiederholt"),
        ("repeat", "b", "B nach A"),
        ("other", "both", "D und B im Mittel"),
        ("other", "target", "D erstmals gelernt"),
        ("other", "b", "B nach D"),
    ]
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Der Schutz erhält B und erschwert neues Lernen",
        "32 Netzstarts  ·  Vorteil gegenüber gleich vielen zufällig geschützten Kontakten in Prozentpunkten",
    )
    for j, (mode, heading) in enumerate(
        [("motor", "Nur Motorik lernt weiter"), ("both", "Beide Bereiche lernen weiter")]
    ):
        left = 0.251 + j * 0.378
        fig.text(left, 0.756, heading, weight="bold", size=13)
        ax = fig.add_axes((left, 0.25, 0.295, 0.46))
        ax.set_yticks([])
        ax.set_xticks([-10, 0, 10, 20])
        ax.set_xlim(-12, 23)
        ax.set_ylim(-0.6, 6.6)
        ax.grid(axis="x", color=GRAY, lw=0.9)
        ax.axvline(0, color=DIM, lw=1)
        ax.axhline(3, color=GRAY, lw=1)
        for i, (branch, field, label) in enumerate(labels):
            y = 6 - i - (i > 2)
            v = x["contrasts"][f"{mode}-random-{branch}"][field]
            lo, hi = [b * 100 for b in v["interval"]]
            m = v["mean"] * 100
            c = RUST if hi < 0 else TEAL if lo > 0 else INK
            ax.plot([lo, hi], [y, y], color=c, lw=2.2)
            ax.scatter(m, y, s=58, c=c, marker="D" if v["coverage"] > 0.95 else "o", zorder=4)
            ax.text(hi + 0.9, y, number(m, True), va="center", weight="bold", size=10.4, color=c)
            if j == 0:
                ax.text(
                    -36.4,
                    y,
                    label,
                    va="center",
                    weight="bold" if field == "both" else "normal",
                    size=11.4,
                )
    fig.text(
        0.045,
        0.126,
        "Die Rauten zeigen den vorab festgelegten Vergleich für die Wiederholung von A mit 97,5-%-Intervallen.",
        size=11,
        color=DIM,
    )
    fig.text(
        0.045,
        0.056,
        "Kreise zeigen ergänzende Vergleiche mit 95-%-Intervallen. Jedes Intervall beruht auf ganzen Netzstarts.",
        size=11,
        color=DIM,
    )
    save(fig, "guards")


if __name__ == "__main__":
    plot(read(DATA / "held-estimates.json.gz"))
