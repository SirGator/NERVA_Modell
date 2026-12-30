"""Show delayed weight changes for every start in both profiles and the matched controls."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x):
    seeds = [str(n) for n in range(31650, 31674)]
    if set(x["starts"]) != set(seeds):
        raise ValueError("unmatched starts")
    fig = plt.figure(figsize=(12, 6.65))
    title(
        fig,
        "Gewichte ändern sich noch in der Bildpause",
        "Dreifaktorregel mit Neuromodulation · 100 bis 600 ms nach dem letzten Bild · 24 gepaarte Starts",
    )
    ax = fig.add_axes((0.093, 0.294, 0.854, 0.461))
    ticks = range(len(seeds))
    ax.set_xticks(ticks, [n[-2:] for n in seeds])
    ax.set_yticks([0, 50, 100, 200, 300, 400])
    ax.set_xlim(-0.65, 23.65)
    ax.set_ylim(-18, 415)
    ax.tick_params(pad=6, labelsize=10.4)
    ax.grid(axis="y", color=GRAY, lw=1, zorder=0)
    ax.axhline(50, color=DIM, lw=1, linestyle=(0, (4, 4)), zorder=1)
    fig.text(0.046, 0.788, "Kontakte mit geändertem Endgewicht", size=12.4, weight="bold")
    fig.text(0.945, 0.788, "Startnummer ab 31650", ha="right", color=DIM, size=10.5)
    series = {}
    for profile, color, marker, label, pos in (
        ("cortical", TEAL, "o", "Kortikal", 0.046),
        ("hippocampal", RUST, "D", "Hippocampal", 0.315),
    ):
        changes = [x["starts"][n][profile + "_on_three"] for n in seeds]
        if any(c["rest_cleared"] or c["rest_spikes"] for c in changes):
            raise ValueError("active control")
        vals = [c["rest"] for c in changes]
        series[profile] = vals
        ax.scatter(
            ticks,
            vals,
            s=54 if marker == "o" else 38,
            marker=marker,
            color=color,
            zorder=4,
            edgecolors="white",
            linewidths=0.75,
        )
        n = sum(v >= 50 for v in vals)
        if n != x["decisions"][profile]["delayed"]["starts"]:
            raise ValueError("different decision")
        icon = "●" if marker == "o" else "◆"
        fig.text(pos, 0.174, f"{icon}  {label}   {n} von 24", color=color, size=11.2, weight="bold")
    ax.vlines(ticks, series["cortical"], series["hippocampal"], color="#aebfc8", lw=1.6, zorder=2)
    fig.text(0.641, 0.174, "– –  Vergleichsgrenze von 50 Kontakten", color=DIM, size=10.7)
    fig.text(
        0.046,
        0.104,
        "Nach Entfernen der Lernspuren blieb jedes Gewicht in beiden Profilen unverändert.",
        color=INK,
        size=11.4,
        weight="bold",
    )
    fig.text(
        0.046,
        0.046,
        "In den anschließenden Bildtests änderte sich bei 3 von 2.304 Bildern die Kernimpulsfolge. Die Tastenauswahl blieb gleich.",
        color=DIM,
        size=10.3,
    )
    save(fig, "visual-rules")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/visual-rules-estimates.json.gz"))
