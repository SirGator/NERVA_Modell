"""Persist the timing circuit and construct its unlabelled input trains without NumPy."""

import random
from dataclasses import asdict, dataclass, fields

PARTS = (1, 2, 3, 4, 6, 8, 16)
SHAPES = ("mixed", "layers", "clusters")
LEARNING = ("both", "input", "inner", "fixed")
GAINS = (0.10, 0.12, 0.13)
EXPOSURES = ("split", "together", "silent")


@dataclass(frozen=True)
class TimingTissue:
    parts: int
    bridges: int | None = None
    shape: str = "mixed"
    learning: str = "both"
    gain: float = 0.10

    def __post_init__(self):
        if self.bridges is None:
            object.__setattr__(self, "bridges", 0 if self.parts == 1 else 2)
        if (
            type(self.parts) is not int
            or self.parts not in PARTS
            or type(self.bridges) is not int
            or self.bridges not in range(5)
            or (self.parts == 1 and self.bridges != 0)
            or self.shape not in SHAPES
            or self.learning not in LEARNING
            or type(self.gain) is not float
            or self.gain not in GAINS
        ):
            raise ValueError("Ungültige Aufteilung, Lernregel oder Hemmung der Zeitregion.")

    @classmethod
    def read(cls, obj):
        if (
            not isinstance(obj, dict)
            or set(obj) != {f.name for f in fields(cls)}
            or obj["bridges"] is None
        ):
            raise ValueError("Unvollständige Angaben zur Zeitregion.")
        return cls(**obj)

    def manifest(self):
        return {"timing_tissue": asdict(self)}

    def onset(self):
        return {
            "parts": self.parts,
            "bridges": self.bridges,
            "shape": self.shape,
            "drive": 0.82,
            "threshold": 1.08,
            "recurrent": 0.04,
            "integration": 400.0,
            "paired_relay": True,
            "learn_input": self.learning in ("both", "input"),
            "learn_inner": self.learning in ("both", "inner"),
            "suppression": {"strength": self.gain, "delay": 900},
        }


def exposure(seed, index, mode):
    """Matched flashes without a movement or other instruction."""
    if mode == "silent":
        cue, frames = [], []
    else:
        field = random.Random(f"flash/{seed}/{index}").sample(range(128), 20)
        if mode == "split":
            cue = sorted(field[:10])
            frames = [{"at": 180, "cue": sorted(field[10:])}]
        elif mode == "together":
            cue, frames = sorted(field), []
        else:
            raise ValueError("Unbekannte zeitliche Verteilung der Lichtreize.")
    return {"cue": cue, "frames": frames, "effect": None, "frozen": False}
