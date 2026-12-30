"""Show the actual input and release times, followed by scores across all starts."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x, example):
    fig = plt.figure(figsize=(12, 6.65))
    total = 18 * len(x["starts"])
    title(
        fig,
        "Wann kommt das Bild bei der Auswahl an?",
        f"{len(x['starts'])} Starts   ·   unveränderte Frage   ·   bis zu 400 µs Abweichung pro Bild oder Elektrode   ·   {total} Fälle",
    )
    fig.text(0.045, 0.76, "Ein Versuch mit verstreuten Eingängen", size=13, weight="bold")
    for low, base, color, text in ((675, 0.517, RUST, "Ankunft"), (0, 0.248, TEAL, "Weitergabe")):
        ax = fig.add_axes((0.103, base, 0.358, 0.173))
        pts = [
            (t - 1, j)
            for t, h in example["events"]
            for j in range(128)
            if int(h, 16) >> (j + low) & 1
        ]
        if len(pts) != 72:
            raise ValueError("incomplete trial")
        ax.set(
            xlim=(-160, 4500),
            ylim=(-5, 132),
            yticks=[0, 64, 127],
            xticks=[0, 600, 2400, 3000, 3600, 4200],
        )
        ax.tick_params(pad=5, labelsize=9.7)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRAY, lw=0.8)
        ax.scatter(*zip(*pts, strict=True), s=11, linewidth=0, color=color)
        ax.set_ylabel(text, labelpad=8, size=10, color=color, weight="bold")
    fig.text(
        0.103, 0.14, "Zeit ab Fragebeginn in µs  ·  Zeilen zeigen Elektroden", size=10, color=DIM
    )
    fig.text(0.545, 0.76, "Vollständige Fälle", weight="bold", size=13)
    for j, (key, label) in enumerate(
        (("nominal", "Pünktlich"), ("offset", "Bild"), ("scatter", "Elektrode"))
    ):
        xx = 0.748 + 0.091 * j
        fig.text(xx, 0.663, label, size=10.4, color=DIM, ha="center")
        for i, (tag, name, color) in enumerate(
            (
                ("direct", "Direkter Weg", INK),
                ("brief", "Puffer 420 µs", INK),
                ("buffer", "Puffer 800 µs", TEAL),
            )
        ):
            yy = 0.53 - 0.125 * i
            if j == 0:
                fig.text(
                    0.545, yy, name, size=11.2, weight="bold" if i == 2 else "normal", color=color
                )
            v = x["means"][tag][key]["full"]
            fig.text(
                xx, yy, str(round(total * v)), size=13, weight="bold", color=color, ha="center"
            )
            ax = fig.add_axes((xx - 0.035, yy - 0.033, 0.07, 0.009))
            ax.axhspan(0, 1, color=GRAY, lw=0)
            ax.axhspan(0, 1, xmin=0, xmax=v, color=color if i == 2 else DIM, lw=0)
            ax.axis("off")
    fig.text(0.545, 0.14, "Ein Fall verlangt 24 richtige Entscheidungen.", size=10, color=DIM)
    fig.text(
        0.045,
        0.047,
        "Links ist die erste gestreute Folge von Start 30930 zu sehen. Nach 600 µs zusätzlicher Laufzeit stimmen alle drei Zeitpunkte.",
        size=10.35,
        color=DIM,
    )
    save(fig, "pacing")


if __name__ == "__main__":
    d = DATA.parents[1] / "sensory_model/results"
    row = next(
        z
        for z in read(d / "pulse-held.json.gz")
        if z["description"]["name"] == "buffer" and z["description"]["seed"] == 30930
    )
    plot(read(d / "pulse-held-estimates.json.gz"), row["records"][0]["response"]["tests"][312])
