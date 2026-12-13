"""H188. A transient local consolidation term for the existing binary MM counters.

Only a delayed feature vector and the local cells' binary responses are observed.
Signed snapshots protect either direction. The confirmation gate is nonnegative.
"""
import numpy as np

from .audit import require
from .learning_lag import coefficient
from .panel_memory import G, K, LIMIT, X, advance

BOUND = LIMIT**2 * X
require(16*BOUND*G < 2**63, "readout bound")


def direction(d, x, z):
    """Sign of local centred coactivity. Both ends must actually be active."""
    require(d.n < LIMIT and x.shape == (G,) and z.shape == (K,)
            and x.dtype == z.dtype == np.int64 and 0 <= x.min() <= x.max() <= X
            and 0 <= z.min() <= z.max() <= 1, "invalid binary observation")
    local = (z > 0) & (d.sz < d.n)
    return np.outer(local, np.where(x > 0, np.sign(d.n*x-d.sx), 0))


class Trace:
    def __init__(self, shape=(K,G), *, single=False):
        self.pos = np.zeros(shape, np.int8)
        self.neg = np.zeros(shape, np.int8)
        self.q = np.zeros(shape, np.int8)
        self.saved = np.zeros(shape, np.int64)
        self.single = single

    def observe(self, old, impulse):
        """Read the previous trace before marking the current impulse."""
        require(old.shape == impulse.shape == self.q.shape and old.dtype == np.int64
                and np.all((-BOUND <= old) & (old <= BOUND))
                and np.isin(impulse, (-1,0,1)).all(), "local range")
        active = (impulse != 0) & (impulse == np.sign(old))
        prior = np.where(impulse > 0, self.pos, self.neg)
        confirm = active if self.single else active & (prior > 0)
        self.saved[confirm] = old[confirm]
        self.q[:] = np.clip(self.q + np.where(confirm, 2, -1), 0, 8)
        for pol, field in ((1,self.pos),(-1,self.neg)):
            field[:] = np.where(impulse == pol, 2, np.maximum(0,field-1))
        return confirm, prior

    def extra(self, quiet=0):
        """Read-only washout probe, with the original counters held fixed."""
        require(type(quiet) is int and quiet >= 0, "quiet steps")
        return np.maximum(0,self.q-min(8,quiet))*self.saved


def learn(d, x, z, variants):
    """One shared reference update. No readout, label or feedback enters this gate."""
    impulse = direction(d,x,z)
    old = coefficient(d)
    obs = advance(d,x,z,True)
    events = {name:trace.observe(old,impulse) for name,trace in variants.items()}
    return obs, events


def weights(d, trace=None, quiet=0):
    """Fixed point with denominator eight. The existing readout uses only the sign."""
    c = coefficient(d)
    require(np.all((-BOUND <= c) & (c <= BOUND)), "coefficient range")
    return 8*c if trace is None else 8*c+trace.extra(quiet)
