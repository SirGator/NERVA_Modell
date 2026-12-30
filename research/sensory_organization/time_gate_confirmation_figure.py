"""Show what the clock released and what the decision circuit actually received."""

from sensory_model.cohort import records

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read

ROOT = DATA.parent.parent / "sensory_model/results"
KEYS = ("copy", "idle", "fast")
LABELS = ("Hemmung · 330 µs", "Ohne Hemmung · 330 µs", "Hemmung · 100 µs")
COLORS = (TEAL, RUST, INK)


def first_example(items):
    result = {}
    for _ in KEYS:
        item = next(items)
        meta = item["description"]
        assert meta["seed"] == 31450
        slot = meta["spec"]["modes"].index("lead22")
        values = item["records"][0]["response"]["tests"][slot * 156]["events"]
        events = [(at, int(code, 16)) for at, code in values]
        trigger = next(at for at, b in events if b >> 931 & 63)
        signs = [
            (at, (b & ((1 << 128) - 1)).bit_count()) for at, b in events if b & ((1 << 128) - 1)
        ]
        result[meta["name"]] = (trigger, signs)
    return result


def plot(x, sample):
    fig = plt.figure(figsize=(12, 7.15))
    title(
        fig,
        "Wann kommt das ganze Bild an?",
        "22 frühe Eingänge · 24 neue Starts · gleiche Anzahl von Zellen und Verbindungen",
    )
    fig.text(0.048, 0.758, "Einzelne Bildfolge aus Start 31450", size=13, weight="bold")
    fig.text(
        0.945,
        0.758,
        "Zahl der freigegebenen Elektroden · Sollwert 24",
        ha="right",
        size=10.4,
        color=DIM,
    )
    labels = ("Auslöser", "Frage", "Zeichen 1", "Zeichen 2")
    xloc = (0.375, 0.54, 0.705, 0.87)
    for x0, k in zip(xloc, labels, strict=True):
        fig.text(x0, 0.686, k, ha="center", size=11, color=DIM)
    for i, (name, col) in enumerate(zip(KEYS, COLORS, strict=True)):
        y = 0.61 - 0.075 * i
        at, groups = sample[name]
        fig.text(0.048, y, LABELS[i], size=11, color=col, weight="bold")
        fig.text(
            xloc[0],
            y,
            f"{at:,} µs".replace(",", "."),
            size=11,
            ha="center",
            weight="bold",
            color=col,
        )
        for x0, (_, num) in zip(xloc[1:], groups, strict=True):
            for j in range(24):
                fig.add_artist(
                    plt.Rectangle(
                        (x0 - 0.059 + 0.0044 * j, y + 0.001),
                        0.0039,
                        0.021,
                        facecolor=col if j < num else GRAY,
                        edgecolor="none",
                        transform=fig.transFigure,
                    )
                )
            fig.text(x0 + 0.055, y, str(num), size=11, weight="bold", color=col)
    fig.text(0.048, 0.34, "Über alle 7.488 Folgen", weight="bold", size=13)
    for j, (key, mode, label) in enumerate(
        [
            ("identical", "lead22", "Impulse aller 675 Zellen wie in der Referenz"),
            ("triggered", "abort2", "Auslösung trotz abgebrochener Frage"),
        ]
    ):
        x0 = 0.048 + j * 0.473
        fig.text(x0, 0.276, label, size=11.2, weight="bold" if j == 0 else "normal")
        for i, k in enumerate(KEYS):
            y = 0.21 - 0.066 * i
            value = x["means"][k][mode][key]
            for part, col in [(1, GRAY), (value, COLORS[i])]:
                fig.add_artist(
                    plt.Rectangle(
                        (x0, y),
                        part * 0.343,
                        0.026,
                        facecolor=col,
                        edgecolor="none",
                        transform=fig.transFigure,
                    )
                )
            fig.text(
                x0 + 0.356,
                y,
                f"{round(value * 7488):,}".replace(",", "."),
                size=11,
                weight="bold",
                color=COLORS[i],
            )
    save(fig, "time-gate-confirmation")


if __name__ == "__main__":
    plot(
        read(ROOT / "time-gate-confirmation-estimates.json.gz"),
        first_example(records(ROOT / "time-gate-confirmation.jsonl.xz")),
    )
