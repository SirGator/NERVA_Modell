"""Show exact switches, retention and third responses on the same initial disagreements."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read

LABELS = {
    "voltage": "Spannung im Kern",
    "burst": "Verstärkender Strom",
    "adaptation": "Abschwächender Strom",
    "threshold": "Schwellenanpassung",
    "intrinsic": "Alle Ströme und Schwelle",
    "core": "Zusätzlich Kernspannung",
    "motor": "Nur Motorspannung",
    "all": "Kern und Motorspannung",
}


def plot(x):
    means = x["means"]["hippocampal"]
    if len(x["starts"]) != 24:
        raise ValueError("unmatched cohort")
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Welche Zellzustände übertragen die Impulsfolge?",
        "Hippocampales Profil · 24 Starts · gleiche Gewichte und frische Freisetzung · 220 zuvor verschiedene Kernantworten",
    )
    for pos, destination, heading in (
        (0.253, "frozen", "Zur Kontrolle ohne Lernen"),
        (0.63, "reset", "Zum Netz nach dem Lernen"),
    ):
        ax = fig.add_axes((pos, 0.217, 0.317, 0.492))
        fig.text(pos, 0.762, heading, size=12.8, weight="bold")
        ax.set_ylim(len(LABELS) - 0.48, -0.52)
        ax.set_xlim(0, 249)
        ax.set_xticks([0, 55, 110, 165, 220])
        ax.tick_params(pad=6, labelsize=10.4)
        if destination == "frozen":
            ax.set_yticks(range(len(LABELS)), list(LABELS.values()))
        else:
            ax.set_yticks([])
        ax.grid(axis="x", color=GRAY, lw=1, zorder=0)
        for h in (3.5, 5.5):
            ax.axhline(h, color=GRAY, lw=1, zorder=0)
        for i, k in enumerate(LABELS):
            v = means[f"fresh_{destination}_{k}"]
            total = 0
            for role, color in (("donor", TEAL), ("other", RUST), ("recipient", "#dce6eb")):
                n = v["core_" + role]
                ax.barh(i, n, left=total, color=color, height=0.565, zorder=3)
                total += n
            if total != 220:
                raise ValueError("unmatched responses")
            ax.text(226, i, str(v["core_donor"]), weight="bold", color=TEAL, va="center", size=10.2)
    fig.text(0.046, 0.108, "■  Exakt wie der Spender", color=TEAL, size=10.8, weight="bold")
    fig.text(0.32, 0.108, "■  Andere Impulsfolge", color=RUST, size=10.8, weight="bold")
    fig.text(0.58, 0.108, "■", color="#b4c9d4", size=12)
    fig.text(0.60, 0.108, "Weiterhin wie der Empfänger", color=INK, size=10.8, weight="bold")
    fig.text(
        0.046,
        0.04,
        "Die Zahlen rechts zählen exakte Wechsel zum Spender. Die beiden Richtungen prüfen dieselben Bilder in denselben Netzen.",
        size=10.2,
        color=DIM,
    )
    save(fig, "visual-cell")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/visual-cell-estimates.json.gz"))
