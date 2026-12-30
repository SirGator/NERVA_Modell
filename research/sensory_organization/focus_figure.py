"""Plot measured pixel losses for an aligned sign and the same sign across the boundary."""

from itertools import product

from matplotlib.patches import Rectangle

from sensory_model.cohort import records
from sensory_model.field_focus import ALL, MODES, MOVEMENT, SHIFTS
from sensory_model.glyph_inputs import VIEWS, inputs
from sensory_model.spatial import signed

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, plt, save, title

VIEW = "bold"
LETTER = "z"


def example(archive):
    out = {}
    for row in records(archive):
        meta = row["description"]
        name = meta["name"]
        if VIEWS[meta["seed"]] != VIEW or name not in ("matched", "off"):
            continue
        tests = row["records"][0]["response"]["tests"][:-2]
        for (case, k), trial in zip(product(MODES, ALL), tests, strict=True):
            if k == LETTER and case in ("near", "margin"):
                out[case, name] = set(trial["supported"])
    return out


def plot(x):
    fig = plt.figure(figsize=(12, 6.7))
    title(
        fig,
        "Der gelernte Rand hält Störpixel und echte Zeichenanteile zurück",
        "Fettes z · gleiche Cursorbewegung · gemessene Pixel nach beiden Nachbarschichten · die Linie markiert den linken Rand",
    )
    for col, mode in enumerate(("near", "margin")):
        x0 = 0.045 + col * 0.473
        target = {p + MOVEMENT + SHIFTS.get(mode, 0) for p in signed(inputs()[VIEW][LETTER])}
        base = x[mode, "off"]
        fig.text(
            x0,
            0.773,
            "Acht helle Nachbarpixel" if not col else "Zeichen vier Pixel weiter links",
            size=13.4,
            weight="bold",
        )
        for j, k in enumerate(("off", "matched")):
            ax = fig.add_axes((x0 + 0.22 * j, 0.31, 0.201, 0.42))
            active = x[mode, k]
            ax.set_aspect("equal")
            ax.set(xlim=(-6.5, 11.5), ylim=(16.5, -1.5))
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_facecolor("#f3f7f9")
            ax.axvline(-0.5, ls="--", lw=1.5, color=DIM)
            for i in sorted(base | target | active):
                y, b = divmod(i - 1, 1280)
                c = INK if i in active & target else RUST if i not in target else TEAL
                ax.add_patch(
                    Rectangle(
                        (b - 382 - 0.42, y - 263 - 0.42),
                        0.84,
                        0.84,
                        facecolor=c if i in active else "none",
                        edgecolor=c,
                        lw=1,
                    )
                )
            note = "Ohne Hemmung" if not j else "Lokal gehemmt"
            ax.set_xlabel(note, size=11.2, labelpad=9, weight="bold")
        note = (
            f"{len(base - target)} zusätzliche Pixel verschwinden."
            if not col
            else f"{len(target - x[mode, 'matched'])} echte Pixel des Zeichens fehlen."
        )
        fig.text(x0, 0.179, note, weight="bold", size=12.4, color=RUST if not col else TEAL)
    fig.add_artist(plt.Line2D([0.497] * 2, [0.164, 0.796], color=GRAY, lw=1.1))
    for pos, mark, color, note in [
        (0.045, "■", INK, "Zeichen"),
        (0.255, "■", RUST, "Störpixel"),
        (0.487, "□", RUST, "Störpixel entfernt"),
        (0.741, "□", TEAL, "Zeichenpixel fehlt"),
    ]:
        fig.text(pos, 0.073, mark, color=color, size=15)
        fig.text(pos + 0.023, 0.075, note, size=11, color=DIM)
    save(fig, "focus")


if __name__ == "__main__":
    plot(example(DATA.parent.parent / "sensory_model/results/field-focus.jsonl.xz"))
