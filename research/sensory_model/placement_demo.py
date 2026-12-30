"""Run one native VM start on the same recorded inputs as the registered comparison."""

from .visual_placement import SIGNS, VIEWS, capture, designs, outcomes


def evaluate(
    binary,
    seed,
    *,
    architecture="both",
    view="bold",
    letter="i",
    reset_release=False,
    transfer_cells=False,
):
    if not binary.is_file():
        raise ValueError(
            f"{binary} fehlt. In research zuerst python3 -B -S -m sensory_model.build --visual-placement ausführen."
        )
    plans = designs()
    if reset_release or transfer_cells:
        from . import visual_release

        plans = visual_release.designs()
    if transfer_cells:
        from . import visual_cell

        plans = visual_cell.designs()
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
        if transfer_cells:
            cells, original, fresh = visual_cell.split(z)
            profiles[name]["cell_transfer"] = visual_cell.outcomes(cells, original, fresh)
            profiles[name]["cell_sample"] = transfer_sample(cells, index)
        if reset_release or transfer_cells:
            original, fresh = visual_release.split(z)
            profiles[name]["release"] = visual_release.outcomes(original, fresh)
            profiles[name]["fresh_sample"] = {
                k: {
                    "changed_states": p["report"]["changed"],
                    "core_spikes": len(p["trials"][index]["core"]),
                    "motor_spikes": len(p["trials"][index]["motor"]),
                    "keys": p["trials"][index]["keys"],
                }
                for k, p in fresh.items()
            }
    return {
        "seed": seed,
        "images": 48,
        "sample_view": view,
        "sample_letter": letter,
        "profiles": profiles,
    }


def transfer_sample(cells, index):
    """Distinguish matching both controls from reproducing a previously distinct donor."""

    def label(a, b, y):
        x, z, v = map(sorted, (a, b, y))
        if x == z:
            return "shared" if v == x else "new"
        if v == z:
            return "donor"
        return "recipient" if v == x else "other"

    sample = {}
    for pool, group in cells.items():
        for recipient, source in (("frozen", "reset"), ("reset", "frozen")):
            before = group[recipient]["aligned"]["trials"][index]
            donor = group[source]["aligned"]["trials"][index]
            sample[pool + "_" + recipient] = {
                part: {
                    field: label(before[field], donor[field], record["trials"][index][field])
                    for field in ("core", "motor", "keys")
                }
                for part, record in group[recipient].items()
                if part != "aligned"
            }
    return sample
