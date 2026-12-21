"""Explore once after a repeated unsuccessful motor proposal."""

from dataclasses import dataclass


@dataclass
class MissRecovery:
    threshold: int = 4
    last_key: str | None = None
    misses: int = 0
    spent: bool = False

    def choose(self, proposed):
        if not self.spent and proposed == self.last_key and self.misses >= self.threshold:
            self.spent = True
            return "b" if proposed == "a" else "a"
        return proposed

    def observe(self, action, observed_effect):
        if action not in ("a", "b") or observed_effect:
            self.last_key = None
            self.misses = 0
            if observed_effect and action in ("a", "b"):
                self.spent = False
        elif action == self.last_key:
            self.misses = min(self.threshold, self.misses + 1)
        else:
            self.last_key = action
            self.misses = 1
