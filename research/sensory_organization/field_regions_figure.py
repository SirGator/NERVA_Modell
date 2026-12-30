"""Show what each regional circuit retains at the six taught positions and a second font."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .foreground import VIEWS
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Welche gelernten Orte bleiben voneinander getrennt?",
        "Bewegter Cursor · vollständige Bilder je Ansicht von 36 · neun Zeichen in je vier Richtungen",
    )
    arms = ["global", "blocked", "compact", "local", "isolated", "wide"]
    labels = [
        "Gemeinsamer Beginn",
        "Lokaler Weg getrennt",
        "4 × 4 ohne Ring",
        "4 × 4 mit Ring",
        "8 × 8 ohne Ring",
        "8 × 8 mit Ring",
    ]
    ax = fig.add_axes((0.242, 0.239, 0.718, 0.47))
    ax.set_ylim(len(arms) - 0.5, -0.5)
    ax.set_xlim(-0.5, 9.18)
    ax.set_xticks([*range(7), 7.3, 8.63], [*VIEWS, "von 252", "Gewichte*"])
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(labels)), labels)
    ax.tick_params(pad=8)
    for i, key in enumerate(arms):
        if key == "local":
            ax.axhspan(i - 0.47, i + 0.47, color="#d8f1eb")
        else:
            ax.axhline(i + 0.5, color=GRAY, lw=0.85)

        def panel(order, key=key):
            return [
                sum(
                    case["passed"]
                    for d in x["moves"].values()
                    for k, case in d[key + "-" + order].items()
                    if k.startswith(f"stimuli-{v}-")
                )
                for v in VIEWS
            ]

        row = panel("front")
        if row != panel("back"):
            raise ValueError("the two learning orders need separate panels")
        for j, v in enumerate(row):
            ax.text(
                j,
                i,
                str(v),
                ha="center",
                va="center",
                size=12,
                weight="bold",
                color=TEAL if v == 36 else RUST if v == 0 else INK,
            )
        ax.text(7.3, i, str(sum(row)), ha="center", va="center", size=13, weight="bold")
        ax.text(
            8.63, i, f"{x['changed'][key]:,}".replace(",", "."), ha="center", va="center", size=12
        )
    ax.axvline(6.6, color=GRAY, lw=1)
    fig.text(
        0.046,
        0.154,
        "Bei umgekehrter Lernreihenfolge bleibt jede Trefferzahl gleich. Alle ruhenden Kontrollen gelingen.",
        size=11.5,
    )
    fig.text(
        0.046,
        0.075,
        "* Anzahl der gelernten Gewichte, die sich bei umgekehrter Reihenfolge ändern.",
        size=11,
        color=DIM,
    )
    save(fig, "field-regions")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/field-regions-estimates.json.gz"))
