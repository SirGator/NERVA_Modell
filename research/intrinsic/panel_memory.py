"""H176. Independent linear readout and optional update of the local counters."""
import numpy as np

from .audit import require
from .dendrite import G, K


LIMIT = 288
X, Z = 255, 1024

# CheckPanelLimit.teilsummen bounds every partial sum, including products that
# cancel in the final current. Evaluate this guard in unbounded Python integers.
require(G * LIMIT**3 * X**2 * Z < 2**63, "unsafe panel current bound")


def _bounded(a, shape, maximum):
    return (isinstance(a, np.ndarray) and a.shape == shape and a.dtype == np.int64
            and a.min() >= 0 and a.max() <= maximum)


def _check(d):
    require((type(d.n) is int or isinstance(d.n, np.integer)) and 0 <= int(d.n) <= LIMIT,
            "panel observation count")
    n = int(d.n)
    # Validate the marginals before multiplying anything from the checkpoint.
    require(_bounded(d.sx, (G,), n*X) and _bounded(d.sz, (K,), n*Z), "panel marginals")
    require(_bounded(d.sxz, (K, G), n*X*Z), "panel joint counts")
    a, b = Z*d.sx, X*d.sz[:, None]
    # Each observation satisfies (X-x)*(Z-z) >= 0, x*z <= Z*x and x*z <= X*z.
    require(np.all(d.sxz >= a+b-n*X*Z) and np.all(d.sxz <= a) and np.all(d.sxz <= b),
            "panel joint bounds")
    return n


def advance(d, x, z, learn):
    """Return the pre-update linear observation. At 288 samples only reads are valid."""
    require(isinstance(learn, (bool, np.bool_)) and _bounded(x, (G,), X) and _bounded(z, (K,), Z),
            "panel inputs")
    n = _check(d)
    require(not learn or n < LIMIT, "end of panel assay")
    c = n*d.sxz - np.outer(d.sz, d.sx)
    current = c @ (n*x - d.sx)
    obs = dict(n=n, excitation=z.tolist(), current=current.tolist())
    if learn:
        require(all(a.flags.writeable for a in (d.sx, d.sz, d.sxz)), "read-only panel counters")
        # Form all increments before writing, including when inputs view the old counters.
        sx, sz, xz = d.sx+x, d.sz+z, np.outer(z, x)
        d.sxz += xz
        d.sx[:] = sx
        d.sz[:] = sz
        d.n = n+1
    return obs
