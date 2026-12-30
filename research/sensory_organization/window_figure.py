"""Plot measured activation under two almost identical stimuli and component removals."""

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, number, plt, save, title
from .trials import read


def plot(x, example):
    fig = plt.figure(figsize=(12, 6.7))
    title(
        fig,
        "Wann beginnt die Frage?",
        "24 neue Starts   ·   7.488 Folgen je Bedingung   ·   12 oder 13 frühe Eingänge vor derselben verteilten Frage",
    )
    fig.text(0.045, 0.756, "Ein zusätzlicher Impuls verschiebt den Takt", size=12, weight="bold")
    for j, key in enumerate(("varied", "overload")):
        events = {t - 1: int(h, 16) for t, h in example[key]["events"]}
        trigger = next(t for t, b in events.items() if b >> 931 & 63)
        voltage = [
            (t, (b >> 675 & (2**128 - 1)).bit_count())
            for t, b in events.items()
            if b >> 675 & (2**128 - 1)
        ]
        if voltage[0][1] != 12 + j:
            raise ValueError("two different early groups required")
        ax = fig.add_axes((0.082, 0.522 - j * 0.295, 0.355, 0.154))
        ax.set(
            xlim=(-150, 6300), ylim=(0, 15), yticks=[0, 6, 12], xticks=[0, 1500, 3000, 4500, 6000]
        )
        ax.tick_params(pad=6, labelsize=9.6)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=GRAY, lw=0.8)
        times, counts = zip(*voltage, strict=True)
        ax.vlines(times, 0, counts, lw=2, color=INK)
        color = RUST if j else TEAL
        ax.axvline(trigger, color=color, lw=1.5, ls="--")
        ax.text(
            trigger + 110,
            12.7,
            f"Auslösung bei {trigger:,} µs".replace(",", "."),
            color=color,
            size=10,
            weight="bold",
        )
    fig.text(
        0.048, 0.45, "Eingänge", rotation="vertical", size=10, ha="right", va="center", color=DIM
    )
    fig.text(0.082, 0.13, "Zeit ab Vorimpuls in µs", size=10, color=DIM)
    fig.text(0.514, 0.756, "Frühe Zeichen nach zwölf Störimpulsen", size=12, weight="bold")
    fig.text(
        0.514, 0.69, "Gleiche Impulsfolge in den 675 nachgeschalteten Zellen", size=10.4, color=DIM
    )
    for i, (tag, label) in enumerate(
        (
            ("joint", "Gemeinsam"),
            ("recovery", "Längere Sperrzeit"),
            ("trigger", "Kürzere Integration"),
            ("memory", "Kürzere Speicherung"),
            ("early", "Niedrigere Schwelle"),
        )
    ):
        y = 0.585 - i * 0.087
        c = TEAL if not i else INK
        fraction = x["means"][tag]["edge"]["identical"]
        fig.text(0.514, y, label, color=c, size=11, weight="bold" if not i else "normal")
        ax = fig.add_axes((0.712, y - 0.002, 0.15, 0.024))
        ax.axhspan(0, 1, color=GRAY, lw=0)
        ax.axhspan(0, 1, xmin=0, xmax=fraction, color=c, lw=0)
        ax.axis("off")
        fig.text(
            0.949, y, number(100 * fraction) + " %", ha="right", weight="bold", size=11, color=c
        )
    fig.text(0.514, 0.13, "Pro Kontrolle ändert sich ein einzelner Parameter.", size=10, color=DIM)
    fig.text(
        0.045,
        0.046,
        "Bei 13 frühen Eingängen lösen alle fünf Schaltungen zu früh aus. Kein vollständiger Fall bleibt erhalten.",
        size=10.35,
        color=RUST,
    )
    save(fig, "window")


if __name__ == "__main__":
    d = DATA.parents[1] / "sensory_model/results"
    row = next(
        z
        for z in read(d / "onset-held.json.gz")
        if z["description"]["name"] == "joint" and z["description"]["seed"] == 30970
    )
    tests = row["records"][0]["response"]["tests"]
    i = next(
        i for i in range(72) if (int(tests[156 + i]["events"][0][1], 16) >> 675).bit_count() == 12
    )
    plot(
        read(d / "onset-held-estimates.json.gz"),
        {"varied": tests[156 + i], "overload": tests[468 + i]},
    )
