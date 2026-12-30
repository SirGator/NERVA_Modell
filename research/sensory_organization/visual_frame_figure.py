"""Plot matched endpoint contacts for every new seed on one identical VGA frame."""

from matplotlib.colors import LinearSegmentedColormap

from sensory_model.audit_visual_frame import evaluate
from sensory_model.visual_frame import ARCHIVE, read

from .figures import DIM, GRAY, INK, RUST, TEAL, plt, save, title

NAMES = {
    "spatial": "Räumlicher Kern",
    "mixed": "Vier Teile, gemischt",
    "layers": "Vier Teile, Schichten",
    "clusters": "Vier Teile, Zellgruppen",
}


def plot(report):
    trials = report["starts"]
    counts = report["totals"]
    if any(
        v["direct_changed"] or v["keys_diff"] or v["same_requests"] != len(trials)
        for v in counts.values()
    ):
        raise ValueError("The direct reference or the action comparison changed")
    fig = plt.figure(figsize=(13, 6.6))
    title(
        fig,
        "Welche Kontakte haben nach 50 ms ein anderes Gewicht?",
        "Erstes VGA-Bild · hippocampales Profil · 24 neue Starts · identische Lernaufträge in beiden Speicherverfahren",
    )
    fig.text(0.045, 0.755, "Mit Restbeträgen", size=13.2, weight="bold", color=TEAL)
    fig.text(0.246, 0.755, "Anzahl geänderter Endgewichte je Netz", size=11, color=DIM)
    fig.text(0.915, 0.755, "Starts mit", ha="center", size=10.4, weight="bold")
    fig.text(0.915, 0.717, "Änderung", ha="center", size=10.4, weight="bold")
    ax = fig.add_axes((0.209, 0.338, 0.644, 0.331))
    palette = LinearSegmentedColormap.from_list("weights", ["#ecf6f5", "#89ccbd", TEAL, "#004b4b"])
    maximum = max(
        m["final_contacts_accumulated"] for trial in trials.values() for m in trial.values()
    )
    ax.set_xlim(0, len(trials))
    ax.set_ylim(len(NAMES), 0)
    ax.set_yticks([i + 0.5 for i in range(len(NAMES))], NAMES.values())
    ax.set_xticks([i + 0.5 for i in range(len(trials))], [k[-2:] for k in trials])
    ax.tick_params(pad=7, axis="y", labelsize=10.7)
    ax.tick_params(pad=5, axis="x", labelsize=9.4)
    for i, layout in enumerate(NAMES):
        for j, trial in enumerate(trials.values()):
            x = trial[layout]
            n = x["final_contacts_accumulated"]
            color = palette(n / maximum) if n else (GRAY if x["no_request"] else "#ffe9d9")
            ax.add_patch(plt.Rectangle((j, i), 1, 1, facecolor=color, edgecolor="white", lw=1.6))
            ax.text(
                j + 0.5,
                i + 0.5,
                "–" if x["no_request"] else str(n),
                color="white"
                if n >= 0.56 * maximum
                else (RUST if not n and not x["no_request"] else INK),
                ha="center",
                va="center",
                size=9.7,
            )
        ax.text(
            len(trials) + 2.3,
            i + 0.5,
            f"{counts[layout]['carry_changed']} / {len(trials)}",
            ha="center",
            va="center",
            weight="bold",
            color=TEAL,
            size=11.2,
        )
    fig.text(0.21, 0.218, "Endziffern des Startwerts ab 31800", size=10.2, color=DIM)
    fig.text(0.50, 0.218, "–   Kein Auftrag", size=10.2, color=DIM)
    fig.text(0.662, 0.218, "0   Auftrag ohne Gewichtsänderung", size=10.2, color=RUST)
    fig.text(0.045, 0.115, "Direkte Speicherung", size=13.2, weight="bold")
    fig.text(0.246, 0.115, "In keiner der 96 Schaltungen änderte sich ein Gewicht.", size=11)
    fig.text(
        0.045,
        0.038,
        "Die vorgeschlagenen Tasten blieben in allen Paaren gleich. Jede Spalte zeigt denselben Startwert in vier Schaltungen.",
        size=10.5,
        color=DIM,
    )
    save(fig, "visual-frame")


if __name__ == "__main__":
    plot(evaluate(read(ARCHIVE)))
