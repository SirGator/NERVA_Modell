"""Show measured signed pixels and exact matches for the four held-out border placements."""

from matplotlib.patches import Rectangle

from sensory_model.cohort import records
from sensory_model.field_contrast import MODES, PANEL, SIDES, scenes, shape
from sensory_model.spatial import signed

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title
from .trials import read


def plot(x, response):
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "An welcher Kante bleibt der Fleck sichtbar?",
        "Acht zusätzliche Pixel am Rand des ruhenden Cursorfelds · Kontrast 206 · zwei Bildmessungen je Zeichen",
    )
    ax = fig.add_axes((0.11, 0.302, 0.35, 0.427))
    fig.text(0.045, 0.775, "Vollständig erhaltene Bilder", size=13, weight="bold")
    ax.grid(axis="x", color=GRAY)
    ax.set_axisbelow(True)
    ax.set_yticks(range(4), ["Unten", "Rechts", "Oben", "Links"])
    ax.tick_params(pad=8)
    ax.set_xlim(0, 103)
    ax.set_xticks(range(0, 101, 25), [f"{i} %" for i in range(0, 101, 25)])
    for key, color, n, h, tag, pos in [
        ("desktop", TEAL, 63, 0.18, "Aufnahmen", 0.075),
        ("raster", INK, 96, -0.18, "Gerasterte Zeichen", 0.248),
    ]:
        scores = x["means"][key + "-selected"]
        for i, k in enumerate(reversed(SIDES)):
            a = scores[k]["passed"]
            ax.barh(i + h, 100 * a / n, 0.30, color=color)
            ax.text(
                100 * a / n - 2,
                i + h,
                f"{a} / {n}",
                va="center",
                ha="right",
                color="white",
                weight="bold",
                size=10,
            )
        fig.text(pos, 0.196, "■", color=color, size=14)
        fig.text(pos + 0.025, 0.196, tag, size=11)
    fig.text(0.53, 0.775, "Eingang und Ausgang beim a in base", size=13, weight="bold")
    example = PANEL.index(("raster", "base"))
    cursor, letters, _ = scenes(example)
    ref = {p - 1279 for p in signed(letters["a"])}
    extra = {p + 1 for p, _ in shape(cursor, "top")}
    index = MODES.index("top") * len(letters) + list(letters).index("a")
    out = set(response["tests"][index]["supported"])
    for j, (label, points) in enumerate([("Eingang", ref | extra), ("Ausgang", out)]):
        pos = 0.53 + 0.235 * j
        ax = fig.add_axes((pos, 0.295, 0.185, 0.425))
        ax.set_aspect("equal")
        ax.set_facecolor("#f1f5f8")
        for p in sorted(points):
            y, x_ = divmod(p - 1, 1280)
            ax.add_patch(Rectangle((x_, y), 0.945, 0.945, color=RUST if p in extra else INK, lw=0))
        ax.set_xlim(381.5, 392.5)
        ax.set_ylim(273.5, 258.5)
        ax.set_xticks([])
        ax.set_yticks([])
        fig.text(pos + 0.092, 0.244, label, size=11, weight="bold", ha="center")
    fig.text(0.53, 0.18, "■", color=RUST, size=14)
    fig.text(
        0.555, 0.18, f"{len(out & extra)} von 8 Zusatzpixeln bleiben aktiv", size=11, color=DIM
    )
    fig.text(
        0.045,
        0.095,
        "Alle 62 Fehler der gerasterten Bilder treten an der oberen Kante auf.",
        size=12.5,
        weight="bold",
        color=RUST,
    )
    fig.text(
        0.045,
        0.043,
        "Ein Erfolg verlangt das gesamte richtige Pixelfeld und beide vollständigen Elektrodenmuster.",
        size=11,
        color=DIM,
    )
    save(fig, "field-contrast")


if __name__ == "__main__":
    folder = DATA.parent.parent / "sensory_model/results"
    row = next(
        r
        for r in records(folder / "field-contrast.jsonl.xz")
        if r["description"]["name"] == "selected"
        and PANEL[r["description"]["seed"]] == ("raster", "base")
    )
    plot(read(folder / "field-contrast-estimates.json.gz"), row["records"][0]["response"])
