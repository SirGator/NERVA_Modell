"""A bounded actuator-side exploration policy driven by native observations."""

from dataclasses import dataclass


@dataclass
class Recovery:
    """Try one other key after four failures of a previously effective key."""

    effective: str | None = None
    misses: int = 0

    def choose(self, proposed):
        if proposed == self.effective and self.misses >= 4:
            self.effective = None
            self.misses = 0
            return "b" if proposed == "a" else "a"
        return proposed

    def observe(self, action, observed_effect):
        if action in ("a", "b") and observed_effect:
            self.effective = action
            self.misses = 0
        elif action == self.effective:
            self.misses += 1
        else:
            self.misses = 0
