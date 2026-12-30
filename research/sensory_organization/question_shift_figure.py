"""Show what survives the opposed-history check across the two threshold axes."""

from matplotlib.colors import LinearSegmentedColormap

from .figures import DATA, DIM, INK, TEAL, np, plt, save, title
from .trials import read


def plot(x):
    means = x["means"]
    if len(x["starts"]) != 3 or means["target-288"]["correct"]["eligible"] != 108:
        raise ValueError("unexpected exploratory threshold study")
    fig = plt.figure(figsize=(12, 6.6))
    title(
        fig,
        "Wann verrät die Antwort noch die erste Übung?",
        "Große Zielgrenze · drei Starts · Rückkehr nach 192 weiteren Übungen · 108 Fälle je Einstellung",
    )
    gates = (0, 40, 50, 60, 70)
    predictions = (0, 55, 65, 75, 85)
    palette = LinearSegmentedColormap.from_list("net", ["#f0f5f7", "#87cebf", TEAL])
    for offset, metric, heading in (
        (0.0, "simple", "Eine Vorgeschichte"),
        (0.47, "returned", "Beide Vorgeschichten"),
    ):
        matrix = np.array(
            [[means[f"target-g{g}p{p}"]["correct"][metric] for p in predictions] for g in gates]
        )
        fig.text(0.115 + offset, 0.757, heading, size=13, weight="bold")
        a = fig.add_axes((0.115 + offset, 0.245, 0.35, 0.47))
        a.imshow(matrix, vmin=0, vmax=36, cmap=palette, aspect="auto")

        def labels(values):
            return [f"+0,{x}" if x else "0" for x in values]

        a.set_xticks(range(len(predictions)), labels(predictions))
        a.set_yticks(range(len(gates)), labels(gates))
        a.tick_params(pad=7)
        a.set_xticks(np.arange(-0.5, len(predictions), 1), minor=True)
        a.set_yticks(np.arange(-0.5, len(gates), 1), minor=True)
        a.tick_params(which="minor", length=0)
        a.grid(which="minor", lw=2, color="white")
        a.set_xlabel("Änderung der Vorhersageschwellen", labelpad=9, color=DIM)
        a.set_ylabel("Änderung der Auswahlschwellen", labelpad=8, color=DIM)
        for (i, j), v in np.ndenumerate(matrix):
            a.text(
                j,
                i,
                str(v),
                ha="center",
                va="center",
                weight="bold" if v else "normal",
                color="white" if v >= 27 else INK if v else DIM,
                size=12,
            )
    fig.text(
        0.047,
        0.079,
        "Rechts müssen zwei Netze nach identischen späteren Übungen wieder ihre jeweils eigene alte Regel zeigen.",
        color=DIM,
        size=10.6,
    )
    fig.text(
        0.047,
        0.035,
        "Die Messkopien enthalten alle 20.192 Verbindungsgewichte des jeweiligen Originals.",
        color=DIM,
        size=10.6,
    )
    save(fig, "question-shift")


if __name__ == "__main__":
    plot(read(DATA.parent.parent / "sensory_model/results/question-shift-estimates.json.gz"))
