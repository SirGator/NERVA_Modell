"""Cross-check the archived visual circuit from electrode addresses, without Rust.

This calculation is specific to the fixed pulse times of the six- and 36-start
studies. It never uses the identity of a question, target position, or image.
"""

from collections import Counter
from functools import lru_cache
from math import exp

import numpy as np

from .audit_draw import Draw
from .visual_routes import routes


def attenuation(positions):
    # f32 coordinates and two fused multiply-add operations for squared distance.
    # Multiplication in float64 keeps both significands until the addition.
    d = positions[:, None] - positions[None, :]
    square = d[:, :, 2] ** 2
    for axis in (1, 0):
        x = d[:, :, axis].astype(float)
        square = (x * x + square).astype(np.float32)
    return np.exp((-np.sqrt(square) / np.float32(5)).astype(float)).astype(np.float32)


def amplitudes(weights, decay):
    # A contact transmits f32. The accumulator for simultaneous inputs is f64.
    return (np.asarray(weights, dtype=np.float32) * decay.astype(np.float32, copy=False)).astype(
        float
    )


@lru_cache(maxsize=2)
def wiring(seed, size=640, *, native=False):
    order = list(range(640))
    Draw(seed ^ 0x2A975B62).shuffle(order)
    dtype = np.float32 if native else float
    p = np.asarray([(i % 10, i // 10 % 8, i // 80) for i in order], dtype=dtype) * dtype(0.1)
    if size == 675:
        p = np.vstack([p, np.tile([0.45, 0.35, 0.35], (35, 1)).astype(dtype)])
    elif size != 640:
        raise ValueError("unrecognized selection graph")
    # Keep the separate continuous estimate for threshold scans.
    decay = (
        attenuation(p)
        if native
        else np.exp(-np.linalg.norm(p[:, None] - p[None, :], axis=-1) / 5.0)
    )
    rng = Draw(seed ^ 0x1030043A)
    field = list(range(128))
    paths = np.zeros((128, 32))
    for k in range(8):
        rng.shuffle(field)
        paths[field, np.arange(128) // 32 + k * 4] = 1
    return decay, paths


def unpack(result):
    rows = result["training"] + result["tests"]
    size = result.get("cells", 640)
    width = (size + 7) // 8
    # One row per trial. Wire order runs from the low to the high bit.
    data = {}
    for i, r in enumerate(rows):
        last = 0
        for t, bits in r["events"]:
            x = int(bits, 16)
            if (
                type(t) is not int
                or not last < t <= 64000
                or not 0 < x < 1 << size
                or format(x, "x") != bits
            ):
                raise ValueError("invalid native spike train")
            last = t
            if t not in data:
                data[t] = np.zeros((len(rows), width), dtype=np.uint8)
            data[t][i] = np.frombuffer(x.to_bytes(width, "little"), dtype=np.uint8)
    return {t: np.unpackbits(x, axis=1, bitorder="little", count=size) for t, x in data.items()}


def crossing(inputs, threshold, tau):
    """First crossing only. All candidates lie inside one refractory period."""
    if not inputs:
        return {}
    shape = np.broadcast_shapes(*(np.shape(x) for x in inputs.values()), np.shape(threshold))
    last = np.zeros(shape, dtype=np.int32)
    fired = np.zeros(shape, dtype=bool)
    level = np.zeros(shape, dtype=np.float32)
    limit = np.asarray(threshold, dtype=np.float32)
    responses = {}
    for t, current in sorted(inputs.items()):
        # A timestamp from another cell or trial must not round this membrane.
        arrived = np.broadcast_to(current != 0, shape)
        factor = np.exp(((last - t).astype(np.float32) / np.float32(tau)).astype(float)).astype(
            np.float32
        )
        factor[~arrived] = 1
        level = level * factor + np.asarray(current, dtype=np.float32)
        active = (level >= limit) & ~fired
        fired |= active
        responses[t] = active
        last[arrived] = t
    return responses


def update(w, pre, post, rate, dt):
    # For 0, 100 and 200 us the 600 us STDP window is flat. The soft
    # upper bound reduces the realized potentiation by a small amount.
    i, j = np.flatnonzero(pre), np.flatnonzero(post)
    if rate == 0 or not i.size or not j.size:
        return 0
    idx = np.ix_(i, j)
    room = 1 - w[idx]
    w[idx] -= room * np.expm1(-rate * exp(-dt / 1200) / room)
    return len(i) * len(j)


def route(settings, decay, eyes, burst, demo, support, feedback=None, *, gate_shift=0):
    times = settings["paths"]
    if times != [2400, 3600]:
        raise ValueError("visual replay requires the two original path times")
    timing = settings["timing"]
    i, j = np.indices((32, 32))
    p = {"paired": j // 16, "mixed": (i + j) % 2, "cross": 1 - j // 16, "short": 1, "long": 0}[
        timing
    ]
    pulses = {}
    for side, offset in enumerate(times):
        contacts = amplitudes(settings["presence"] / 32, decay[160:192, 192:224]) * (
            np.asarray(p) == side
        )
        for t, x in burst.items():
            at = t + 7250 - offset
            pulses[at] = pulses.get(at, 0.0) + x @ contacts
    if demo.any():
        pulses[7401] = pulses.get(7401, 0.0) + demo @ amplitudes(
            settings["support"] / 8, decay[128:160, 192:224]
        )
    for t in eyes:
        pulses[t + 7300] = pulses.get(t + 7300, 0.0) + support[t]
    for t, x in (feedback or {}).items():
        pulses[t] = pulses.get(t, 0.0) + x
    threshold = np.float32(settings["threshold"])
    if c := settings.get("competition"):
        span = np.float32(c["span"])
        offset = span * np.arange(8, dtype=np.float32) / 7 - np.float32(0.5) * span
        threshold = threshold + np.tile(offset, 4)
    return crossing(pulses, threshold + np.float32(gate_shift), settings["integration"])


def relay(settings, decay, eyes, gates):
    out = {}
    for side, offset in enumerate(settings["paths"]):
        start = 224 + 128 * side
        dst = slice(start, start + 128)
        src = np.arange(16) + side * 16
        keys = np.full(16, settings["drive"] / 16)
        if c := settings.get("competition"):
            keys[:8] = settings["drive"] / 8
            keys[8:] = -c["inhibition"] / 8
            if c["opposite"]:
                src[8:] ^= 16
        image = amplitudes(settings["image"], np.diag(decay[:128, dst]))
        drive = amplitudes(keys[:, None], decay[192 + src, dst])
        arrivals = {t + 7700 - offset: x * image for t, x in eyes.items()}
        for t, x in gates.items():
            if x.any():
                arrivals[t + 300] = arrivals.get(t + 300, 0.0) + x[:, src] @ drive
        for t, x in crossing(arrivals, 1.0, 220.0).items():
            if x.any():
                if t not in out:
                    out[t] = np.zeros((len(x), 256), dtype=bool)
                out[t][:, side * 128 : side * 128 + 128] = x
    return out


def regulate(cfg, eye, actual, decay, n, changes, add):
    """Reconstruct early vetoes, then verify every upstream gate including late spikes."""
    reg = cfg["regulator"]
    total = len(eye[1])
    w = np.full((128, 32), 0.0001)
    links = decay[:128, 640:672]
    arrivals = {t + 7300: np.empty((total, 32)) for t in eye}
    for i in range(n):
        for t, x in eye.items():
            arrivals[t + 7300][i] = x[i] @ (w * links)
        if reg["learn"]:
            for t in (7401, 7501):
                if t in actual:
                    changes[i, 2] += update(
                        w, eye[1][i], actual[t][i, 640:672], cfg["rate"], t - 7301
                    )
    for t, x in eye.items():
        arrivals[t + 7300][n:] = x[n:] @ (w * links)
    return w, compare(cfg, arrivals, actual, decay, n, add)


def prediction_crossings(
    arrivals, threshold, n, *, initial=None, probe_charge=None, snapshots=None
):
    """Keep the subthreshold potential between lessons, then fork all probes.

    The 4 ms membrane constant leaves small but measurable residuals across
    the 64 ms window. Each training row can affect only its successor. At
    test, all rows inherit the same final state. Iterate the causal shift
    until even the rounded initial potentials agree, without consulting the
    recorded responses. The first fixed row guarantees finite convergence.
    """
    if not arrivals or (initial is not None and n):
        raise ValueError("missing inputs or initial charge during training")
    first = 7301 if n else min(arrivals)
    shape = np.broadcast_shapes(*(current.shape for current in arrivals.values()))
    start = np.zeros(shape, dtype=np.float32)
    last = np.full(start.shape, first, dtype=np.int32)
    if initial is not None:
        start[:] = initial["voltage"]
        last[:] = initial["time"]
        if np.any(last > first):
            raise ValueError("initial charge from a later instant")
    batches = []
    for t, current in sorted(arrivals.items()):
        if t < first or t - first >= 32000:
            raise ValueError("outside the refractory interval")
        # Advance only cells that receive input, at their own event times.
        present = np.broadcast_to(current != 0, last.shape)
        factor = np.exp(((last - t) / 4000).astype(np.float32).astype(float)).astype(np.float32)
        factor[~present] = 1
        batches.append((t, factor, current.astype(np.float32)))
        last[present] = t
    carry = np.exp(((64000 + first - last[:n]) / -4000).astype(np.float32).astype(float)).astype(
        np.float32
    )
    if n:
        # The primer precedes each training cue by 2400 us. Probes omit
        # that lead-in and begin exactly on the next window boundary.
        carry[-1] = np.exp(((61600 + first - last[n - 1]) / -4000).astype(np.float32).astype(float))
    for _ in range(n + 1):
        level = start
        fired = np.zeros_like(start, dtype=bool)
        spikes = {}
        for t, factor, current in batches:
            level = level * factor + current
            spikes[t] = active = (level >= threshold) & ~fired
            fired |= active
        if not n:
            return spikes
        end = np.where(fired[:n], 0, level[:n]) * carry
        if np.array_equal(start[1:n], end[:-1]) and np.all(start[n:] == end[-1]):
            if probe_charge is not None or snapshots:
                # Export each cell's last actual event. In perturbed probes
                # the collateral can precede the usual first arrival at 7301.
                states = list((snapshots or {}).items())
                if probe_charge is not None:
                    states.append((n, probe_charge))
                for step, record in states:
                    if not 1 <= step <= n:
                        raise ValueError("unobserved training boundary")
                    i = step - 1
                    record["voltage"] = np.where(fired[i], 0, level[i])
                    record["time"] = last[i] - 61600
            return spikes
        start[1:n] = end[:-1]
        start[n:] = end[-1]
    raise ValueError("failed to reproduce the training timeline")


def compare(
    cfg,
    arrivals,
    actual,
    decay,
    n,
    add,
    *,
    probe_charge=None,
    initial=None,
    snapshots=None,
    prediction_shift=0,
):
    total = len(arrivals[7301])
    reg = cfg["regulator"]
    guard = np.zeros((total, 1), dtype=bool)
    primer = amplitudes(0.1, decay[608:640, 674])
    guard[:n] = primer.sum() >= 2
    add(1, 674, guard)
    arrivals[7301] -= guard * reg["primer"]
    # In a probe a late motor response can recruit the same cell. The
    # teacher and earlier primer in training fall within one refractory period.
    if 8101 in actual:
        late = (actual[8101][:, 608:640] @ primer >= 2)[:, None]
        add(10501, 674, late)
        arrivals[17801] = -reg["primer"] * late
    src = 192 + np.tile(np.arange(8), 4) + 16 * np.repeat([0, 1], 16)
    for t, obs in actual.items():
        if obs[:, src].any():
            arrivals[t + 100] = arrivals.get(t + 100, 0.0) + obs[:, src] * amplitudes(
                reg["collateral"], decay[src, 640]
            )
    low, high = map(np.float32, (reg["low"], reg["high"]))
    threshold = np.tile(low + (high - low) * np.arange(8, dtype=np.float32) / 7, 4)
    threshold += np.float32(prediction_shift)
    shifts = {}
    predicted = prediction_crossings(
        arrivals, threshold, n, probe_charge=probe_charge, initial=initial, snapshots=snapshots
    )
    for t, active in predicted.items():
        if active.any():
            add(t, 640, active)
            a, b, c, d = active.reshape(total, 4, 8).sum(axis=2).T.astype(int)
            shifts[t + 50] = np.column_stack([a - d, c - b])
    routes = np.repeat([0, 1], 16) ^ int(reg["opposite"])
    feedback = {}
    for t, veto in crossing(shifts, reg["threshold"], 100).items():
        add(t, 672, veto)
        feedback[t + reg["delay"]] = veto[:, routes] * amplitudes(-reg["veto"], decay[672, 192:224])
    if p := reg.get("practice"):
        signals = {1: guard}
        if 8101 in actual:
            signals[10501] = late
        for t, x in signals.items():
            end = t + p["delay"]
            feedback[end] = feedback.get(end, 0.0) - x * amplitudes(
                p["strength"], decay[674, 192:224]
            )
    return feedback


def practice(result, actual, decay, eye, observed, add):
    cfg = result["timed_visual"]
    n = len(result["training"])
    demo = observed(6201, 128, 160)
    region = "regulator" in cfg
    total = len(eye[1])
    if "maintenance" in cfg or "retrieval" in result:
        raise ValueError("budgeted training requires a separate weight reconstruction")
    # Use observed training postsynaptic spikes for updates, then verify every
    # one of these spikes from its afferents and the preceding weight state.
    links = decay[:128, 192:224]
    gate = np.full((128, 32), 0.0001)
    response = gate.copy()
    support = {t: np.empty((total, 32)) for t in eye}
    changes = np.zeros((total, 2 + int(region)), dtype=np.int32)
    for i in range(n):
        live = gate * links
        for t, x in eye.items():
            support[t][i] = x[i] @ live
        if cfg["learn_gate"]:
            for time in (7301, 7401):
                changes[i, 0] += update(
                    gate, eye[1][i], observed(time, 192, 224)[i], cfg["rate"], time - 7301
                )
        if cfg["learn_response"]:
            changes[i, 1] = update(response, observed(7901, 480, 608)[i], demo[i], cfg["rate"], 200)
    for t, x in eye.items():
        support[t][n:] = x[n:] @ (gate * links)
    weights = [gate, response]
    feedback = None
    if region:
        learned, feedback = regulate(cfg, eye, actual, decay, n, changes, add)
        weights.append(learned)
    for w, stored in zip(weights, result["weights"], strict=True):
        if not np.allclose(w.T.ravel(), stored, rtol=0, atol=1e-7):
            raise ValueError(("wrong synaptic weights", np.max(abs(w.T.ravel() - stored))))
    return support, feedback, response, changes


def replay(result, learning=practice, *, gate_shift=0):
    cfg = result["timed_visual"]
    region = "regulator" in cfg
    size = 675 if region else 640
    dual = cfg.get("dual")
    width = size + 512 if dual else size
    if width != result.get("cells", 640):
        raise ValueError("unexpected network size")
    decay, detectors = wiring(result["seed"], size, native=True)
    actual = unpack(result)
    n = len(result["training"])
    total = n + len(result["tests"])
    empty = np.zeros((total, width), dtype=np.uint8)
    expected = {}

    def observed(t, a, b):
        return actual.get(t, empty)[:, a:b]

    def add(t, start, x):
        if x.any():
            if t not in expected:
                expected[t] = np.zeros_like(empty)
            expected[t][:, start : start + x.shape[1]] = x

    eye = {t: observed(t, 0, 128) for t in (1, 2401, 3601)}
    burst = {t + 150: (x @ detectors) > 0 for t, x in eye.items()}
    for t, x in eye.items():
        add(t, 0, x)
        add(t + 150, 160, burst[t + 150])
    demo = observed(6201, 128, 160)
    if demo[n:].any() or cfg["depression"] != 0:
        raise ValueError("test stimulus leakage or different plasticity kernel")
    add(6201, 128, demo)
    support, feedback, response, changes = learning(result, actual, decay, eye, observed, add)
    if not np.array_equal(changes, [x["changes"] for x in result["training"] + result["tests"]]):
        raise ValueError("unexpected number of synaptic updates")
    gates = route(cfg, decay, eye, burst, demo, support, feedback, gate_shift=gate_shift)
    for t, x in gates.items():
        add(t, 192, x)
    images = relay(cfg, decay, eye, gates)
    for t, x in images.items():
        if t != 7701:
            raise ValueError("unplanned transmission time")
        add(t, 224, x)
    signal = images.get(7701, empty[:, :256])
    code = signal[:, :128] | signal[:, 128:]
    add(7901, 480, code)
    # The common primer renders the training motors refractory at 8101.
    # Only the demonstration can activate them at 8301.
    add(8301, 608, demo)
    projection = amplitudes(response, decay[480:608, 608:640])
    if dual:
        second = {t: observed(t, size, size + 128) for t in (1, 2401, 3601)}
        for t, x in second.items():
            add(t, size, x)
        alt = relay(cfg, decay, second, gates)
        for t, x in alt.items():
            if t != 7701:
                raise ValueError("unplanned transmission on the second path")
            add(t, size + 128, x)
        layer = alt.get(7701, empty[:, :256])
        other = layer[:, :128] | layer[:, 128:]
        add(7901, size + 384, other)
        sources = np.array(routes(result["seed"], dual))
        levels = code @ (projection * ~sources) + other @ (projection * sources)
    else:
        levels = code @ projection
    levels[:n] = 0.0
    low, high = map(np.float32, (cfg["low"], cfg["high"]))
    limits = np.tile(low + (high - low) * (np.arange(8, dtype=np.float32) / 7), 4)
    add(8101, 608, levels.astype(np.float32) >= limits)
    for t in sorted(set(actual) | set(expected)):
        mismatch = np.argwhere(actual.get(t, empty) != expected.get(t, empty))
        if len(mismatch):
            i, cell = map(int, mismatch[0])
            raise ValueError((result["seed"], "spike mismatch", t, i, cell, len(mismatch)))
    return Counter(
        episodes=total,
        spikes=sum(int(x.sum()) for x in expected.values()),
        updates=int(changes.sum()),
        weights=4096 * len(result["weights"]),
    )
