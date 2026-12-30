"""Show both directions of timing changes and transfer to the second disturbance."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read

LABELS = {
    "rotate_input": "Eingänge verschoben",
    "rotate_inner": "Innen verschoben",
    "rotate_both": "Beide verschoben",
    "mean_input": "Eingänge gemittelt",
    "mean_inner": "Innen gemittelt",
    "mean_both": "Beide gemittelt",
    "global": "Zwei globale Mittel",
    "reset_input": "Eingänge zurückgesetzt",
    "reset_inner": "Innen zurückgesetzt",
}


def plot(x):
    if set(x["means"]) != set(LABELS) | {"unchanged"} or len(x["triggers"]) != 8:
        raise ValueError("unexpected timing treatments")
    fig = plt.figure(figsize=(12, 7.2))
    title(
        fig,
        "Wo kommt es auf die Zuordnung der Gewichte an?",
        "8 Starts · je 1.248 Folgen mit 22 frühen Impulsen · jede Kopie beginnt beim selben erlernten Stand",
    )
    fig.text(
        0.046,
        0.78,
        "Wechsel des Zeitpunkts bei 22 gleichzeitigen Impulsen",
        size=12.5,
        weight="bold",
    )
    fig.text(0.64, 0.78, "Rechtzeitig ausgelöste Folgen", size=12.5, weight="bold")
    a = fig.add_axes((0.23, 0.212, 0.364, 0.527))
    b = fig.add_axes((0.644, 0.212, 0.297, 0.527))
    a.set_xlim(-507, 117)
    a.set_xticks((-400, -300, -200, -100, 0, 100), ["400", "300", "200", "100", "0", "100"])
    a.set_yticks(range(9), list(LABELS.values()))
    b.set_yticks([])
    b.set_xlim(0, 1040)
    b.set_xticks([0, 250, 500, 750, 1000])
    for axis in (a, b):
        axis.set_ylim(8.5, -0.5)
        axis.tick_params(pad=6)
        axis.grid(axis="x", color=GRAY, lw=1, zorder=0)
        for h in (2.5, 6.5):
            axis.axhline(h, color=GRAY, lw=1, zorder=0)
    a.axvline(0, color=DIM, lw=1, zorder=0)
    for i, k in enumerate(LABELS):
        for suffix, sign, color in (("loss", -1, RUST), ("gain", 1, TEAL)):
            n = x["pairs"][k]["lead22_" + suffix]
            a.barh(i, sign * n, height=0.46, color=color, zorder=3)
            a.text(
                sign * (n + 9),
                i,
                str(n),
                size=10,
                weight="bold",
                color=color,
                ha="left" if sign > 0 else "right",
                va="center",
            )
        for mode, dy, color in (("lead22", -0.165, INK), ("split22", 0.165, TEAL)):
            n = round(x["means"][k][mode]["timely"] * 1248)
            b.barh(i + dy, n, height=0.29, color=color, zorder=3)
            b.text(
                n + 17, i + dy, str(n), size=9.6, weight="bold", color=color, ha="left", va="center"
            )
    fig.text(0.159, 0.106, "■  Zuvor rechtzeitig, jetzt verfehlt", color=RUST, size=10)
    fig.text(0.428, 0.106, "■  Neu rechtzeitig", color=TEAL, size=10)
    fig.text(0.644, 0.106, "■  22 gleichzeitig", color=INK, size=10)
    fig.text(0.803, 0.106, "■  Zweimal elf", color=TEAL, size=10)
    base = x["means"]["unchanged"]
    single, split = [round(base[m]["timely"] * 1248) for m in ("lead22", "split22")]
    fig.text(
        0.046,
        0.043,
        f"Ohne Eingriff treffen {single} Folgen mit 22 gleichzeitigen Impulsen und {split} Folgen mit zweimal elf Impulsen den Zeitpunkt.",
        size=10.4,
        color=DIM,
    )
    save(fig, "timing-weights")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/timing-weights-estimates.json.gz"))
