"""Check a frozen test on a copy of the visual network, with the original weights."""

from dataclasses import asdict, dataclass
from math import isfinite
from struct import pack, unpack


def f32(value):
    return unpack("=f", pack("=f", value))[0]


@dataclass(frozen=True)
class Shift:
    gate: float = 0.0
    prediction: float = 0.0

    def __post_init__(self):
        try:
            if all(
                type(z) in (float, int) and isfinite(f32(z)) for z in (self.gate, self.prediction)
            ):
                return
        except (OverflowError, ValueError):
            pass
        raise ValueError("Für Schwellenänderungen endliche Zahlen angeben.")

    def levels(self, config):
        """Reproduce f32 rounding at every operation in graph.rs and regulator.rs."""
        center = f32(config["threshold"])
        span = f32(config["competition"]["span"])
        low, high = (f32(config["regulator"][k]) for k in ("low", "high"))
        gate, prediction = [], []
        for rank in range(8):
            offset = f32(f32(f32(span * rank) / 7) - f32(span / 2))
            limit = f32(low + f32(f32(f32(high - low) * rank) / 7))
            gate.append(f32(f32(center + offset) + f32(self.gate)))
            prediction.append(f32(limit + f32(self.prediction)))
        return gate * 4 + prediction * 4

    def apply(self, request):
        cfg = request["timed_visual"]
        if "regulator" not in cfg or "retrieval" in request:
            raise ValueError("Die Schwellenprobe braucht ein reguliertes Modell ohne --selective.")
        if min(self.levels(cfg)) <= 0:
            raise ValueError("Alle Schwellen müssen positiv bleiben.")
        request["threshold_probes"] = [asdict(self)]

    def check(self, record):
        (probe,) = record["threshold_probes"]
        if (
            probe["unchanged_contacts"] != record["contacts"]
            or probe["shift"] != {k: f32(v) for k, v in asdict(self).items()}
            or probe["levels"] != self.levels(record["timed_visual"])
            or (not self.gate and not self.prediction and probe["tests"] != record["tests"])
        ):
            raise ValueError("Unerwartete Änderung auf der Messkopie.")
        return probe
