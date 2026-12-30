"""Compare early and late joint selection by visual projection and question ordering."""

from sensory_model.dual_comparison import summary

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(estimates):
    fig = plt.figure(figsize=(12, 7.9))
    title(
        fig,
        "Was bleibt nach dem zweiten Block neuer Fragen?",
        "Beide Regeln vollständig richtig · je 54 Fälle · gleiche Zuordnung der Eingänge zur Motorik",
    )
    m = summary(estimates)
    keys = ["local", "paired"]
    labels = ["Lokal", "Breit und schmal"]
    for k, label in [
        ("segregated", "Getrennt"),
        ("blocks", "Hälften"),
        ("interleaved", "Abwechselnd"),
        ("mixed", "Gemischt"),
    ]:
        for source in ("a", "b"):
            first = k + "-" + source + "-same"
            twin = k + ("-b" if source == "a" else "-a") + "-cross"
            if m[first] != m[twin]:
                raise ValueError("two selection projections need separate rows")
            keys.append(first)
            labels.append(label + " " + source.upper())
    for i, order in enumerate(("original", "flip")):
        pos = 0.25 + 0.382 * i
        fig.text(
            pos, 0.78, ("Neue Fragen u und f", "Vertauscht zu f und u")[i], size=13, weight="bold"
        )
        ax = fig.add_axes((pos, 0.232, 0.312, 0.511))
        ax.set_yticks(range(len(labels)), labels if not i else [""] * len(labels))
        ax.set_xticks([0, 18, 36, 54])
        ax.tick_params(pad=7)
        ax.set_ylim(len(labels) - 0.5, -0.5)
        ax.set_xlim(-2.2, 56)
        ax.axhspan(-0.49, 1.49, color="#eaf2f4")
        for c in [0, 18, 36, 54]:
            ax.axvline(c, color=GRAY, lw=1)
        for j, k in enumerate(keys):
            a, b = m[k]["early_" + order], m[k]["late_" + order]
            ax.plot([a, b], [j, j], color=DIM, lw=1.5)
            ax.scatter(a, j, s=90, facecolors="white", edgecolors=INK, lw=1.6, zorder=3)
            ax.scatter(b, j, s=32, color=RUST if not b else TEAL, zorder=4)
    for x, col, mark, name in [
        (0.081, INK, "○", "Nach 192 Übungen"),
        (0.39, TEAL, "●", "Nach 288 Übungen"),
        (0.7, RUST, "●", "Am Ende kein Erfolg"),
    ]:
        fig.text(x, 0.118, mark, color=col, size=15)
        fig.text(x + 0.026, 0.118, name, size=11.4)
    fig.text(
        0.046,
        0.048,
        "A und B bezeichnen komplementäre Eingänge zur Vorhersage. Die beiden Wege zur Auswahl ergeben gleiche Fallzahlen.",
        color=DIM,
        size=10.6,
    )
    save(fig, "question-dual")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/question-dual-estimates.json.gz"))
