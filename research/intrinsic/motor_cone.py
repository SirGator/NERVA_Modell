"""Possible origins of a new core perturbation within a fixed motor deadline.

This offline count concerns only recurrent propagation through H100. It
does not measure firing, relevance, learned representations, pre-existing
memory or how widely a single sensory channel can fan out.
"""
import json

from .hundred import SIZES


def sources(n):
    # Same integer division and excitatory projection as motor_sources in Rust.
    return {((2*j+1)*(n//128))//5*5+1+key for j in range(64) for key in (0, 1)}


def origins(n, ticks):
    if n not in SIZES or ticks not in range(1, 25):
        raise ValueError("use a studied size and 1 to 24 time bins")
    # Motor reads current spikes. The first core impulse in the first
    # tick can take at most ticks-1 recurrent edges before the deadline.
    step = n//8+17
    radius = ticks-1
    offsets = {a+b*step for a in range(-radius, radius+1)
               for b in range(-radius+abs(a), radius-abs(a)+1)}
    return {(i+delta) % n for i in sources(n) for delta in offsets}


def count():
    return [dict(n=n, motor_inputs=len(sources(n)), one_window=len(origins(n, 4)),
                 six_windows=len(origins(n, 24))) for n in SIZES]


if __name__ == "__main__":
    print(json.dumps(count(), indent=2))
