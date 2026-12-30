"""Report the matched comparison by start and the early and late joint scores by view."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import NOVEL, read


def scored(arm, step):
    x = arm["masks"]
    return (
        x["96"]["first"]["correct"]
        & x[str(step)]["first"]["correct"]
        & x[str(step)]["second"]["correct"]
    )


def plot(x):
    fig = plt.figure(figsize=(12, 6.7))
    title(
        fig,
        "Welche Regeln bleiben gleichzeitig abrufbar?",
        "24 neue Starts · w und g, danach u und f · gleiche Schwellen und gleiche erlaubte Gewichtssumme",
    )
    starts = list(x["starts"].values())
    ax = fig.add_axes((0.078, 0.335, 0.419, 0.385))
    fig.text(0.055, 0.785, "Beide Regeln nach 192 neuen Übungen", size=13, weight="bold")
    for name, color in [("source", TEAL), ("target", RUST)]:
        ys = [scored(d["physical-" + name], 288).bit_count() for d in starts]
        ax.plot(range(10, 34), ys, "o", ms=6.2, color=color)
    ax.set_ylim(-1.3, 18.3)
    ax.set_xlim(9, 34)
    ax.set_xticks([10, 14, 18, 22, 26, 30, 33])
    ax.set_yticks(range(0, 19, 3))
    ax.set_ylabel("Gemeinsam gelöste Fälle von 18", labelpad=9, color=DIM)
    ax.set_xlabel("Netzstart ab 31300", labelpad=7, color=DIM)
    ax.grid(axis="y", color=GRAY)
    ax.set_axisbelow(True)
    for pos, color, text in [(0.081, TEAL, "Quellgrenze"), (0.251, RUST, "Zielgrenze")]:
        fig.text(pos, 0.197, "●", color=color, size=14)
        fig.text(pos + 0.023, 0.197, text, size=11)
    fig.text(0.55, 0.785, "Quellgrenze nach Ansicht", size=13, weight="bold")
    ax = fig.add_axes((0.630, 0.329, 0.30, 0.411))
    ax.set_xlim(0, 147)
    ax.set_xticks([0, 36, 72, 108, 144])
    ax.grid(axis="x", color=GRAY)
    ax.set_axisbelow(True)
    ax.set_yticks([2, 1, 0], NOVEL)
    ax.tick_params(pad=6)
    for p, step, color, tag in [
        (0.18, 192, "#8accc4", "96 neue Übungen"),
        (-0.18, 288, TEAL, "192 neue Übungen"),
    ]:
        mask = [scored(d["physical-source"], step) for d in starts]
        for j in range(3):
            y = 2 - j + p
            val = sum((m >> (6 * j) & 63).bit_count() for m in mask)
            ax.barh(y, val, height=0.30, color=color)
            ax.text(val + 3, y, str(val), color=INK, va="center", size=11, weight="bold")
        x0 = 0.55 if p > 0 else 0.76
        fig.text(x0, 0.197, "■", color=color, size=14)
        fig.text(x0 + 0.023, 0.197, tag, size=11)
    ax.set_xlabel("Gemeinsam gelöste Fälle von 144", labelpad=7, color=DIM)
    late = sum(scored(d["physical-source"], 288).bit_count() for d in starts)
    early = sum(scored(d["physical-source"], 192).bit_count() for d in starts)
    fig.text(
        0.045,
        0.107,
        f"Beim längeren Üben fällt das gemeinsame Ergebnis von {early} auf {late} Fälle.",
        color=TEAL,
        size=12.3,
        weight="bold",
    )
    fig.text(
        0.045,
        0.052,
        "Jeder Fall verlangt die erste Regel vor dem Weiterlernen und beide Regeln im selben späteren Zustand.",
        color=DIM,
        size=11,
    )
    save(fig, "question-confirmation")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/question-confirmation-estimates.json.gz"))
