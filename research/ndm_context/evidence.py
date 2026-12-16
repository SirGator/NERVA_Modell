"""Generate kernel-checked count identities from the paired raster histories."""

import argparse
from pathlib import Path

from ndm_choice.analysis import check

from .analysis import PRIMARY, RESULTS, analyze


def generate():
    data = analyze(RESULTS)
    lines = [
        "-- Generated with ndm_context.evidence. Input counts are empirical.",
        "-- This checks integer arithmetic only, not the simulator or the sampling law.",
        "namespace Research.Conditioning.Measured",
        "",
    ]
    for series in (1, 2):
        sessions = {
            (r["seed"], r["family"], r["arm"]): r
            for r in data["sessions"]
            if r["series"] == series
        }
        pairs = sorted((s, f) for s, f, a in sessions if a == "joint")
        check(len(pairs) == 12, "unpaired")

        def expr(arm, metric, pairs=pairs, sessions=sessions):
            return (
                "("
                + " + ".join(str(sessions[s, f, arm][metric]) for s, f in pairs)
                + ")"
            )

        lines.append(
            f"-- Series {series}, twelve paired starts and 240 return ticks each"
        )
        lines.append(
            "example : "
            + " ∧ ".join(f"228 ≤ {sessions[s, f, 'joint']['issued']}" for s, f in pairs)
            + " := by decide"
        )
        for arm in PRIMARY:
            lines.append(f"-- joint versus {arm}")
            lines.append(
                f"example : {expr(arm, 'hits')} + 12 * 12 ≤ {expr('joint', 'hits')} := by decide"
            )
            for cue in ("hits_a", "hits_b"):
                lines.append(
                    f"example : {expr(arm, cue)} < {expr('joint', cue)} := by decide"
                )
        forks = [r for r in data["interventions"] if r["series"] == series]
        check(len(forks) == 144, "fork count")
        for k in ("intact_hit", "alternate_hit"):
            counts = [
                sum(x[k] for x in forks if x["seed"] == s and x["family"] == f)
                for s, f in pairs
            ]
            terms = " + ".join(map(str, counts))
            lines.append(f"def {k}{series} : Nat := {terms}")
        lines.append(
            f"example : intact_hit{series} = {expr('joint', 'switches')} := by decide"
        )
        lines.append(
            f"example : alternate_hit{series} < intact_hit{series} := by decide"
        )
        lines.append("")
    return "\n".join([*lines, "end Research.Conditioning.Measured", ""])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--generate", action="store_true")
    args = p.parse_args()
    text = generate()
    if args.generate:
        with args.file.open("x") as f:
            f.write(text)
    check(args.file.read_text() == text, "Lean counting fixture mismatch")
    print("Validated paired counts for Lean")
