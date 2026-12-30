"""Plot measured contact composition and joint behavior after developmental exchanges."""

from collections import Counter

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(rows, report):
    fig = plt.figure(figsize=(12, 6.8))
    title(
        fig,
        "Wenn Bewegungskopien gemeinsam eintreffen",
        "32 Netzstarts  ·  128 Empfänger mit je sechs Eingängen  ·  32 Tauschrunden vor der ersten Lampenfolge",
    )
    fig.text(0.045, 0.752, "Eingänge aus derselben Gruppe", size=13, weight="bold")
    fig.text(0.537, 0.752, "Handlung und Vorhersage richtig", size=13, weight="bold")
    left = fig.add_axes((0.081, 0.26, 0.335, 0.396))
    left.set_axisbelow(True)
    left.grid(axis="y", color=GRAY, lw=0.9)
    left.set_xticks(range(4), ["3 + 3", "4 + 2", "5 + 1", "6 + 0"])
    left.set_ylim(0, 93)
    left.set_yticks(range(0, 91, 30), [str(i) + " %" for i in range(0, 91, 30)])
    for j, (tag, name, c) in enumerate(
        [("sham", "Anfang", INK), ("shuffle", "Gemischt", RUST), ("align", "Entwickelt", TEAL)]
    ):
        hist = Counter()
        for row in rows:
            if row["description"]["name"] != tag + "-0":
                continue
            groups = row["records"][0]["response"]["forecast"]["formation"]["after"]
            for r in groups:
                n = sum(i < 8 for i in r)
                hist[max(n, 6 - n)] += 1
        left.bar(
            [k + (j - 1) * 0.24 for k in range(4)],
            [100 * hist[u] / hist.total() for u in range(3, 7)],
            width=0.223,
            color=c,
            label=name,
        )
    left.legend(
        ncol=3,
        loc="lower center",
        bbox_to_anchor=(0.50, 1.0),
        frameon=False,
        fontsize=9.7,
        handlelength=1,
        handletextpad=0.5,
        columnspacing=1.05,
    )
    right = fig.add_axes((0.667, 0.25, 0.27, 0.437))
    right.set_yticks([])
    right.set_xlim(0, 455)
    right.set_xticks([0, 100, 200, 300, 400])
    right.grid(axis="x", color=GRAY, lw=0.9)
    right.set_axisbelow(True)
    for i, (tag, label, c) in enumerate(
        [
            ("bundle", "Vorgegeben", INK),
            ("align", "Entwickelt", TEAL),
            ("one_image", "Nur ein Zeichen", TEAL),
            ("noise", "Rauschbilder", INK),
            ("gain", "Verstärkt", INK),
            ("shuffle", "Zeitlich gemischt", RUST),
            ("sham", "Anfang", RUST),
        ]
    ):
        y = 6 - i
        v = round(report["means"][tag]["400-new"]["both"] * 768)
        right.barh(y, v, height=0.48, color=c)
        right.text(-17, y, label, va="center", ha="right", color=c, size=10.6)
        right.text(v + 10, y, str(v), va="center", weight="bold", color=c)
    fig.text(
        0.045,
        0.129,
        "Links zählt die Verteilung der sechs Bewegungskontakte. Rechts zählt jeder Erfolg auf neuen Bildern einmal.",
        size=11,
        color=DIM,
    )
    fig.text(
        0.045,
        0.065,
        "Alle 768 Fälle verlangen die passende Bewegung und die Vorhersage für beide entgegengesetzten Lampenbelegungen.",
        size=10.8,
        color=DIM,
    )
    save(fig, "formation")


if __name__ == "__main__":
    plot(read(DATA / "formed.json.gz"), read(DATA / "formed-estimates.json.gz"))
