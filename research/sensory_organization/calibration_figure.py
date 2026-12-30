"""Show recovery of delay roles separately from behavioral effects."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.4))
    title(
        fig,
        "Die Zeitmessung findet fast alle frühen Quellen",
        "40 neue Netzstarts  ·  4.480 Simulationen  ·  Geprüft auf neuen Ansichten nach beiden Übungen",
    )
    fig.text(0.045, 0.75, "Welche Kontakte bleiben fest?", weight="bold", size=13)
    fig.text(0.515, 0.75, "Ändert sich die richtige Wahl?", weight="bold", size=13)
    axis = fig.add_axes((0.048, 0.31, 0.397, 0.355))
    axis.set_xlim(0, 395)
    axis.set_ylim(-0.45, 2.7)
    axis.set_xticks(range(0, 401, 100))
    axis.set_yticks([])
    axis.grid(axis="x", color=GRAY, lw=0.8)
    axis.set_axisbelow(True)
    for j, (name, tag) in enumerate(
        [
            ("Bekannte Zeiteinteilung", "oracle"),
            ("Lokale Zeitmessung", "onset"),
            ("Gleiche Anzahl per Zufall", "onsetcontrol"),
        ]
    ):
        stat = x["means"][tag]
        y = 2 - j
        axis.text(0, y + 0.26, name, weight="bold", size=10.5)
        axis.barh(y, stat["contacts"], height=0.31, color=GRAY)
        axis.barh(y, stat["overlap"], height=0.31, color=TEAL)
        axis.text(
            stat["overlap"] - 8,
            y,
            number(stat["overlap"]),
            color="white",
            weight="bold",
            va="center",
            ha="right",
            size=10,
        )
    fig.text(0.046, 0.195, "Mittlere Zahl fester lokaler Gewichte", size=11, color=DIM)
    fig.text(0.046, 0.13, "■  Frühe Quelle, spätes Ziel", weight="bold", size=10, color=TEAL)
    fig.text(0.046, 0.083, "Der graue Anteil hat eine andere Zeitfolge.", size=10, color=DIM)
    comparison = fig.add_axes((0.52, 0.31, 0.425, 0.355))
    comparison.set_ylim(-0.45, 2.7)
    comparison.set_xlim(-4.3, 5.2)
    comparison.set_xticks(range(-4, 6, 2))
    comparison.set_yticks([])
    comparison.axvspan(-3, 3, color="#edf4f5", zorder=-2)
    comparison.grid(axis="x", color=GRAY, lw=0.8, zorder=-1)
    comparison.axvline(0, color=DIM, lw=1)
    for y, k, label, c in [
        (1.9, "random", "Zeitmessung gegenüber Zufall", INK),
        (0.25, "all", "Zeitmessung gegenüber lokal festem Gewebe", RUST),
    ]:
        stat = x["primary"][k]
        lo, hi = [100 * v for v in stat["interval"]]
        h = stat["mean"] * 100
        comparison.text(-4.2, y + 0.46, label, size=10.5, weight="bold")
        comparison.plot([lo, hi], [y, y], color=c, linewidth=3, solid_capstyle="round")
        comparison.plot([h], [y], marker="D", mec="white", ms=9, color=c)
        comparison.text(h, y - 0.36, number(h, True), ha="center", weight="bold", color=c)
    fig.text(0.52, 0.195, "Differenz der richtigen Wechsel in Prozentpunkten", size=11, color=DIM)
    fig.text(0.52, 0.13, "◆  Mittelwert mit 97,5-%-Intervall", weight="bold", size=10)
    fig.text(
        0.52,
        0.083,
        "Hinterlegt ist der vorab festgelegte Bereich von ±3 Punkten.",
        size=10,
        color=DIM,
    )
    save(fig, "local_time")


if __name__ == "__main__":
    plot(read(DATA / "local-time-estimates.json.gz"))
