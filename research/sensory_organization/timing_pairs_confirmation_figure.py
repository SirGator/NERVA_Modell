"""Show the individual network starts and the cost of late release at the same gain."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    if len(x["starts"]) != 20 or len(x["means"]) != 10:
        raise ValueError("unexpected held-out cohort")
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wenn die Hemmung zu stark wird",
        "20 neue Starts · 3.120 Folgen mit 22 frühen Impulsen · der dritte Teil soll die Frage auslösen",
    )
    fig.text(0.045, 0.758, "Vorsprung beim richtigen Zeitpunkt", weight="bold", size=13)
    a = fig.add_axes((0.215, 0.222, 0.293, 0.471))
    contrasts = (
        ("h4", "fixed", "Lernen bei 0,10"),
        ("h4", "input", "Innere Kontakte"),
        ("h4", "silent", "Zusätzliche Reize"),
        ("h4", "together", "Geteilte Reize"),
        ("h1", "h16", "1 gegenüber 16"),
        ("both13", "fixed13", "Lernen bei 0,13"),
    )
    a.set_xlim(-44, 66)
    a.set_xticks(range(-40, 61, 20), [str(n).replace("-", "−") for n in range(-40, 61, 20)])
    a.set_yticks(range(6), [v[2] for v in contrasts])
    a.set_ylim(5.5, -0.5)
    a.tick_params(pad=6)
    for n in range(-40, 61, 20):
        a.axvline(n, color=GRAY if n else DIM, lw=1, zorder=0)
    for i, (p, q, _) in enumerate(contrasts):
        gains = sorted(
            100 * (s[p]["lead22"]["timely"] - s[q]["lead22"]["timely"])
            for s in x["starts"].values()
        )
        avg = sum(gains) / 20
        c = TEAL if avg >= 0 else RUST
        a.scatter(
            gains,
            [i + ((j * 7) % 5 - 2) * 0.08 for j in range(len(gains))],
            color=c,
            s=14,
            alpha=0.52,
            lw=0,
        )
        a.scatter([avg], [i], marker="D", s=58, color=c, edgecolor="white", lw=0.8)
        a.text(
            max(gains) + 3,
            i,
            number(avg, True),
            ha="left",
            va="center",
            size=10,
            weight="bold",
            color=c,
        )
    a.set_xlabel("Differenz in Prozentpunkten", color=DIM, labelpad=9)

    fig.text(0.561, 0.758, "Erfolg der ganzen Entscheidung", weight="bold", size=13)
    b = fig.add_axes((0.676, 0.222, 0.266, 0.471))
    b.set_xticks((0, 120, 240, 360))
    b.set_xlim(0, 378)
    b.set_yticks(range(5), ["Fest 0,10", "Lernen 0,10", "Lernen 0,12", "Lernen 0,13", "Fest 0,13"])
    b.tick_params(pad=7)
    b.set_ylim(4.5, -0.5)
    b.grid(axis="x", lw=1, color=GRAY, zorder=0)
    for i, key in enumerate(("fixed", "h4", "both12", "both13", "fixed13")):
        for dy, mode, c in ((-0.17, "lead22", INK), (0.17, "split22", TEAL)):
            n = round(x["means"][key][mode]["full"] * 360)
            b.barh(i + dy, n, height=0.28, color=c, zorder=3)
            b.text(
                n + 9 if n < 64 else n - 9,
                i + dy,
                str(n),
                color=c if n < 64 else "white",
                ha="left" if n < 64 else "right",
                va="center",
                weight="bold",
                size=9.7,
            )
    b.set_xlabel("Vollständig gelöste Fälle von 360", color=DIM, labelpad=9)
    fig.text(0.046, 0.089, "●  Einzelner Start     ◆  Mittelwert", color=DIM, size=10.4)
    fig.text(0.568, 0.089, "■  22 gleichzeitig", color=INK, size=10.4)
    fig.text(0.746, 0.089, "■  Zweimal elf", color=TEAL, size=10.4)
    fig.text(
        0.046,
        0.031,
        "Alle Varianten lösen ohne Störung 354 von 360 Fällen. Beide Diagramme zeigen dieselben Netze.",
        color=DIM,
        size=10.2,
    )
    save(fig, "timing-pairs-confirmation")


if __name__ == "__main__":
    plot(
        read(
            DATA.parent.parent / "sensory_model/results/timing-pairs-confirmation-estimates.json.gz"
        )
    )
