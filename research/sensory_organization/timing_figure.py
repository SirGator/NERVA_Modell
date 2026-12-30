"""Plot measured activation and reversible effects without rerunning training."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(result):
    fig = plt.figure(figsize=(12, 6.5))
    title(
        fig,
        "Wann stört die Mischung schneller und langsamer Signale?",
        "40 Startfamilien  ·  3.200 Simulationen  ·  richtige Wechsel nach beiden Übungen auf neuen Bildern",
    )
    phases = ("00", "01", "10", "11")
    left = fig.add_axes((0.23, 0.24, 0.30, 0.45))
    right = fig.add_axes((0.635, 0.24, 0.31, 0.45))
    labels = ["Keine Sperre", "Nur beim Abruf", "Nur beim Lernen", "Beide Phasen"]
    for i, axis in enumerate([left, right]):
        axis.set_ylim(3.55, -0.55)
        axis.set_yticks(range(4), labels if not i else [""] * 4, weight="bold", color=INK)
        axis.tick_params(axis="x", pad=10)
        axis.grid(axis="x", color=GRAY, lw=0.9, zorder=0)
        axis.set_axisbelow(True)
    left.set(xticks=[25, 30, 35, 40, 45, 50], xlim=(24, 54))
    right.set(xticks=[-5, 0, 5, 10, 15, 20], xlim=(-5, 24))
    right.axvline(0, color=DIM, lw=1.1, zorder=1)
    fig.text(0.045, 0.73, "Sperre lokaler Kontakte", size=11, weight="bold")
    fig.text(0.23, 0.73, "Richtige Wechsel in %", size=11, weight="bold")
    fig.text(0.635, 0.73, "Abstand in Prozentpunkten", size=11, weight="bold")
    for j, key in enumerate(phases):
        sample = result["means"][key]["both"]
        for k, dy, color in [("mixed", 0.123, RUST), ("split", -0.123, TEAL)]:
            v = 100 * sample[k]
            left.plot(v, j + dy, "o", ms=9, color=color)
            left.text(
                v - 1.6 if k == "mixed" else v + 1.6,
                j + dy,
                number(v),
                color=color,
                weight="bold",
                va="center",
                ha="right" if k == "mixed" else "left",
                size=10.5,
            )
        entry = result["contrasts"]["both"][key]
        lo, hi = (100 * x for x in entry["interval"])
        avg = 100 * entry["mean"]
        right.plot([lo, hi], [j, j], lw=3.0, color=INK, solid_capstyle="round")
        right.plot(avg, j, "D", color=INK, ms=8, mec="white", mew=1.2)
        right.text(hi + 1.1, j, number(avg, True), va="center", weight="bold", size=11)
    fig.text(0.045, 0.092, "●  Nach Regionen getrennt", color=TEAL, weight="bold", size=10.8)
    fig.text(0.275, 0.092, "●  In beiden Regionen gemischt", color=RUST, weight="bold", size=10.8)
    fig.text(0.585, 0.092, "◆  Getrennt minus gemischt", weight="bold", size=10.8)
    fig.text(
        0.045,
        0.033,
        "Je 1.440 lokale Kontakte. Die Linien zeigen gepaarte Intervalle mit 97,5 % in der ersten Zeile und 95 % in den übrigen Zeilen.",
        size=10,
        color=DIM,
    )
    save(fig, "timing")


if __name__ == "__main__":
    plot(read(DATA / "timing-estimates.json.gz"))
