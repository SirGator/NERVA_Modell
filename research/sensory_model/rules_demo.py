"""Run one native sensory learning rule and show the matched intervention during silence."""

from .visual_rules import RULES, SEEDS, base, capture, outcomes, specification

RULE_OPTIONS = {r.lower(): r for r in RULES} | {"three-accumulated": "ThreeAccumulated"}


def evaluate(
    binary, seed=SEEDS[0], *, architecture="hippocampal", rule="automatic", neuromodulation=False
):
    if not binary.is_file():
        raise ValueError(
            f"{binary} fehlt. In research zuerst python3 -B -S -m sensory_model.build --visual-placement ausführen."
        )
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("Startnummer außerhalb des gültigen Bereichs.")
    if (
        architecture not in base.PROFILE
        or type(neuromodulation) is not bool
        or rule not in RULE_OPTIONS
    ):
        raise ValueError("Unbekanntes Profil, Lernregel oder Neuromodulation.")
    spec = specification(architecture, neuromodulation, RULE_OPTIONS[rule])
    z = capture(binary, seed, spec)["response"]
    a = z["assay"]
    windows = []
    for kept, cleared in zip(a["kept"]["rest"], a["cleared"]["rest"], strict=True):
        windows.append(
            {
                "pause_ms": (kept["end"] - a["history"][-3]["end"]) // 1000,
                "updates_kept": kept["updates"],
                "updates_cleared": cleared["updates"],
                "spikes_kept": kept["input"] + len(kept["core"]) + len(kept["motor"]),
                "spikes_cleared": cleared["input"] + len(cleared["core"]) + len(cleared["motor"]),
            }
        )
    return {
        "seed": seed,
        "architecture": architecture,
        "requested_rule": rule,
        "active_rule": a["rule"],
        "neuromodulation": neuromodulation,
        "images": 48,
        "counts": outcomes(z),
        "pause": windows,
    }
