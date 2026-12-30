"""Reconstruct the timing tissue from the seed and retinal spikes alone."""

import numpy as np

from sensory_organization.audit_draw import Draw


def shuffled(rng, n, first=0):
    a = list(range(first, n))
    rng.shuffle(a)
    return np.array(a)


def connections(seed, cfg):
    """IDs 0..127 represent raw signals and 128..511 the recruited population."""
    n = 384
    inputs = np.empty((n, 16), dtype=np.int32)
    drive = Draw(seed ^ 0x79A49CE3)
    for targets in shuffled(drive, n).reshape(3, 128):
        order = shuffled(drive, 128)
        shifts = shuffled(drive, 128)[:8]
        inputs[targets, :8] = order[(np.arange(128)[:, None] + shifts) % 128]
    groups, hops = {
        "mixed": (1, [0] * 8),
        "clusters": (2, [0, 0, 0, 1] * 2),
        "layers": (4, [-1, 0, -1, 1] * 2),
    }[cfg["shape"]]
    parts = cfg["parts"]
    width = n // parts
    local = width // groups
    rng = Draw(seed ^ 0x138CAC57)
    order = np.array([p * width + shuffled(rng, width) for p in range(parts)])
    for p, dst in enumerate(order):
        shifts = shuffled(rng, local, 1)
        for k, hop in enumerate(hops):
            idx = np.arange(width)
            if k >= 8 - cfg["bridges"]:
                src = order[(p + (-1) ** k) % parts, (idx + k) % width]
            else:
                start = (idx // local + hop) % groups * local
                skip = hops[:k].count(hop)
                src = dst[start + (idx + shifts[skip]) % local]
            inputs[dst, 8 + k] = 128 + src
    return inputs


def strengthen(weights, delta, rate):
    """Full-strength interval of PairStdp, before the final 1/16 taper."""
    ix = np.nonzero((delta >= 0) & (delta < 600) & (weights < 1))
    steps = delta[ix]
    if np.any(steps > 562):
        raise ValueError("unexpected pairing in the taper")
    strength = np.float32(rate) * np.exp((-steps / 1200).astype(np.float32).astype(float)).astype(
        np.float32
    )
    old = weights[ix]
    room = np.float32(1.0) - old
    weights[ix] = old - room * np.expm1(-(strength / room).astype(float)).astype(np.float32)
    return int(np.count_nonzero(old != weights[ix]))


class Tissue:
    def __init__(self, seed, config):
        c = config["clock"]["onset"]
        self.paths = connections(seed, c)
        self.w = np.empty(self.paths.shape, dtype=np.float32)
        self.w[:, :8] = c["drive"]
        self.w[:, 8:] = c["recurrent"]
        self.inhibitory = "suppression" in c and not c.get("paired_relay")
        # PairStdp accepts only excitatory sources. Marking a contact
        # plastic does not make an inhibitory sender eligible.
        self.learn = (c["learn_input"], c["learn_inner"] and not self.inhibitory)
        self.threshold = np.float32(c["threshold"])
        self.tau = np.float32(c["integration"])
        self.rate = np.float32(config["rate"])
        if config["depression"] or self.tau > 500:
            raise ValueError("replay expects short integration and no depression")

    def __call__(self, external, *, practice=False):
        # The 32 ms refractory period spans this whole sequence. Each
        # destination can therefore update once, after receiving its inputs.
        emitted = {}
        signals = {t: int(b) for t, b in external.items() if b}
        last = np.full(512, -64000, dtype=np.int32)
        ready = np.ones(384, dtype=bool)
        charged = np.zeros(384, dtype=np.int32)
        v = np.zeros(384, dtype=np.float32)
        counts = [0, 0]
        while signals:
            t = min(signals)
            sources = np.unpackbits(
                np.frombuffer(signals.pop(t).to_bytes(64, "little"), dtype=np.uint8),
                bitorder="little",
            )
            last[sources != 0] = t
            active = sources[self.paths]
            arrived = ready & active.any(axis=1)
            if not arrived.any():
                continue
            contributions = active * self.w
            if self.inhibitory:
                contributions[:, 8:] *= -1
            current = contributions.sum(axis=1, dtype=float).astype(np.float32)
            when = t + 20
            decay = np.exp(
                ((charged[arrived] - when).astype(np.float32) / self.tau).astype(float)
            ).astype(np.float32)
            v[arrived] = v[arrived] * decay + current[arrived]
            charged[arrived] = when
            fired = np.flatnonzero(arrived & (v >= self.threshold))
            if not len(fired):
                continue
            # All incoming delays here are exactly 20 µs. A second volley
            # sent before "when" will arrive after the spike, during its
            # refractory period. Keep the emission time for STDP separate.
            ready[fired] = False
            b = sum(1 << int(i) for i in fired)
            emitted[when] = b
            signals[when] = signals.get(when, 0) | (b << 128)
            if practice:
                delta = t - last[self.paths[fired]]
                for i, learn in enumerate(self.learn):
                    if learn:
                        cols = slice(8 * i, 8 * i + 8)
                        w = self.w[fired, cols]
                        counts[i] += strengthen(w, delta[:, cols], self.rate)
                        self.w[fired, cols] = w
        return emitted, counts

    def apply_probe(self, z):
        """Check the probe from the verified original weights before replaying test trials."""
        p = z["timing_probe"]
        method = p["plan"]
        if p["step"] != len(z["training"]) or len(p["weights"]) != 2:
            raise ValueError("unexpected time of timing intervention")
        changes = []
        for i, k in enumerate(("input", "inner")):
            initial = np.array(z["weights"][i + 3], dtype=np.float32).reshape(384, 8)
            expected = initial.copy()
            if method in ("rotate_" + k, "rotate_both"):
                step = (np.arange(384) * 3 + (z["seed"] % 7) + i) % 7 + 1
                indices = (np.arange(8) + step[:, None]) % 8
                expected = np.take_along_axis(initial, indices, axis=1)
            elif method in ("mean_" + k, "mean_both"):
                expected[:] = initial.mean(axis=1, keepdims=True, dtype=np.float64)
            elif method == "global":
                expected[:] = initial.mean(dtype=np.float64)
            elif method == "reset_" + k:
                expected[:] = z["timed_visual"]["clock"]["onset"][("drive", "recurrent")[i]]
            if not np.array_equal(expected.ravel(), p["weights"][i]):
                raise ValueError("different distribution of timing contacts")
            changes.append(int(np.count_nonzero(initial != expected)))
            self.w[:, 8 * i : 8 * (i + 1)] = expected
        if changes != p["changed"]:
            raise ValueError("unmatched number of altered weights")

    def verify(self, z):
        for i, k in enumerate(("afferent", "recurrent")):
            expected = np.array(z["weights"][i + 3], dtype=np.float32)
            difference = np.abs(expected - self.w[:, 8 * i : 8 * i + 8].ravel())
            if not (difference < 2e-7).all():
                raise ValueError(
                    ("timing contact mismatch", k, difference.max(), (difference >= 2e-7).sum())
                )
