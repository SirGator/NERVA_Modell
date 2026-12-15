"""Generate the figure in the report from measured counts and paired intervals."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from .metrics import read
from .runner import ROOT


def plot(path):
    rows = read(path / "summary.csv")
    samples = {(r["stage"], r["group"]): r for r in rows}
    fig = plt.figure(figsize=(11.6, 6.65), facecolor="#fbfaf6")
    fig.text(
        0.055, 0.923, "Wann reicht ein zeitlicher Antwortcode?", fontsize=20, weight="bold", color="#183649"
    )
    fig.text(
        0.055,
        0.872,
        "320 × 200 Orte   /   64 Eingangszellen   /   12 ms ab Bildbeginn",
        fontsize=11,
        color="#3d5663",
    )
    for j, (label, metric, base) in enumerate(
        [
            ("Strikte Treffer", "accuracy", "#007571"),
            ("Stille", "silent_rate", "#395582"),
            ("Sättigung", "saturated_rate", "#ab4128"),
        ]
    ):
        ax = fig.add_axes((0.096 + j * 0.302, 0.478, 0.256, 0.269))
        ax.set_title(label, loc="left", weight="bold", color=base, pad=10, fontsize=12)
        sizes = [256, 512, 1024, 2048]
        ratios = [[float(samples["matrix", f"p2n{n}d{d}"][metric]) for n in sizes] for d in (24, 16, 8)]
        ax.imshow(
            ratios,
            vmin=0,
            vmax=1,
            cmap=LinearSegmentedColormap.from_list(label, ["#ecefea", base]),
            aspect="auto",
        )
        ax.set_xticks(range(4), sizes)
        ax.set_yticks(range(3), [24, 16, 8])
        if j == 0:
            ax.set_ylabel("Eingangsgrad", fontsize=10, color="#324556")
        ax.set_xlabel("Zellen", fontsize=10, color="#324556")
        for a, row in enumerate(ratios):
            for b, value in enumerate(row):
                ax.text(
                    b,
                    a,
                    f"{100 * value:.0f} %",
                    ha="center",
                    va="center",
                    color="white" if value > 0.62 else "#132c3d",
                    fontsize=10,
                )
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, labelsize=9)
    fig.text(
        0.055,
        0.326,
        "Vorteil von vier Zeitabschnitten gegenüber der Zellmenge",
        fontsize=13,
        weight="bold",
        color="#183649",
    )
    ax = fig.add_axes((0.23, 0.154, 0.69, 0.122), facecolor="#fbfaf6")
    for i, stage in enumerate(("replicate", "confirm")):
        row = samples[stage, "time"]
        x, lo, hi = [float(row[k]) * 100 for k in ("benefit", "tlo", "thi")]
        ax.errorbar(x, i, xerr=[[x - lo], [hi - x]], fmt="o", capsize=4, lw=2, color="#007571")
        ax.text(
            hi + 1.5, i, f"+{x:.1f} Pp.".replace(".", ",", 1), va="center", fontsize=10, color="#174153"
        )
    ax.set_yticks([0, 1], ["Wiederholung", "Bestätigung"])
    ax.set_xlim(0, 75)
    ax.set_ylim(-0.5, 1.5)
    ax.axvline(15, ls="--", lw=1, c="#a74e26")
    ax.set_xticks([0, 15, 30, 45, 60, 75])
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6)
    fig.text(
        0.055,
        0.048,
        "Oben je 6 Netze × 2 Quellen. Unten je 16 × 4 bei 512 Zellen und Grad 24. 95%-Intervalle in Prozentpunkten.",
        fontsize=10,
        color="#3d5663",
    )
    fig.savefig(path / "capacity.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    plot(ROOT / "results")
