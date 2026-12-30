"""Plot actuator events from a single held-out input and a refractory intervention."""

from .audit_return import outputs, wiring
from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(rows):
    ports, _ = wiring(30200)

    def cases(key):
        x = next(
            t for t in rows if t["description"]["name"] == key and t["description"]["seed"] == 30200
        )
        return x["records"][0]["response"]["forecast"]["batches"][0]["tests"][16:408:24]

    base = cases("0-0-32000")
    quick = cases("0-0-1200")
    fig = plt.figure(figsize=(12, 7.2))
    title(
        fig,
        "Die zweite Bewegung folgt erst der Vorhersage, dann dem Reiz",
        "Ein Test auf neuen Bildern  ·  Start 30200, i und c in der Ansicht joint  ·  Zeiten ab Bildbeginn in Millisekunden",
    )

    def segment(left, bottom, height, span, captions, limits):
        ax = fig.add_axes((left, bottom, span, height))
        ax.set_xlim(0, limits)
        ax.set_ylim(-0.45, len(captions) - 0.55)
        ax.set_yticks(range(len(captions)), list(reversed(captions)))
        ax.set_xticks(range(0, limits + 1, 2))
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRAY, lw=0.8)
        return ax

    def line(ax, y, q, at):
        first = next(t for c, t in q["before"] if c in ports)
        ax.axhline(y, color=GRAY, lw=0.85)
        ax.scatter(first / 1000, y, s=60, c=INK, zorder=3, marker="s")
        if at:
            ax.plot([at / 1000] * 2, [y - 0.21, y + 0.21], color=DIM, lw=2.2)
        for t, idx in outputs(q, ports):
            ax.scatter(
                t / 1000, y, s=75, marker="D" if idx else "o", c=RUST if idx else TEAL, zorder=4
            )

    fig.text(
        0.045,
        0.788,
        "Gleicher Beginn bei fünf unterschiedlichen Rückmeldungen",
        size=13,
        weight="bold",
    )
    a = segment(
        0.277,
        0.439,
        0.295,
        0.67,
        [
            "Keine Rückmeldung",
            "Erwartet bei 5,2 ms",
            "Vertauscht bei 5,2 ms",
            "Erwartet bei 7 ms",
            "Vertauscht bei 7 ms",
        ],
        10,
    )
    for i, (j, t) in enumerate([(0, None), (1, 5200), (2, 5200), (4, 7000), (3, 7000)]):
        line(a, 4 - i, base[j], t)
    fig.text(
        0.045,
        0.328,
        "Erwartete Rückmeldung bei 12 ms mit zwei Sperrzeiten am selben Auslöser",
        size=13,
        weight="bold",
    )
    b = segment(0.277, 0.157, 0.125, 0.67, ["Sperrzeit 32 ms", "Sperrzeit 1,2 ms"], 16)
    for i, trials in enumerate([base, quick]):
        line(b, 1 - i, trials[5], 12000)
    for at, c, marker, text in [
        (0.05, INK, "s", "Erste Bewegung"),
        (0.275, TEAL, "o", "Erwartete Antwort"),
        (0.534, RUST, "D", "Andere Antwort"),
        (0.762, DIM, "|", "Rückmeldung"),
    ]:
        b.scatter(
            at,
            0.059,
            c=c,
            marker=marker,
            s=72 if marker != "|" else 160,
            transform=fig.transFigure,
            clip_on=False,
        )
        fig.text(at + 0.017, 0.05, text, size=11, color=c)
    save(fig, "return")


if __name__ == "__main__":
    plot(read(DATA / "refractory.json.gz"))
