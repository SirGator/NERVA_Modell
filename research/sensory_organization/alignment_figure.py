"""An oblique displacement and the measured outcome of the nine paths."""

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from .alignment import LETTERS, panel
from .figures import DATA, DIM, INK, RUST, TEAL, plt, save, title
from .foreground import VIEWS, active
from .trials import read


def plot(rows):
    v = VIEWS.index("base")

    def get(name):
        return next(
            x["records"][0]["response"]
            for x in rows
            if x["description"]["name"] == name and x["description"]["seed"] == v
        )

    observed = get("match")
    n = len(observed["pixels"])
    i = list(panel()).index(("near", "x", 1, -1))
    sample = observed["tests"][i]
    mask = active(sample)
    votes = np.array(
        [
            sum(
                mask >> (23 + 10 * n + 54 * j + 6 * k + 3 * sign) & 1
                for j in range(n)
                for sign in (0, 1)
            )
            for k in range(9)
        ]
    )
    if not (mask >> (13 + 10 * n) & 511) == 1 << 6:
        raise ValueError("unexpected path")
    # Convert the incoming offsets to displacements of the stimulus.
    votes = votes[::-1].reshape(3, 3)
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wenn das Bild um einen Pixel verrutscht",
        "Ein x nach rechts oben versetzt  ·  eine Übung mit h in der Grundansicht",
    )
    fig.text(0.045, 0.765, "Widersprüche je Bildlage", size=13, weight="bold")
    ax = fig.add_axes((0.045, 0.30, 0.255, 0.42))
    ax.imshow(
        votes,
        vmin=0,
        vmax=votes.max(),
        cmap=LinearSegmentedColormap.from_list("heat", [TEAL, "#f0f4f6", "#f5e4d7"]),
    )
    ax.set_xticks(range(3), ["links", "mittig", "rechts"])
    ax.yaxis.tick_right()
    ax.set_yticks(range(3), ["oben", "mittig", "unten"])
    for (r, c), count in np.ndenumerate(votes):
        ax.text(
            c,
            r,
            str(int(count)),
            ha="center",
            va="center",
            color="white" if not count else INK,
            weight="bold",
            size=15,
        )
    records = {a: get(a)["tests"][i] for a in ("tie", "reversed", "match")}
    first = min((abs(p) - 1) % 1280 for p in records["tie"]["signal"])
    top = min((abs(p) - 1) // 1280 for p in records["tie"]["signal"])
    colors = LinearSegmentedColormap.from_list("delta", [RUST, "#f1f5f7", TEAL])
    for j, (k, label) in enumerate(
        [("tie", "1   Eingang"), ("reversed", "2   Gekreuzt"), ("match", "3   Passend")]
    ):
        x = 0.393 + 0.189 * j
        fig.text(x, 0.725, label, weight="bold", size=12)
        signal = {abs(p) - 1: 1 if p > 0 else -1 for p in records[k]["signal"]}
        mat = np.array(
            [
                [signal.get(y * 1280 + c, 0) for c in range(first - 3, first + 23)]
                for y in range(top - 3, top + 22)
            ]
        )
        if np.count_nonzero(mat) != len(signal):
            raise ValueError("truncated output")
        ax = fig.add_axes((x, 0.348, 0.166, 0.306))
        ax.pcolormesh(mat[::-1], vmin=-1, vmax=1, cmap=colors)
        ax.set_aspect("equal")
        ax.set_axis_off()
        fig.text(x, 0.295, f"{len(signal)} Impulse", size=11, color=DIM)
    fig.text(
        0.045,
        0.171,
        "Die Auswahl stimmt in beiden Projektionen. Erst der passende Ausgang stellt das Zeichen wieder her.",
        size=12.3,
        weight="bold",
    )
    fig.text(
        0.045,
        0.098,
        "Grün und Orange zeigen Zunahme und Abnahme der Helligkeit. Gezählt werden die Vorzeichen ab 48 Stufen.",
        size=11,
        color=DIM,
    )
    fig.text(
        0.045,
        0.044,
        f"Alle {len(LETTERS)} Prüfzeichen in sieben Ansichten  ·  448 von 448 verschobenen Bildern richtig  ·  0 bei gekreuztem Ausgang",
        size=10.6,
        color=DIM,
    )
    save(fig, "alignment")


if __name__ == "__main__":
    plot(read(DATA / "shifted.json.gz"))
