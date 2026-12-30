"""Show history-sensitive returns by image and start for the predeclared primary comparison."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.8))
    title(
        fig,
        "Welche alten Antworten hängen von der Vorgeschichte ab?",
        "Große Zielgrenze · nach 192 identischen weiteren Übungen · einmalige Begrenzung beim Abruf",
    )
    fig.text(0.046, 0.765, "Wie viele Antworten kommen zurück?", size=13, weight="bold")
    a = fig.add_axes((0.139, 0.254, 0.32, 0.436))
    a.set_xlim(0, 288)
    a.set_ylim(2.5, -0.5)
    a.set_yticks(range(3), ["zoom2", "joint", "bold"])
    a.set_xticks([0, 72, 144, 216, 288])
    a.tick_params(pad=9)
    for position in range(0, 289, 72):
        a.axvline(position, color=GRAY, lw=1, zorder=0)
    for i, view in enumerate(("zoom2", "joint", "bold")):
        v = x["totals"]["target-" + view]["correct"]
        for y, key, col in ((i - 0.155, "simple", RUST), (i + 0.155, "returned", TEAL)):
            n = v[key]
            a.barh(y, n, height=0.25, color=col)
            a.text(n + 6, y, str(n), color=col, va="center", weight="bold", size=12)
    fig.text(0.046, 0.126, "●", color=RUST, size=14)
    fig.text(0.067, 0.126, "Ohne Gegenprobe", size=11)
    fig.text(0.263, 0.126, "●", color=TEAL, size=14)
    fig.text(0.284, 0.126, "Mit Gegenprobe", size=11)
    fig.text(0.548, 0.765, "Wie viele Starts tragen zum Ergebnis bei?", size=13, weight="bold")
    b = fig.add_axes((0.59, 0.254, 0.36, 0.436))
    b.set_ylim(-0.2, 12.5)
    b.set_xlim(-0.65, 23.65)
    b.set_xticks([0, 5, 11, 17, 23], ["31370", "31375", "31381", "31387", "31393"])
    b.set_yticks([0, 3, 6, 9, 12])
    b.tick_params(pad=8)
    for y in range(0, 13, 3):
        b.axhline(y, color=GRAY, lw=1, zorder=0)
    counts = [x["counts"][str(n)]["target"] for n in range(31370, 31394)]
    b.bar(range(24), counts, width=0.72, color=TEAL)
    for j, c in enumerate(counts):
        if not c:
            b.scatter(j, 0, s=22, color=RUST, zorder=3)
    fig.text(
        0.548,
        0.126,
        f"{sum(counts)} Rückkehrfälle auf {sum(bool(v) for v in counts)} von 24 Starts",
        size=11.5,
        color=INK,
        weight="bold",
    )
    fig.text(
        0.046,
        0.046,
        "Für die Gegenprobe müssen zwei Netze nach gegensätzlicher erster Übung jeweils ihre eigene alte Regel zeigen.",
        color=DIM,
        size=11,
    )
    save(fig, "question-recall")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/question-recall-estimates.json.gz"))
