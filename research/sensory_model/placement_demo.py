"""Run one native VM start on the same recorded inputs as the registered comparison."""

from .visual_placement import SIGNS, VIEWS, capture, designs, outcomes


def evaluate(binary, seed, *, architecture="both", view="bold", letter="i"):
    if not binary.is_file():
        raise ValueError(
            f"{binary} fehlt. In research zuerst python3 -B -S -m sensory_model.build --visual-placement ausführen."
        )
    plans = designs()
    if architecture not in ("both", *plans) or view not in VIEWS or letter not in tuple(SIGNS):
        raise ValueError("Unbekanntes Profil, Zeichen oder Ansicht.")
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("Startnummer außerhalb des gültigen Bereichs.")
    index = VIEWS.index(view) * len(SIGNS) + SIGNS.index(letter)
    profiles = {}
    for name, spec in plans.items():
        if architecture not in (name, "both"):
            continue
        z = capture(binary, seed, spec)["response"]
        counts = outcomes(z)
        sample = {}
        for arm in ("learned", "frozen"):
            sample[arm] = {}
            for plan, record in z[arm]["plans"].items():
                trial = record["trials"][index]
                sample[arm][plan] = {
                    "changed_contacts": record["report"]["changed"],
                    "core_spikes": len(trial["core"]),
                    "motor_spikes": len(trial["motor"]),
                    "keys": trial["keys"],
                }
        profiles[name] = {"counts": counts, "sample": sample}
    return {
        "seed": seed,
        "images": 48,
        "sample_view": view,
        "sample_letter": letter,
        "profiles": profiles,
    }
