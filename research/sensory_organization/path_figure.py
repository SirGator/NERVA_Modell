"""Plot individual paired timing-path effects together with their prespecified intervals."""

from collections import Counter

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Welche Gewichte beeinflussen die gelernte Wahl?",
        "Eingriff auf dem Weg früh → spät im Vergleich zu spät → früh  ·  40 Starts  ·  5.120 Simulationen",
    )
    axis = fig.add_axes((0.23, 0.245, 0.714, 0.45))
    axis.set_xlim(-14, 28)
    axis.set_ylim(-0.2, 2.4)
    axis.set_xticks(range(-10, 26, 5))
    axis.tick_params(axis="x", pad=9)
    axis.set_yticks([])
    axis.grid(axis="x", color=GRAY, lw=0.9, zorder=0)
    axis.axvline(0, color=DIM, lw=1.2)
    axis.axvline(5, color=RUST, ls=(0, (3, 3)), lw=1.35)
    axis.text(5, 2.5, "Mindestvorteil", color=RUST, ha="center", size=10, weight="bold")
    for j, key in enumerate(["acute", "held"]):
        y = [1.43, 0.10][j]
        info = x["primary"][key]
        shade = [INK, TEAL][j]
        counts = Counter(
            round((s[f"el-{key}"]["both"] - s[f"le-{key}"]["both"]) * 96)
            for s in x["starts"].values()
        )
        for gain, n in counts.items():
            axis.scatter(
                [gain * 100 / 96] * n,
                [y + 0.18 + 0.13 * i for i in range(n)],
                s=39,
                color=shade,
                alpha=0.64,
                edgecolors="white",
                linewidth=0.45,
                zorder=2,
            )
        lo, hi = (v * 100 for v in info["interval"])
        avg = info["mean"] * 100
        axis.plot([lo, hi], [y, y], color=shade, lw=3.0, solid_capstyle="round")
        axis.plot(avg, y, marker="D", mec="white", color=shade, ms=9)
        axis.text(hi + 1, y, number(avg, True), weight="bold", va="center", color=shade)
        axis.text(
            -24.6,
            y + 0.22,
            ["Nur beim Abruf\nzurückgesetzt", "Beim Lernen und\nAbruf fest"][j],
            ha="left",
            va="center",
            weight="bold",
            size=12,
            color=shade,
        )
    fig.text(
        0.23,
        0.125,
        "Differenz der richtigen Zuordnungswechsel auf neuen Bildern in Prozentpunkten",
        color=DIM,
        size=11,
    )
    fig.text(0.045, 0.045, "●  Ein Netzstart", weight="bold", size=10.5)
    fig.text(0.25, 0.045, "◆  Mittelwert mit 97,5-%-Intervall", weight="bold", size=10.5)
    fig.text(0.605, 0.045, "Alle untersuchten Kontakte bleiben leitend.", size=10.5, color=DIM)
    save(fig, "path_effect")


if __name__ == "__main__":
    plot(read(DATA / "path-estimates.json.gz"))
