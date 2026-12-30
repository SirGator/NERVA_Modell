"""Reproduce the Rust layout generator's permutations for independent archive checks."""

from .organization import splitmix


class Draw:
    def __init__(self, seed):
        self.state = seed

    def shuffle(self, values):
        for i in reversed(range(1, len(values))):
            self.state += 0x9E3779B97F4A7C15
            j = (splitmix(self.state) * (i + 1)) >> 64
            values[i], values[j] = values[j], values[i]
