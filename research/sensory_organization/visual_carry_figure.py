"""Separate changes in stored contacts from changes in responses to unseen pictures."""

from .figures import BASE, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read

DATA = BASE.parent / "sensory_model" / "results"
LABELS = {
    "cortical_native": "Kortikal · räumlich",
    "cortical_h4_clusters": "Kortikal · vier Teile",
    "hippocampal_native": "Hippocampal · räumlich",
    "hippocampal_h4_clusters": "Hippocampal · vier Teile",
}


def count(n):
    return f"{n:,}".replace(",", ".")


def plot(report):
    if len(report["starts"]) != 24:
        raise ValueError("the panel needs all 24 starts")
    fig = plt.figure(figsize=(13, 6.45))
    title(
        fig,
        "Welche Gewichtsunterschiede erreichen die Ausgabe?",
        "Dreifaktorregel mit Neuromodulation  ·  24 Starts pro Paar  ·  beide Reihenfolgen  ·  vier Teile mit je vier Zellgruppen",
    )
    fig.text(0.045, 0.77, "Veränderte Endgewichte", size=13.2, weight="bold")
    fig.text(
        0.045,
        0.717,
        "Gegenüber dem jeweiligen Anfangswert, über alle Verläufe mit beiden Übungen",
        size=10.4,
        color=DIM,
    )
    fig.text(0.649, 0.77, "Abweichende Antworten", size=13.2, weight="bold")
    fig.text(0.649, 0.717, "Direkt gegen Restbeträge, je 576 Bildpaare", size=10.4, color=DIM)
    left = fig.add_axes((0.217, 0.25, 0.376, 0.39))
    left.set_axisbelow(True)
    left.grid(axis="x", color=GRAY)
    left.set_yticks(range(4), LABELS.values())
    left.tick_params(axis="both", labelsize=10.4, pad=8)
    left.set_ylim(3.55, -0.55)
    limit = max(r["difference"]["carry_changed"] for r in report["means"].values())
    left.set_xlim(0, limit * 1.17)
    ticks = range(0, limit + 1, 10000)
    left.set_xticks(ticks, [count(t) for t in ticks])
    right = fig.add_axes((0.638, 0.25, 0.317, 0.39))
    right.set_xlim(-0.5, 2.5)
    right.set_ylim(3.55, -0.55)
    right.set_xticks([0, 1, 2], ["Kern", "Motorik", "Tasten"])
    right.xaxis.tick_top()
    right.tick_params(axis="x", labelsize=10.3, pad=5)
    right.set_yticks([])
    for y, key in enumerate(LABELS):
        diff = report["means"][key]["difference"]
        for shift, mode, color, label in (
            (-0.18, "direct", INK, "Direkt"),
            (0.18, "carry", TEAL, "Mit Restbeträgen"),
        ):
            n = diff[mode + "_changed"]
            left.barh(y + shift, n, height=0.28, color=color, label=label if y == 0 else None)
            left.text(n + 0.02 * limit, y + shift, count(n), va="center", color=color, size=10.1)
        for i, k in enumerate(("core", "motor", "keys")):
            n = diff[k]
            right.barh(y, 0.96, left=i - 0.48, height=0.87, color="#f7ede8" if n else "#eff4f6")
            right.text(
                i,
                y - 0.09,
                str(n),
                size=14.6,
                weight="bold",
                ha="center",
                va="center",
                color=RUST if n else DIM,
            )
            starts = report["decisions"][key][k]["starts"]
            right.text(
                i,
                y + 0.2,
                "1 Start" if starts == 1 else f"{starts} Starts",
                size=9.0,
                ha="center",
                va="center",
                color=DIM,
            )
    left.legend(
        ncol=2, loc="upper center", bbox_to_anchor=(0.44, -0.15), frameon=False, fontsize=10.6
    )
    fig.text(0.649, 0.161, "Gesamtzahl der abweichenden Bilder", size=10.3, color=DIM)
    fig.text(0.649, 0.117, "und Zahl der betroffenen Starts", size=10.3, color=DIM)
    fig.text(
        0.045,
        0.04,
        "Kern und Motorik vergleichen Zellkennung und Impulszeit. Eine andere Zeit kann die Zahl der Impulse und die Tastenauswahl unverändert lassen.",
        size=10.1,
        color=DIM,
    )
    save(fig, "visual-carry")


if __name__ == "__main__":
    plot(read(DATA / "visual-carry-estimates.json.gz"))
