"""Show paired counts within each network before pooling over the twelve starts."""

from matplotlib.colors import LinearSegmentedColormap

from .figures import DATA, DIM, GRAY, INK, RUST, TEAL, np, number, plt, save, title
from .trials import read


def plot(x):
    pairs = ("ab", "de", "kn", "lp", "oq", "ts", "vz")
    seeds = [str(n) for n in range(31480, 31492)]
    matrix = np.array([[x["difference"][s][k] for s in seeds] for k in pairs])
    if set(x["difference"]) != set(seeds):
        raise ValueError("unexpected starts")
    for pair, row in zip(pairs, matrix, strict=True):
        t = x["totals"][pair]
        if sum(row) != t["old1"]["joint"] - t["old96"]["joint"]:
            raise ValueError("inconsistent totals")

    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Welche Übungsfolge erhält beide Regeln?",
        "Dieselben zwölf Starts für alle sieben Fragepaare · 36 Fälle je Feld · beide Zuordnungen zusammen",
    )
    fig.text(
        0.048, 0.776, "Zusätzliche gemeinsame Erfolge beim Einzelwechsel", size=13, weight="bold"
    )
    fig.text(0.775, 0.776, "Mittlere Differenz", size=13, weight="bold")
    a = fig.add_axes((0.095, 0.229, 0.626, 0.457))
    limit = max(1, int(np.max(np.abs(matrix))))
    palette = LinearSegmentedColormap.from_list("paired", [RUST, "#f2f5f7", TEAL])
    a.imshow(matrix, cmap=palette, vmin=-limit, vmax=limit, aspect="auto")
    a.set_xticks(range(len(seeds)), [s[-2:] for s in seeds])
    a.set_yticks(range(len(pairs)), pairs)
    a.xaxis.tick_top()
    a.tick_params(pad=7)
    a.set_xticks(np.arange(-0.5, len(seeds), 1), minor=True)
    a.set_yticks(np.arange(-0.5, len(pairs), 1), minor=True)
    a.tick_params(which="minor", length=0)
    a.grid(which="minor", lw=2, color="white")
    for (i, j), v in np.ndenumerate(matrix):
        text = f"{v:+d}".replace("-", "−") if v else "0"
        a.text(
            j,
            i,
            text,
            ha="center",
            va="center",
            size=10.4,
            weight="bold" if v else "normal",
            color="white" if abs(v) > 0.62 * limit else INK if v else DIM,
        )
    b = fig.add_axes((0.775, 0.229, 0.177, 0.457))
    b.set_ylim(-0.5, len(pairs) - 0.5)
    b.invert_yaxis()
    b.set_yticks([])
    b.set_xticks([])
    gains = matrix.mean(axis=1) * 100 / 36
    bound = max(1, max(abs(gains)))
    b.set_xlim(min(0, min(gains)) - 0.46 * bound, max(0, max(gains)) + 0.46 * bound)
    b.axvline(0, color=GRAY, lw=1.6, zorder=0)
    for i, diff in enumerate(gains):
        color = TEAL if diff > 0 else RUST if diff < 0 else DIM
        b.barh(i, diff, height=0.46, color=color)
        b.text(
            diff + (0.055 if diff >= 0 else -0.055) * bound,
            i,
            number(diff, True) if diff else "0",
            ha="left" if diff >= 0 else "right",
            va="center",
            size=10.5,
            weight="bold",
            color=color,
        )
    fig.text(0.776, 0.706, "in Prozentpunkten", size=10.5, color=DIM)
    fig.text(0.095, 0.175, "Netzstart 31480 bis 31491", size=10.4, color=DIM)
    fig.text(0.047, 0.099, "●  Einzelwechsel vorne", size=11, color=TEAL)
    fig.text(0.275, 0.099, "●  Große Blöcke vorne", size=11, color=RUST)
    fig.text(0.494, 0.099, "0   Gleiche Anzahl gemeinsamer Erfolge", size=11, color=DIM)
    fig.text(
        0.047,
        0.035,
        "Ein gemeinsamer Erfolg verlangt die alte Regel vor dem Wechsel und beide Regeln nach 384 Übungen.",
        size=10.4,
        color=DIM,
    )
    save(fig, "question-forms")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/question-forms-estimates.json.gz"))
