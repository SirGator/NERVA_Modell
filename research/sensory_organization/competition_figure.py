"""Plot held-out pair accuracy and each fixed non-inhibitory threshold."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    means = x["means"]
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wenn die Frage selbst anders aussieht",
        "36 Netzstarts  ·  648 Paarentscheidungen  ·  beide Fragen, beide Anordnungen und beide Bedeutungen müssen gelingen",
    )
    fig.text(0.045, 0.76, "Vollständige Bewegungen", size=13, weight="bold")
    fig.text(0.55, 0.76, "Gleiche Schaltung ohne Hemmwirkung", size=13, weight="bold")
    left = fig.add_axes((0.252, 0.263, 0.209, 0.435))
    left.set_xlim(0, 746)
    left.grid(axis="x", color=GRAY, lw=0.8)
    left.set_xticks([0, 200, 400, 600])
    left.set_yticks([])
    left.set_axisbelow(True)
    for i, (tag, label, c) in enumerate(
        (
            ("paired", "Gegenseitig gehemmt", TEAL),
            ("constant", "Einheitliche Schwelle", TEAL),
            ("best", "Je Netz beste Schwelle", INK),
            ("lower", "Frühere Schwelle 1,09", INK),
            ("plain", "Nur erregende Zellen", INK),
            ("cut", "Hemmwirkung aus", RUST),
            ("same", "Eigenen Weg gehemmt", RUST),
        )
    ):
        if tag == "best":
            n = sum(
                round(max(v["new"]["full"] for k, v in t.items() if k.startswith("cut")) * 18)
                for t in x["starts"].values()
            )
        else:
            n = round(means[tag]["new"]["full"] * 648)
        y = 6 - i
        left.barh(y, n, height=0.52, color=c)
        left.text(-24, y, label, ha="right", va="center", size=10.6)
        left.text(n + 17, y, str(n), color=c, weight="bold", va="center", size=10.4)
    right = fig.add_axes((0.589, 0.263, 0.355, 0.435))
    right.set_ylim(-22, 709)
    right.set_xlim(103.3, 116.7)
    levels = range(104, 117, 2)
    right.set_xticks(levels, [f"{t / 100:.2f}".replace(".", ",") for t in levels])
    right.set_yticks([0, 150, 300, 450, 600])
    right.set_axisbelow(True)
    right.grid(axis="y", color=GRAY, lw=0.8)
    values = [round(means["cut" if t == 108 else f"cut_{t}"]["new"]["full"] * 648) for t in levels]
    right.plot(levels, values, marker="o", color=RUST, lw=2.3)
    for t, n in zip(levels, values, strict=True):
        right.text(
            t, n + 34, str(n), color=RUST, va="bottom", ha="center", weight="bold", size=10.4
        )
    best = round(means["paired"]["new"]["full"] * 648)
    right.axhline(best, color=TEAL, lw=2)
    right.text(
        103.4, best + 28, f"Mit Hemmung bei 1,08     {best}", color=TEAL, weight="bold", size=10.6
    )
    fig.text(
        0.045,
        0.12,
        "Die Referenz links darf je Netz die beste der sieben Schwellen anhand der Prüfergebnisse auswählen.",
        color=DIM,
        size=11,
    )
    fig.text(
        0.045,
        0.057,
        "Rechts verwendet jeder Punkt dieselbe feste mittlere Schwelle für alle 36 Starts. Die Spannweite bleibt 0,08.",
        color=DIM,
        size=10.8,
    )
    save(fig, "competition")


if __name__ == "__main__":
    plot(read(DATA / "lateral-estimates.json.gz"))
