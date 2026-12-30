"""Show cross-view structure and motor retention of the same networks side by side."""

from statistics import mean

from .figures import DATA, DIM, GRAY, INK, TEAL, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.45))
    title(
        fig,
        "Ändert die lokale Verschaltung auch den Erhalt?",
        "Entwicklung mit gleichzeitiger Aktivität gegenüber verschobener Gegenprobe   ·   32 Starts   ·   3.584 Simulationen",
    )
    for j, (k, label, low, high, ticks, txt) in enumerate(
        (
            (
                "specific",
                "Bezug zum selben Zeichen",
                -0.52,
                0.64,
                [-0.4, -0.2, 0, 0.2, 0.4, 0.6],
                "Beitrag der Verbindungen über verschiedene Ansichten",
            ),
            (
                "kept",
                "Erhaltene Antworten",
                -18,
                18,
                [-15, -10, -5, 0, 5, 10, 15],
                "Wechsel vor und nach der zweiten Aufgabe richtig",
            ),
        )
    ):
        left = 0.05 + 0.481 * j
        fig.text(left, 0.765, label, size=13.6, weight="bold")
        fig.text(left, 0.718, txt, size=10, color=DIM)
        axis = fig.add_axes((left, 0.267, 0.419, 0.392))
        axis.set(
            xlim=(low, high),
            ylim=(-0.5, 2.1),
            yticks=[],
            xticks=ticks,
            xticklabels=[str(n).replace(".", ",").replace("-", "−") for n in ticks],
        )
        axis.tick_params(axis="x", pad=6)
        axis.grid(axis="x", color=GRAY, lw=0.8)
        axis.axvline(0, color=DIM, lw=1.1)
        if k == "kept":
            axis.axvspan(-5, 5, color="#eef4f7")
        shade = TEAL if j == 0 else INK

        def value(sample, k=k):
            return 100 * mean(
                sample[t + "-synchronousmore"][k] - sample[t + "-shuffledmore"][k]
                for t in ("interleaved", "inverted")
            )

        data = sorted(value(sample) for sample in x["starts"].values())
        # Pack nearby seed estimates at separate heights without moving them on x.
        ends = [float("-inf")] * 32
        for v in data:
            lane = next(i for i, prev in enumerate(ends) if prev < v - 0.032 * (high - low))
            ends[lane] = v
            y = 0.53 + 0.164 * lane
            if not (low < v < high and y < 2.08):
                raise ValueError(f"{v} at {y} falls outside plot")
            axis.scatter(
                v, y, s=44, color=shade, edgecolor="white", linewidth=0.35, alpha=0.78, zorder=3
            )
        info = x["primary"][k]
        a, b = [n * 100 for n in info["interval"]]
        m = info["mean"] * 100
        axis.plot([a, b], [0, 0], lw=3.0, color=shade, solid_capstyle="round")
        axis.plot(m, 0, "D", color=shade, ms=9, mec="white")
        label = (
            f"{m:+.3f}  [{a:+.3f} bis {b:+.3f}]" if j == 0 else f"{m:+.2f}  [{a:+.2f} bis {b:+.2f}]"
        )
        fig.text(
            left,
            0.164,
            label.replace(".", ",").replace("-", "−"),
            size=12,
            color=shade,
            weight="bold",
        )
    fig.text(0.05, 0.086, "●   Einzelner Netzstart", size=10.4, weight="bold")
    fig.text(0.304, 0.086, "◆   Mittelwert mit 97,5-%-Intervall", size=10.4, weight="bold")
    fig.text(0.665, 0.086, "Differenzen in Prozentpunkten", size=10.4, color=DIM)
    fig.text(
        0.05,
        0.035,
        "Jede Grafik hat eine eigene Skala. Die rechte Markierung zeigt den Bereich von −5 bis +5 Punkten.",
        size=10.3,
        color=DIM,
    )
    save(fig, "growth")


if __name__ == "__main__":
    plot(read(DATA / "growth-confirm-estimates.json.gz"))
