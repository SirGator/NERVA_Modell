"""Show returns among exact losses and displacement of a second skill during refresh."""

from collections import Counter

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def history(samples, branch="repeat", arm="ab"):
    data = [r["arms"][branch][arm] for group in samples.values() for r in group if r["role"] == "b"]
    paths = Counter(
        "".join(str(int(v == 2)) for v in (r["counts"][0], r["counts"][-1], r["follow"]))
        for r in data
    )
    return dict(sorted(paths.items()))


def plot(x):
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Was kehrt beim Wiederlernen zurück?",
        "48 Netzstarts   ·   190 stabil verlorene Wechsel   ·   identische A-Beispiele für alle vier Vorgeschichten",
    )
    axis = fig.add_axes((0.083, 0.225, 0.49, 0.505))
    axis.set(xlim=(-0.6, 36.6), xticks=range(0, 37, 6), ylim=(-2, 102), yticks=range(0, 101, 20))
    axis.grid(axis="y", color=GRAY, lw=0.8)
    axis.tick_params(axis="both", pad=6)
    fig.text(0.055, 0.785, "Wieder richtige Wechsel je Messpunkt in %", size=12.4, weight="bold")
    fig.text(0.633, 0.785, "Zweimal in Folge richtig", size=12.4, weight="bold")
    fig.text(0.633, 0.729, "Vorgeschichte", size=10.4, color=DIM)
    fig.text(0.839, 0.729, "Fälle", size=10.4, color=DIM, ha="right")
    fig.text(0.955, 0.729, "Wartezeit¹", size=10.4, color=DIM, ha="right")
    for j, (k, tag, color, mark) in enumerate(
        (
            ("fresh", "Frisch", INK, "s"),
            ("ab", "A und B", TEAL, "o"),
            ("cb", "C und B", RUST, "D"),
            ("b", "Nur B", "#8050a0", "^"),
        )
    ):
        item = x["primary"]["arms"][k]
        y = 0.635 - 0.108 * j
        axis.plot(
            list(range(0, 37, 6)),
            [100 * v / item["n"] for v in item["curve"]],
            color=color,
            lw=2.2,
            marker=mark,
            mec="white",
            ms=7,
        )
        fig.add_artist(
            plt.Line2D(
                [0.636], [y], transform=fig.transFigure, ls="", marker=mark, ms=7, color=color
            )
        )
        fig.text(0.653, y, tag, va="center", size=11, color=color, weight="bold")
        fig.text(
            0.84,
            y,
            f"{item['reached']} / {item['n']}",
            ha="right",
            va="center",
            size=11,
            weight="bold",
        )
        fig.text(
            0.952, y, f"{item['mean']:.2f}".replace(".", ","), ha="right", va="center", size=11
        )
    fig.text(0.085, 0.12, "Weitere A-Beispiele", color=DIM, size=11)
    fig.text(
        0.632,
        0.163,
        "¹ Mittel bis zum ersten bestätigten Treffer,\n  begrenzt auf 30 Beispiele.",
        color=DIM,
        size=10.5,
        linespacing=1.5,
    )
    fig.text(
        0.05,
        0.044,
        "Ein Wechsel erfordert zwei richtige Antworten auf dasselbe Bild bei gegensätzlicher Belegung.",
        size=10.5,
        color=DIM,
    )
    save(fig, "savings")


def interference(x, transitions):
    fig = plt.figure(figsize=(12, 5.9))
    title(
        fig,
        "Geht die zweite Aufgabe beim Auffrischen verloren?",
        "Dasselbe Netz nach A und B   ·   alle 1.152 Fälle je Aufgabe auf neuen Darstellungen   ·   48 Starts",
    )
    axis = fig.add_axes((0.084, 0.213, 0.675, 0.50))
    axis.set(
        xlim=(-1, 50),
        xticks=[0, 6, 12, 18, 24, 30, 36, 48],
        ylim=(0, 450),
        yticks=range(0, 401, 100),
    )
    axis.axvspan(36, 50, color="#eef4f7")
    axis.tick_params(axis="both", pad=6)
    axis.grid(axis="y", color=GRAY, lw=0.7)
    a = x["subgroups"]["all"]["arms"]["ab"]
    b = x["second"]["repeat"]["ab"]
    for row, name, color, dy, mark in [(a, "A", TEAL, 12, "o"), (b, "B", RUST, -23, "s")]:
        counts = row["curve"] + [row["follow"]]
        steps = [*range(0, 37, 6), 48]
        axis.plot(steps, counts, color=color, marker=mark, mec="white", lw=2.4, ms=7)
        for j in (0, 6, 7):
            above = name == "B" if not j else (j == 6 or dy > 0)
            axis.text(
                steps[j],
                counts[j] + (14 if above else -16),
                str(counts[j]),
                ha="center",
                va="bottom" if above else "top",
                color=color,
                weight="bold",
                size=11,
            )
        fig.text(
            0.789,
            0.596 if name == "A" else 0.311,
            "Aufgabe " + name,
            color=color,
            weight="bold",
            size=13,
        )
    fig.text(0.044, 0.764, "Richtige Wechsel", size=11.2, weight="bold")
    fig.text(0.406, 0.764, "36 Beispiele A", size=11.2, weight="bold", color=TEAL)
    fig.text(0.601, 0.764, "12 Beispiele B", size=11.2, weight="bold", color=RUST)
    fig.text(0.083, 0.105, "Weitere Beispiele", size=10.8, color=DIM)
    kept = sum(v for k, v in transitions.items() if k.startswith("11"))
    fig.text(
        0.05,
        0.037,
        f"Von {b['curve'][0]} anfangs richtigen B-Wechseln bleiben nach 36 A-Beispielen {kept} erhalten. Neu gelöste Fälle bei B  {b['curve'][-1] - kept}",
        size=10.4,
        color=DIM,
    )
    save(fig, "interference")


if __name__ == "__main__":
    data = read(DATA / "savings-report.json.gz")
    plot(data)
    transitions = history(read(DATA / "savings-estimates.json.gz"))
    interference(data, transitions)
    print("B", transitions)
