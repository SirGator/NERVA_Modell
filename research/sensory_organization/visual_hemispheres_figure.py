"""Compare exact preservation of both visual blocks across all native circuit variants."""

from .figures import DATA, DIM, GRAY, RUST, TEAL, plt, save, title
from .trials import read

LABELS = {
    "native": "Räumlicher Kern",
    "h1": "1 Teil",
    "h2": "2 Teile",
    "h3": "3 Teile",
    "h4": "4 Teile",
    "h6": "6 Teile",
    "h8": "8 Teile",
    "h16": "16 Teile",
    "h4_closed": "4 · ohne Brücken",
    "h4_half": "4 · zwei Brücken",
    "h4_layers": "4 · vier Schichten",
    "h4_clusters": "4 · vier Zellgruppen",
    "h2_small": "2 · 64 und 192 Zellen",
    "h2_large": "2 · 192 und 64 Zellen",
}


def plot(x):
    if len(x["starts"]) != 24:
        raise ValueError("unmatched cohort")
    fig = plt.figure(figsize=(12, 8.85))
    title(
        fig,
        "Welche Bildreaktion bleibt nach der zweiten Übung?",
        "Eindeutig einer Übung zugeordnete Kernimpulsfolgen · je 288 Prüfungen · beide Reihenfolgen · 24 Starts",
    )
    for pos, profile, heading in (
        (0.232, "cortical", "Kortikales Profil"),
        (0.622, "hippocampal", "Hippocampales Profil"),
    ):
        ax = fig.add_axes((pos, 0.183, 0.337, 0.57))
        fig.text(pos, 0.788, heading, size=13.0, weight="bold")
        ax.set_ylim(len(LABELS) - 0.47, -0.53)
        ax.set_xlim(0, 34)
        ax.set_xticks(list(range(0, 29, 5)))
        if profile == "cortical":
            ax.set_yticks(range(len(LABELS)), list(LABELS.values()))
        else:
            ax.set_yticks([])
        ax.tick_params(pad=6, labelsize=10.6)
        for t in range(0, 29, 5):
            ax.axvline(t, color=GRAY, lw=0.9, zorder=0)
        for h in (0.5, 7.5, 11.5):
            ax.axhline(h, color=GRAY, lw=1.2, zorder=1)
        for i, k in enumerate(LABELS):
            v = x["means"][profile + "_" + k]
            for key, dy, color, xp in (
                ("first_core", -0.165, TEAL, 29),
                ("second_core", 0.165, RUST, 33.3),
            ):
                n = v[key]["exact"]
                ax.barh(i + dy, n, height=0.26, color=color, zorder=3)
                ax.text(
                    xp, i, str(n), color=color, size=10.6, weight="bold", ha="right", va="center"
                )
    fig.text(0.046, 0.093, "■  Erste Übung", color=TEAL, size=11.3, weight="bold")
    fig.text(0.235, 0.093, "■  Zweite Übung", color=RUST, size=11.3, weight="bold")
    fig.text(
        0.443,
        0.093,
        "Bei mehreren Teilen gilt, sofern nicht anders angegeben,\neine ausgehende Brücke pro Zelle.",
        color=DIM,
        size=10.5,
        va="center",
    )
    fig.text(
        0.046,
        0.032,
        "Gezählt werden exakte Impulsfolgen, die von beiden Kontrollen abweichen. Für die Bilder ist keine richtige Taste vorgegeben.",
        color=DIM,
        size=10.3,
    )
    save(fig, "visual-hemispheres")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/visual-hemispheres-estimates.json.gz"))
