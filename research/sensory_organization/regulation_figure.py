"""Show the paired functional test and the time of the inhibitory signal."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    means = x["means"]
    total = 18 * len(x["starts"])

    def count(k):
        return round(means[k]["joint"]["full"] * total)

    fig = plt.figure(figsize=(12, 6.35))
    title(
        fig,
        "Wann verhindert die Vorhersage eine falsche Bewegung?",
        f"{len(x['starts'])} Netzstarts   ·   {total} Fälle   ·   je 8 Entscheidungen zwischen zwei Bildern und 16 mit einer leeren Position",
    )
    fig.text(0.045, 0.756, "Alle 24 Reaktionen richtig", size=13, weight="bold")
    fig.text(0.54, 0.756, "Ankunft der Hemmung", size=13, weight="bold")
    left = fig.add_axes((0.23, 0.255, 0.218, 0.442))
    right = fig.add_axes((0.672, 0.255, 0.228, 0.442))

    def bars(ax, items):
        ax.set_xlim(0, total * 1.14)
        ax.set_ylim(-0.55, len(items) - 0.45)
        ax.grid(axis="x", color=GRAY, lw=0.8)
        ax.set_xticks([0, 200, 400, 600])
        ax.set_axisbelow(True)
        ax.set_yticks([])
        for j, (k, label, color) in enumerate(items):
            y = len(items) - 1 - j
            n = count(k)
            ax.barh(y, n, height=0.52, color=color)
            ax.text(-25, y, label, ha="right", va="center", size=10.6)
            ax.text(n + 17, y, str(n), color=color, weight="bold", va="center", size=10.6)

    bars(
        left,
        [
            ("predict", "Mit Vorhersage", TEAL),
            ("retuned", "Kleiner, neu eingestellt", INK),
            ("original", "Kleinere Schaltung", INK),
            ("inactive", "Hemmwirkung aus", RUST),
            ("locked", "Lernen der Region aus", RUST),
            ("unpaired", "Lehrabzweige aus", RUST),
            ("same", "Eigene Seite hemmen", RUST),
        ],
    )
    bars(
        right,
        [
            ("before", "1 µs vorher", TEAL),
            ("predict", "Gleichzeitig", TEAL),
            ("after", "1 µs danach", RUST),
            ("late", "50 µs danach", RUST),
        ],
    )
    fig.text(
        0.045,
        0.126,
        "Die Zeitangaben beziehen sich auf das Eintreffen des Bildsignals an den Auswahlzellen bei 7.401 µs.",
        size=10.9,
        color=DIM,
    )
    fig.text(
        0.045,
        0.068,
        "Bei leerem Ziel muss jede Motorzelle still bleiben. Die Kontrollbedingungen rechts haben identische Lerngewichte.",
        size=10.9,
        color=DIM,
    )
    save(fig, "regulation")


if __name__ == "__main__":
    plot(read(DATA.parents[1] / "sensory_model/results/veto-estimates.json.gz"))
