"""Show both learning orders on the native visual model, including each part's activity."""

from . import visual_hemispheres as study
from .rules_demo import RULE_OPTIONS


def layout(*, native=False, hemispheres=None, sizes=None, bridges=None, layers=None, clusters=None):
    if type(native) is not bool or sum((native, hemispheres is not None, sizes is not None)) > 1:
        raise ValueError("Nur eine Art der Aufteilung wählen.")
    if native:
        if any(v is not None for v in (bridges, layers, clusters)):
            raise ValueError("Die räumliche Referenz hat keine Teilungsoptionen.")
        return None
    if layers is not None and clusters is not None:
        raise ValueError("Entweder Schichten oder Gruppen wählen.")
    tissue = "Mixed"
    if layers is not None:
        tissue = {"Layers": layers}
    if clusters is not None:
        tissue = {"Clusters": clusters}
    if sizes is not None:
        if not isinstance(sizes, (tuple, list)):
            raise ValueError("Eine Folge positiver Größen angeben.")
        sizes = list(sizes)
        hemispheres = len(sizes)
    if hemispheres is None:
        hemispheres = 4
    if bridges is None:
        bridges = int(hemispheres != 1)
    return study.recipe(hemispheres, bridges, tissue, sizes)


def activity(z):
    """Count outgoing changes and probe spikes by source hemisphere, separately by order."""
    a = z["interference"]
    owner = {cell: i for i, part in enumerate(a["parts"]) for cell in part}
    result = {}
    for order in study.ORDERS:
        panels = a[order]
        parts = [
            {"cells": len(group), "spikes": {}, "local_changed": 0, "bridge_changed": 0}
            for group in a["parts"]
        ]
        for arm in study.HISTORIES:
            counts = [0] * len(parts)
            for image in panels[arm]["trials"][:-1]:
                for cell, _ in image["core"]:
                    counts[owner[cell]] += 1
            for part, count in zip(parts, counts, strict=True):
                part["spikes"][arm] = count
        weights = panels["both"]["weights"]
        for i, src, dst, *_ in z["graph"]["edges"]:
            if src in owner and dst in owner and weights[i] != z["initial"][i]:
                key = "local_changed" if owner[src] == owner[dst] else "bridge_changed"
                parts[owner[src]][key] += 1
        result[order] = parts
    return result


def evaluate(
    binary,
    seed=study.SEEDS[0],
    *,
    architecture="cortical",
    rule="pair",
    neuromodulation=False,
    **options,
):
    if not binary.is_file():
        raise ValueError(
            f"{binary} fehlt. In research zuerst python3 -B -S -m sensory_model.build --visual-placement ausführen."
        )
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("Startnummer außerhalb des gültigen Bereichs.")
    if architecture not in study.base.PROFILE:
        raise ValueError("Unbekanntes Architekturprofil.")
    if rule not in RULE_OPTIONS or type(neuromodulation) is not bool:
        raise ValueError("Unbekannte Lernregel oder Neuromodulation.")
    plan = layout(**options)
    spec = study.specification(architecture, plan) | {
        "rule": RULE_OPTIONS[rule],
        "neuromodulation": neuromodulation,
    }
    z = study.capture(binary, seed, spec)["response"]
    return {
        "seed": seed,
        "architecture": architecture,
        "rule": z["rule"],
        "neuromodulation": z["config"]["neuromodulation"],
        "layout": plan,
        "blocks": {"a": study.base.SIGNS[:2], "b": study.base.SIGNS[2:4]},
        "images_per_phase": 12,
        "counts": study.outcomes(z),
        "parts": activity(z),
    }
