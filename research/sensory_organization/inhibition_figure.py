"""Plot successful sequences and the two experimentally shifted response boundaries."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(result, early, late):
    fig = plt.figure(figsize=(12, 6.8))
    title(
        fig,
        "Wann verhindert Hemmung eine zweite Antwort?",
        "Links zählen vollständige Folgen bei drei Reizzeiten. Rechts wird der Beginn der Hemmung verschoben.",
    )
    fig.text(0.045, 0.75, "Beide Lampenbelegungen", size=13, weight="bold")
    fig.text(0.504, 0.75, "Eine Mikrosekunde an der Grenze", size=13, weight="bold")
    ax = fig.add_axes((0.227, 0.25, 0.192, 0.421))
    ax.set_xlim(0, 825)
    ax.set_xticks([0, 200, 400, 600, 800])
    ax.set_yticks([])
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=GRAY, lw=0.9)
    for y, (key, label, c) in enumerate(
        (
            ("frozen", "Eingänge fest", RUST),
            ("cross", "Ziele vertauscht", RUST),
            ("shuffle", "Zeiten gemischt", RUST),
            ("gain", "Verstärkt", INK),
            ("formed_feedback", "Entwickelt + Motor", INK),
            ("formed", "Entwickelt + lokal", TEAL),
            ("feedback", "Motorfeedback", INK),
            ("local", "Lokal gelernt", TEAL),
        )
    ):
        n = round(result[key]["new"]["sequence"] * 1536)
        ax.barh(y, n, color=c, height=0.55)
        ax.text(-22, y, label, color=c, ha="right", va="center", size=10.4)
        ax.text(n + 17, y, str(n), color=c, weight="bold", va="center", size=10.4)
    rx = fig.add_axes((0.704, 0.26, 0.23, 0.365))
    rx.set_xlim(-0.5, 4.5)
    rx.set_ylim(-0.5, 6.5)
    rx.set_xticks(range(5), ["10.640", "10.641", "10.840", "10.841", "12.000"], fontsize=9.4)
    rx.xaxis.tick_top()
    rx.tick_params(pad=6)
    rx.set_yticks([])
    for y, (k, l) in enumerate(
        (
            ("local", "Lokal"),
            ("feedback_early", "Motor − 200 µs"),
            ("feedback", "Motor"),
            ("local_late", "Lokal + 200 µs"),
            ("cut", "Ausgang getrennt"),
        )
    ):
        ry = 5.8 - y
        rx.text(-0.7, ry, l, ha="right", va="center", size=10.2)
        for j, t in enumerate((10640, 10641, 10840, 10841, 12000)):
            n = round(early[k]["new"][f"{t}-exact"] * 144)
            rx.barh(ry, 0.93, left=j - 0.465, color=(TEAL if n else "#eaf0f3"), height=0.89)
            rx.text(
                j,
                ry,
                str(n),
                color=("white" if n else DIM),
                weight="bold",
                ha="center",
                va="center",
            )
    for j, k in enumerate(("local", "feedback")):
        y = 0.52 - j * 0.83
        rx.text(
            -0.7,
            y,
            ("Lokal, 600 µs später", "Motor, 600 µs später")[j],
            va="center",
            ha="right",
            size=10.2,
        )
        for i, t in enumerate((11240, 11241, 11440, 11441, 12000)):
            n = round(late[k]["new"][f"{t}-exact"] * 144)
            rx.barh(y, 0.93, left=i - 0.465, color=TEAL if n == 72 else INK, height=0.74)
            rx.text(i, y, str(n), color="white", weight="bold", ha="center", va="center")
    fig.text(0.504, 0.682, "Zeitpunkt des Lampenreizes in µs", color=DIM, size=10.6)
    fig.text(
        0.045,
        0.131,
        "Links  ·  32 Starts, 1.536 Fälle je Bedingung.     Rechts  ·  12 weitere Starts, 144 Fälle je Feld.",
        color=DIM,
        size=11,
    )
    fig.text(
        0.045,
        0.065,
        "Die unteren zwei Zeilen verschieben die ersten vier Reizzeiten um 600 µs. Die letzte Spalte bleibt bei 12.000 µs.",
        color=DIM,
        size=10.6,
    )
    save(fig, "inhibition")


if __name__ == "__main__":
    plot(
        *(
            read(DATA / (key + "-estimates.json.gz"))["means"]
            for key in ("inhibited", "edgein", "edgeout")
        )
    )
