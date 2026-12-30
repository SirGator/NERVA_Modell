"""Plot the signed intervention with both paths and their paired intervals."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x):
    fig = plt.figure(figsize=(12, 6.65))
    title(
        fig,
        "Welche Verbindungen übertragen den Lernvorsprung?",
        "24 neue Starts · nach 192 Gegenübungen und 96 erneuten Übungen · jeweils 432 Fälle pro Richtung",
    )
    fig.text(0.045, 0.765, "Einfluss auf vollständig gelöste Fälle", weight="bold", size=13)
    fig.text(
        0.045,
        0.715,
        "Mittel beider Richtungen mit 99-%-Intervall in Prozentpunkten",
        color=DIM,
        size=10,
    )
    ax = fig.add_axes((0.226, 0.23, 0.327, 0.446))
    keys = ("gate", "prediction", "both", "motor", "prediction-gate")
    ax.set_xlim(-2, 56)
    ax.set_ylim(-0.54, 4.54)
    ax.set_xticks(range(0, 51, 10))
    ax.set_yticks(
        range(4, -1, -1),
        ["Auswahl", "Vorhersage", "Beide zusammen", "Motorik", "Vorhersage − Auswahl"],
    )
    ax.tick_params(pad=7, labelsize=10.4)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=GRAY, lw=0.8)
    ax.axvline(5, ls="--", color=RUST, lw=1.35)
    ax.axhline(0.5, color=GRAY, lw=1.05)
    for i, k in enumerate(keys):
        d = x["comparisons"][k]
        y = 4 - i
        mean = d["mean"] * 100
        low, high = [t * 100 for t in d["interval"]]
        col = TEAL if low > 5 and d["tail"] < 0.01 else DIM
        ax.plot((low, high), (y, y), lw=2.8, color=col, solid_capstyle="round")
        ax.plot(mean, y, "o", ms=9.6, color=col, mec="white", mew=1.2)
        ax.text(
            max(high + 2.2, 8),
            y,
            number(mean, True),
            va="center",
            color=col,
            weight="bold",
            size=10.7,
        )
    fig.text(
        0.045,
        0.115,
        "Die gestrichelte Linie markiert die festgelegte Grenze von fünf Punkten.",
        color=RUST,
        size=10,
    )
    fig.text(0.61, 0.765, "Tausch der Vorhersage", weight="bold", size=13)
    fig.text(0.61, 0.715, "Vorherige Regelerfahrung des Empfängers", color=DIM, size=10)
    for i, (label, k) in enumerate((("ohne", "opposite"), ("mit", "rule"))):
        y = 0.61 - i * 0.208
        fig.text(0.61, y, label, weight="bold", color=INK, size=11)
        for j, suffix in enumerate(("", "-prediction")):
            z = round(len(x["starts"]) * x["means"][k + suffix]["96"]["correct"])
            offset = y - 0.049 - j * 0.057
            fig.text(
                0.61,
                offset,
                "ohne Tausch" if j == 0 else "mit Tausch",
                color=DIM,
                size=10,
                va="center",
            )
            ax = fig.add_axes((0.723, offset - 0.014, 0.216, 0.028))
            ax.set_axis_off()
            ax.set_xlim(0, 432)
            ax.barh([0], [432], color="#edf2f4")
            ax.barh([0], [z], color=TEAL if j else INK)
            ax.text(z + 11, 0, str(z), size=10, va="center", weight="bold")
    fig.text(0.61, 0.115, "Direkt nach dem Tausch gelingen noch 0 von 432.", color=DIM, size=10)
    save(fig, "exchange")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/visual-exchange-held-estimates.json.gz"))
