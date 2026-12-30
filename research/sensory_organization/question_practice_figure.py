"""Plot the two sequences of practice contrasts in the held-out question pairs."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    totals = x["totals"]
    if len(x["starts"]) != 28 or totals["novel"]["old96"]["initial"] != 1008:
        raise ValueError("unexpected question cohort")
    fig = plt.figure(figsize=(12, 6.8))
    title(
        fig,
        "Wie oft bleiben beide Regeln abrufbar?",
        "28 neue Starts · beide Zuordnungen jeder Frage · gemeinsame Erfolge nach dem Weiterlernen",
    )
    fig.text(0.048, 0.758, "Anteil der 1.008 Fälle je Gruppe", size=13, weight="bold")
    a = fig.add_axes((0.163, 0.225, 0.30, 0.47))
    a.set_xlim(0, 105)
    a.set_ylim(-0.5, 4.5)
    a.set_xticks(range(0, 101, 25), [f"{i} %" for i in range(0, 101, 25)])
    a.set_yticks(range(5), ["B", "B B", "B A", "Einzelwechsel", "A B"])
    a.tick_params(axis="both", pad=8)
    a.invert_yaxis()
    for x0 in (0, 25, 50, 75, 100):
        a.axvline(x0, color=GRAY, lw=0.85, zorder=0)
    for i, k in enumerate(("short", "long", "new96", "old1", "old96")):
        for group, dy, c in (("novel", -0.165, TEAL), ("uf", 0.165, INK)):
            p = 100 * totals[group][k]["joint"] / 1008
            a.barh(i + dy, p, height=0.28, color=c)
            a.text(
                p - 1.6,
                i + dy,
                number(p),
                ha="right",
                va="center",
                color="white",
                weight="bold",
                size=9.4,
            )
    fig.text(0.103, 0.128, "●  Sieben neue Paare", size=11, color=TEAL)
    fig.text(0.305, 0.128, "●  u und f", size=11, color=INK)
    fig.text(0.553, 0.758, "A B gegenüber Einzelwechsel", size=13, weight="bold")
    pairs = ("ab", "de", "kn", "lp", "oq", "ts", "vz")
    b = fig.add_axes((0.589, 0.225, 0.35, 0.47))
    b.set_xlim(-38, 49)
    b.set_ylim(-0.5, 6.5)
    b.invert_yaxis()
    b.set_xticks([-30, -15, 0, 15, 30, 45], ["−30", "−15", "0", "+15", "+30", "+45"])
    b.set_yticks(range(len(pairs)), pairs)
    b.tick_params(pad=8)
    for x0 in (-30, -15, 0, 15, 30, 45):
        b.axvline(x0, color=GRAY if x0 else DIM, lw=0.9, zorder=0)
    for i, key in enumerate(pairs):
        row = totals[key]
        diff = 100 * (row["old96"]["joint"] - row["old1"]["joint"]) / 144
        c = TEAL if diff >= 0 else RUST
        b.barh(i, diff, height=0.55, color=c)
        b.text(
            diff + (1.5 if diff >= 0 else -1.5),
            i,
            number(diff, True),
            ha="left" if diff >= 0 else "right",
            va="center",
            size=10.4,
            color=c,
            weight="bold",
        )
    fig.text(0.585, 0.128, "Differenz in Prozentpunkten · je 144 Fälle", size=10.8, color=DIM)
    fig.text(
        0.048,
        0.042,
        "Alle beginnen mit A B. Jeder weitere Block A enthält 96 alte Fragen, B enthält 96 neue.",
        size=10.4,
        color=DIM,
    )
    save(fig, "question-practice")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/question-practice-estimates.json.gz"))
