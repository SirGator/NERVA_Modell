"""Plot visible weight updates and action changes in the static VGA experiment."""

from sensory_model.audit_visual_guest import evaluate
from sensory_model.visual_guest import ARCHIVE, read

from .figures import DIM, GRAY, INK, RUST, TEAL, plt, save, title


def plot(x):
    result = evaluate(x)
    if len(result["same_direct_and_accumulated_requests"]) != 40:
        raise ValueError("unmatched delayed contributions")
    fig = plt.figure(figsize=(12, 7.3))
    title(
        fig,
        "Wenn kleine Lernbeiträge bei der Rundung verschwinden",
        "VGA-Testgast · ein Start · vier Hemisphären mit je vier Zellgruppen · 40 Fenster mit demselben Bild",
    )
    ax = fig.add_axes((0.093, 0.531, 0.824, 0.211))
    fig.text(0.046, 0.783, "Sichtbare Gewichtsänderungen je Fenster", size=12.8, weight="bold")
    ticks = range(1, 41)
    ax.set_xlim(0.5, 40.5)
    ax.set_ylim(-105, 2100)
    ax.set_xticks([])
    ax.set_yticks([0, 500, 1000, 1500, 2000], ["0", "500", "1.000", "1.500", "2.000"])
    ax.tick_params(pad=6, labelsize=10.4)
    ax.grid(axis="y", color=GRAY, lw=1, zorder=0)
    ax.bar(ticks, [d["changes"] for d in x["carry"]["frames"]], color=TEAL, width=0.78, zorder=3)
    ax.plot(ticks, [d["changes"] for d in x["auto"]["frames"]], lw=2.2, color=RUST, zorder=4)
    fig.text(0.093, 0.464, "■  Mit Restbeträgen     51.824", color=TEAL, size=11, weight="bold")
    fig.text(0.446, 0.464, "━  Direkt     0", color=RUST, size=11, weight="bold")
    fig.text(
        0.046,
        0.359,
        "Fenster mit anderer Tastenauswahl als bei direkter Speicherung",
        size=12.8,
        weight="bold",
    )
    ax = fig.add_axes((0.244, 0.162, 0.673, 0.145))
    ax.set_yticks([0, 1, 2], ["Mit Restbeträgen", "Ohne Neuromodulation", "Paarregel"])
    ax.set_xticks([1, 5, 10, 15, 20, 25, 30, 35, 40])
    ax.set_xlim(0.5, 40.5)
    ax.set_ylim(2.45, -0.45)
    ax.tick_params(pad=6, labelsize=10.5)
    for i, k in enumerate(("carry", "quiet", "pair")):
        changes = result[k]["different_windows"]["keys"]
        ax.bar(
            ticks,
            [0.65] * 40,
            width=0.85,
            bottom=i - 0.325,
            color=[RUST if t in changes else GRAY for t in ticks],
        )
        ax.text(
            41.8,
            i,
            str(len(changes)),
            ha="center",
            va="center",
            weight="bold",
            color=INK,
            size=11.4,
        )
    fig.text(
        0.046,
        0.04,
        "Jedes Fenster umfasst 50 ms Modellzeit. Bei direkter Speicherung und mit Restbeträgen war die Tastenauswahl durchgehend gleich.",
        color=DIM,
        size=10.4,
    )
    save(fig, "visual-guest")


if __name__ == "__main__":
    plot(read(ARCHIVE))
