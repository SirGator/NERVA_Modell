"""Persisted settings for the optional RGB measurement and its associated motor thresholds."""

# Frozen on the 35 rotations in GLYPH_THRESHOLDS.md. Keep the executable
# path independent of analysis packages and external data files.
LEVELS = {
    "local": (0.235, 0.380),
    "single": (0.295, 0.440),
    "broad": (0.290, 0.435),
    "focal": (0.240, 0.385),
    "paired": (0.260, 0.405),
}
EDGES = ("edges", "dual-edges")
CONTRAST = ("contrast", "dual-contrast", *EDGES)
DUAL = ("dual", "dual-focused", "dual-contrast", "dual-edges")
FOCUSED = ("focused", "dual-focused", *CONTRAST)
RETINAS = (*LEVELS, "supported", "focused", "contrast", "edges", *DUAL)


def layout(name):
    if name not in RETINAS:
        raise ValueError("Unbekannte Bildmessung.")
    return name if name in LEVELS else "paired"


def configure(settings, name):
    key = layout(name)
    if key != "local":
        settings["spatial"] = key
    if name in DUAL:
        settings["secondary_local"] = True
    if name == "supported" or name in FOCUSED:
        settings["support"] = {
            "center": 0.925,
            "lateral": 0.01,
            "restore": True,
            "learn": False,
            "span": {"radius": 4, "inner": 1, "outer": 4},
        }
        settings["alignment"]["veto"] = 0.03
        if name in FOCUSED:
            settings["support"]["focus"] = "opposite"
            settings["alignment"]["veto"] = 0.015
        if name in CONTRAST:
            settings["support"]["contrast"] = {
                "level": 160 if name in EDGES else 180,
                "minimum": 7,
                "surround": 1.0,
                "motion": True,
                "veto": 1.2,
            }
            if name in EDGES:
                settings["support"]["contrast"]["edges"] = {
                    "faint": 24,
                    "open": True,
                    "weak": True,
                    "solid": True,
                }
