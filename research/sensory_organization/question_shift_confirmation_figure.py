"""Show history-specific recall and the overlap between output and inner selection."""

from collections import Counter

from sensory_model.question_shift import metrics

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def overlaps(starts):
    results = Counter()
    for z in starts.values():
        for order in ("original", "flip"):
            a, b = [z[f"target-{order}-{name}"] for name in ("previous", "opposite")]
            behavior = metrics(a, b, "g0p55", "correct")["returned"]
            selection = metrics(a, b, "g0p55", "internal")["returned"]
            stronger = metrics(a, b, "g0p65", "correct")["returned"]
            transfer = metrics(a, b, "g0p55", "transfer")["returned"]
            results.update(
                same=(behavior & selection).bit_count(), stronger=(behavior & stronger).bit_count()
            )
            for i, v in enumerate(("zoom2", "joint", "bold")):
                results[v] += ((transfer >> (3 * i)) & 7).bit_count()
    return results


def plot(x):
    if len(x["counts"]) != 24 or len(x["means"]) != 30:
        raise ValueError("unexpected recall experiment")
    print(dict(overlaps(x["starts"])))
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wenn die alte Antwort ohne neues Lernen zurückkehrt",
        "24 neue Starts · 864 Fälle · die Messung ändert die Schwellen von 32 Zellen und erhält alle 20.192 Gewichte",
    )
    fig.text(0.045, 0.759, "Wie viele Antworten bestehen die Gegenprobe?", weight="bold", size=13)
    a = fig.add_axes((0.203, 0.27, 0.318, 0.43))
    levels = ("g0p55", "g0p65", "g55p0", "g0p0")
    a.set_yticks(range(4), ["Vorhersage +0,55", "Vorhersage +0,65", "Auswahl +0,55", "Unverändert"])
    a.set_xlim(0, 395)
    a.set_ylim(3.55, -0.55)
    a.set_xticks(range(0, 351, 100))
    a.grid(axis="x", color=GRAY, lw=1, zorder=0)
    a.tick_params(pad=7)
    a.set_xlabel("Fälle von 864", color=DIM, labelpad=9)
    for i, k in enumerate(levels):
        v = x["means"]["target-" + k]["correct"]
        for dy, key, color in ((-0.155, "simple", INK), (0.155, "returned", TEAL)):
            n = v[key]
            a.barh(i + dy, n, height=0.27, color=color, zorder=3)
            a.text(n + 6, i + dy, str(n), va="center", color=color, size=10, weight="bold")

    fig.text(0.572, 0.759, "Wo gelingt die Rückkehr?", weight="bold", size=13)
    b = fig.add_axes((0.647, 0.27, 0.296, 0.43))
    b.set_yticks(range(3), ["bold", "joint", "zoom2"])
    b.set_ylim(2.55, -0.55)
    b.set_xlim(0, 288)
    b.set_xticks([0, 72, 144, 216, 288])
    b.tick_params(pad=7)
    b.set_xlabel("Fälle je Ansicht von 288", color=DIM, labelpad=9)
    b.grid(axis="x", color=GRAY, lw=1, zorder=0)
    for i, key in enumerate(("bold", "joint", "zoom2")):
        v = x["means"]["target-g0p55-" + key]["correct"]
        for dy, field, color in ((-0.155, "simple", INK), (0.155, "returned", TEAL)):
            n = v[field]
            b.barh(i + dy, n, height=0.27, color=color, zorder=3)
            b.text(n + 6, i + dy, str(n), va="center", color=color, size=10, weight="bold")
    fig.text(0.045, 0.12, "■  Einfache Rückkehr", size=10.6, color=INK)
    fig.text(0.256, 0.12, "■  Rückkehr in beiden Vorgeschichten", size=10.6, color=TEAL)
    fig.text(0.646, 0.12, "Rechts nur Vorhersage +0,55", size=10.6, color=DIM)
    fig.text(
        0.045,
        0.048,
        "In keinem Fall bleibt zugleich die neue Regel in beiden Vorgeschichten verfügbar.",
        size=10.7,
        color=RUST,
    )
    save(fig, "question-shift-confirmation")


if __name__ == "__main__":
    plot(
        read(
            DATA.parent.parent
            / "sensory_model/results/question-shift-confirmation-estimates.json.gz"
        )
    )
