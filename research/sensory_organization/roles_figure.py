"""Show both roles of each sign and the paired difference for every training set."""

from statistics import mean

from .figures import DATA, DIM, GRAY, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 7.0))
    title(
        fig,
        "Wenn jedes Zeichen beide Rollen übernimmt",
        "35 Vierergruppen   ·   je zwei Starts   ·   alle sieben Zeichen kommen sowohl geübt als auch ungeübt vor",
    )
    fig.text(0.045, 0.76, "Erfolg je Zeichen in Prozent", size=13.3, weight="bold")
    fig.text(0.54, 0.76, "Unterschied je Vierergruppe", size=13.3, weight="bold")
    for x0, k, c in ((0.05, "Höhere Schwellen", RUST), (0.263, "Ausgangsgrenze", TEAL)):
        fig.text(x0, 0.694, "●  " + k, size=10.4, color=c, weight="bold")
    for i, (tag, label) in enumerate((("familiar", "Geübt richtig"), ("novel", "Ungeübt still"))):
        a = 0.078 + i * 0.226
        fig.text(a, 0.619, label, size=11, weight="bold")
        ax = fig.add_axes((a, 0.202, 0.176, 0.375))
        ax.set(
            ylim=(6.55, -0.55),
            xlim=(-4, 104),
            xticks=[0, 25, 50, 75, 100],
            yticks=range(7),
            yticklabels=list("imcxhry"),
        )
        ax.tick_params(pad=5, labelsize=10)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRAY, lw=0.8)
        for j, k in enumerate("imcxhry"):
            high, limited = [100 * x["roles"][h][k][tag] for h in ("strict", "output")]
            ax.plot([high, limited], [j, j], lw=1.5, color=GRAY, zorder=1)
            for d, c, v in ((-0.09, RUST, high), (0.09, TEAL, limited)):
                ax.scatter(v, j + d, s=47, color=c, edgecolor="white", linewidth=0.45, zorder=2)
    val = []
    for group in sorted(set(x["assignments"].values())):
        values = [x["starts"][s] for s, a in x["assignments"].items() if a == group]
        if len(values) != 2:
            raise ValueError("two starts required")
        d = mean(100 * (v["output"]["balanced"] - v["strict"]["balanced"]) for v in values)
        val.append((d, group))
    val.sort()
    fig.text(0.54, 0.694, "Ausgangsgrenze minus höhere Schwellen", size=10.6, color=DIM)
    fig.text(0.54, 0.625, "Mittel beider Rollen in Prozentpunkten", size=10.6, color=DIM)
    ax = fig.add_axes((0.54, 0.202, 0.4, 0.375))
    ax.set(
        ylim=(-1, len(val)), xlim=(-28, 15), yticks=[], xticks=[-25, -20, -15, -10, -5, 0, 5, 10]
    )
    ax.tick_params(pad=5, labelsize=10)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=GRAY, lw=0.8)
    ax.axvline(0, color=DIM, lw=1)
    for i, (delta, name) in enumerate(val):
        c = TEAL if delta > 0 else RUST
        ax.barh(i, delta, height=0.75, color=c)
        if abs(delta) < 1e-10:
            ax.scatter(0, i, s=10, color=DIM)
        if i in (0, len(val) - 1):
            ax.text(
                delta + (-0.8 if delta < 0 else 0.8),
                i,
                name,
                color=c,
                weight="bold",
                ha="right" if delta < 0 else "left",
                va="center",
                size=10,
            )
    fig.text(
        0.045,
        0.083,
        "Links zählen 3.360 geübte und 2.520 ungeübte Entscheidungen pro Zeichen. Rechts ist jede Gruppe gleich gewichtet.",
        size=10.6,
        color=DIM,
    )
    save(fig, "roles")


if __name__ == "__main__":
    plot(read(DATA.parents[1] / "sensory_model/results/visual-rotation-estimates.json.gz"))
