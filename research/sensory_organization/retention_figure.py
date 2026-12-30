"""Plot visual recovery, partial restoration and repeated local competition."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    means = x["means"]
    total = len(x["starts"]) * 18

    def count(k, field="joint"):
        return round(means[k][field] * total)

    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wann kommt eine verlorene Auswahl zurück?",
        f"{len(x['starts'])} Starts   ·   {total} vollständige Fälle möglich   ·   je 24 richtige Entscheidungen bei vollen und leeren Bildpositionen",
    )
    fig.text(0.045, 0.76, "Nach dem dritten Block", size=13, weight="bold")
    fig.text(0.542, 0.76, "Alle drei Bereiche begrenzt", size=13, weight="bold")
    left = fig.add_axes((0.231, 0.251, 0.225, 0.44))
    left.set_axisbelow(True)
    left.grid(axis="x", color=GRAY, lw=0.8)
    left.set_xlim(0, total * 1.14)
    left.set_ylim(-0.45, 5.3)
    left.set_xticks([0, 100, 200, 300, 400])
    left.set_yticks([])
    for j, (k, label, c) in enumerate(
        (
            ("trained", "Vor dem Verlust", INK),
            ("SSS", "Ohne Eingriff", RUST),
            ("SSS-only-gate", "Nur Auswahl", RUST),
            ("SSS-only-motor", "Nur Motorik", RUST),
            ("SSS-only-prediction", "Nur Vorhersage", TEAL),
            ("SSS-late", "Gemeinsam", TEAL),
        )
    ):
        n = count(k)
        left.barh(5 - j, n, height=0.48, color=c)
        left.text(-16, 5 - j, label, ha="right", va="center", size=10.6)
        left.text(n + 10, 5 - j, str(n), color=c, va="center", weight="bold", size=10.5)
    right = fig.add_axes((0.586, 0.251, 0.355, 0.44))
    right.grid(axis="y", color=GRAY, lw=0.8)
    right.set_axisbelow(True)
    right.set_xticks([0, 1], ["4 Blöcke", "6 Blöcke"])
    right.set_yticks([0, 100, 200, 300, 400])
    right.set_xlim(-0.48, 1.48)
    right.set_ylim(0, 495)
    for k, color, shift in [("each", TEAL, -0.16), ("late", RUST, 0.16)]:
        for i, n in enumerate([4, 6]):
            t = i + shift
            v = count("S" * n + "-" + k)
            right.bar(t, v, width=0.28, color=color)
            right.text(
                t,
                v + 24,
                str(v),
                color=color,
                size=10.4,
                weight="bold",
                ha="center",
                va="center",
            )
    fig.text(0.586, 0.155, "Nach jeder Übung", size=10.6, color=TEAL, weight="bold")
    fig.text(0.79, 0.155, "Erst beim Abruf", size=10.6, color=RUST, weight="bold")
    fig.text(
        0.045,
        0.066,
        "Ein Block enthält 48 Übungen. Die Eingriffe beim Abruf wirken nur auf einer Kopie, ohne erneute Demonstration.",
        color=DIM,
        size=10.9,
    )
    save(fig, "retention")


if __name__ == "__main__":
    plot(read(DATA.parents[1] / "sensory_model/results/preservation-estimates.json.gz"))
