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
RETINAS = (*LEVELS, "supported")


def layout(name):
    if name not in RETINAS:
        raise ValueError("Unbekannte Bildmessung.")
    return "paired" if name == "supported" else name


def configure(settings, name):
    key = layout(name)
    if key != "local":
        settings["spatial"] = key
    if name == "supported":
        settings["support"] = {
            "center": 0.925,
            "lateral": 0.01,
            "restore": True,
            "learn": False,
            "span": {"radius": 4, "inner": 1, "outer": 4},
        }
        settings["alignment"]["veto"] = 0.03
