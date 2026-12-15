"""Evaluate allocation proposals externally. Only integer counts enter construction."""

from pathlib import Path

from selectivity.tables import write

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


def designs():
    for h in (96, 128, 192):
        factors = {}
        for alpha in (0.0, 0.5, 1.0, 1.5):

            def residual(t, h=h, alpha=alpha):
                return abs(t - 32 * ((h - t) / 64) ** alpha)

            winner = min(range(1, h), key=residual)
            factors.setdefault(winner, []).append(str(alpha))
        for t in sorted({16, 32, 48, 64, h // 2, *factors}):
            yield {
                "n": 128 + h,
                "budget": h,
                "integration": h - t,
                "relay": t,
                "exponent": "|".join(factors.get(t, [])) or "control",
                "role": {96: "anchor", 128: "middle", 192: "large"}[h],
            }


if __name__ == "__main__":
    write(RESULTS / "predictions.csv", list(designs()))
