"""Export only aggregate arithmetic and per-run paired denominators to Lean."""

import argparse
from pathlib import Path

from .analysis import analyze, check
from .study import HERE


def generate():
    data = analyze(HERE / "results")
    lines = [
        "import Research.ActionChoice",
        "",
        "/- Generated with ndm_choice.evidence from the validated LR-0086 histories.",
        "   The counts are inputs. Sampling and bootstrap intervals are not proved. -/",
        "open Research.ActionChoice",
        "",
    ]
    for series in (1, 2):
        sessions = {
            (r["seed"], r["family"], r["arm"]): r
            for r in data["sessions"]
            if r["series"] == series
        }
        keys = sorted((s, f) for s, f, a in sessions if a == "joint")
        check(len(keys) == 12, "balanced series")

        def expr(arm, metric, sessions=sessions, keys=keys):
            def term(record):
                if metric == "share":
                    check(record["issued"] > 0, "empty denominator")
                    return f"{record['blocked']}/{record['issued']}"
                return str(record[metric])

            return "(" + " + ".join(term(sessions[s, f, arm]) for s, f in keys) + ")"

        lines.extend(
            [
                f"-- Series {series}, 12 starts of 400 evaluated ticks each.",
                "example : "
                + " ∧ ".join(
                    f"360 ≤ {sessions[s, f, 'joint']['issued']}" for s, f in keys
                )
                + " := by decide",
                f"example : {expr('joint', 'retained')} = {expr('joint', 'acquired')} := by decide",
            ]
        )
        for arm in ("adapt", "frozen", "random"):
            lines.extend(
                [
                    f"-- joint versus {arm}",
                    f"example : {expr('joint', 'blocked')} + 12 * 12 ≤ {expr(arm, 'blocked')} := by decide",
                    f"example : ({expr('joint', 'share')} : ℚ) <",
                    f"    {expr(arm, 'share')} := by norm_num",
                ]
            )
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--generate", action="store_true")
    args = p.parse_args()
    text = generate()
    if args.generate:
        with args.file.open("x") as f:
            f.write(text)
    check(args.file.read_text() == text, "Lean inputs changed")
