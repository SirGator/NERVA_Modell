"""Reconstruct local pairing, projection and retrieval from the archived spike identities."""

from math import exp

import numpy as np

from sensory_organization.temporal_replay import amplitudes, compare, replay
from sensory_organization.visual_routes import questions, routes

FLOOR = np.float32(0.0001)
PATHS = ("gate", "motor", "prediction")


def potentiate(w, pre, post, rate, dt, scale=None):
    # This panel only has exact coincidences or delays of 100 or 200 us.
    # Plastic pairs therefore lie inside the full-strength part of the window.
    if pre.ndim == 2:
        idx = np.nonzero(pre & post.astype(bool)[None, :])
        changed = len(idx[0])
    else:
        src, dst = np.flatnonzero(pre), np.flatnonzero(post)
        idx = np.ix_(src, dst)
        changed = len(src) * len(dst)
    if not changed:
        return 0
    if dt not in (0, 100, 200):
        raise ValueError("unexpected temporal pairing")
    gain = np.float32(rate) * np.float32(exp(float(np.float32(-dt / 1200))))
    if scale is not None:
        gain = gain * scale[idx[1]]
    room = np.float32(1.0) - w[idx]
    w[idx] -= room * np.expm1(-(gain / room).astype(float)).astype(np.float32)
    return changed


def project(weights, caps, step, report, sources=None, inputs_by_field=None):
    removed = 0.0
    limited = changed = 0
    cells = 0
    inputs = list(zip(PATHS, weights, strict=True))
    # Outgoing budgets follow the incoming ones. Concatenate the two
    # sets of 32 question outputs only after the incoming projections.
    for name, w in [*inputs, ("code", weights[1].T), ("question", None)]:
        if name not in caps:
            continue
        if name == "question":
            w = np.vstack([weights[0].T, weights[2].T])
        # A joint budget must follow physical sources, including where
        # selection and prediction receive complementary observations.
        assignment = {"code": sources, "question": inputs_by_field}.get(name)
        if assignment is not None:
            cols = np.argsort(assignment, axis=1, kind="stable")
            original = w.T
            grouped = np.take_along_axis(original, cols, axis=1)
            w = grouped.reshape(256, -1).T
        degree, size = w.shape
        cells += size
        if not (degree * 0.0001 if name in ("code", "question") else 0.02) <= caps[name] <= degree:
            raise ValueError("invalid capacity")
        sums = w.sum(axis=0, dtype=float)
        active = sums > caps[name]
        if not np.any(active):
            continue
        old = w[:, active].astype(float)
        # All plastic contacts begin at the same floor. Fixed inputs are met
        # in full and cancel from the available and requested amounts.
        surplus = old - float(FLOOR)
        exact = FLOOR + surplus * ((caps[name] - degree * float(FLOOR)) / surplus.sum(axis=0))
        new = exact.astype(np.float32)
        above = new > exact
        new[above] = np.nextafter(new[above], np.float32(0))
        w[:, active] = new
        if assignment is not None:
            np.put_along_axis(original, cols, w.T.reshape(original.shape), axis=1)
            w = original.T
        if name == "question":
            weights[0][:] = w[:32].T
            weights[2][:] = w[32:].T
        limited += int(active.sum())
        changed += int((old != new).sum())
        removed += float((old - new).sum())
    if (
        report["step"] != step
        or report["cells"] != cells
        or report["limited"] != limited
        or report["changed"] != changed
        or not np.isclose(removed, report["removed"], rtol=0, atol=2e-6)
    ):
        raise ValueError(("projection mismatch", step, limited, changed, removed, report))


def identical(arrays, published, *, exact=False):
    for k, w, record in zip(PATHS, arrays, published, strict=True):
        stored = np.asarray(record, dtype=np.float32)
        if stored.shape != (4096,):
            raise ValueError(("invalid bank dimensions", k))
        if exact and not np.array_equal(w.T.ravel(), stored):
            raise ValueError(("nonidentical native weights", k))
        delta = np.abs(w.T.ravel() - stored)
        if not np.all(delta < 2.0e-7):
            raise ValueError(("different weights", k, delta.max(), (delta >= 2.0e-7).sum()))


def reconstruction(
    active_until,
    probe_charge=None,
    exchange=None,
    *,
    checkpoints=None,
    charges=None,
    frozen=None,
    prediction_shift=0,
):
    def learn(result, actual, decay, eye, observed, add):
        cfg = result["timed_visual"]
        n = len(result["training"])
        total = len(eye[1])
        arrays = [np.full((128, 32), FLOOR, dtype=np.float32) for _ in range(3)]
        if frozen is not None:
            if n or exchange or checkpoints or "retrieval" in result:
                raise ValueError("diagnostic copies must stay frozen")
            for dest, bank in zip(arrays, result["weights"], strict=True):
                dest[:] = np.asarray(bank, dtype=np.float32).reshape(32, 128).T
        gate, motor, guide = arrays
        dual = cfg.get("dual")
        sources = np.array(routes(result["seed"], dual)) if dual else None
        fields = questions(result["seed"], dual)
        if fields:
            fields = tuple(map(np.asarray, fields))
        inputs_by_field = np.hstack(fields) if fields else None
        second = {t: observed(t, 675, 803) for t in eye} if fields else None
        support = {t: np.empty((total, 32)) for t in eye}
        arrivals = {t + 7300: np.empty((total, 32)) for t in eye}
        changes = np.zeros((total, 3), dtype=np.int32)
        scaled = {}
        if slow := cfg.get("slow"):
            for idx, key in ((0, "gate"), (2, "prediction")):
                scaled[idx] = np.array(
                    [slow["scale"] if slow[key] & (1 << (p % 8)) else 1.0 for p in range(32)],
                    dtype=np.float32,
                )
        observed_boundaries = iter(result.get("boundaries", []))
        limits = cfg.get("maintenance")
        if not (cfg["learn_gate"] and cfg["learn_response"] and cfg["regulator"]["learn"]):
            raise ValueError("this protocol uses all three learning pathways")

        def collect_inputs(rows):
            selection = amplitudes(gate, decay[:128, 192:224])
            prediction = amplitudes(guide, decay[:128, 640:672])
            for t, x in eye.items():
                if fields:
                    y = second[t][rows]
                    a, b = fields
                    support[t][rows] = x[rows] @ (selection * ~a) + y @ (selection * a)
                    arrivals[t + 7300][rows] = x[rows] @ (prediction * ~b) + y @ (prediction * b)
                else:
                    support[t][rows] = x[rows] @ selection
                    arrivals[t + 7300][rows] = x[rows] @ prediction

        # Every retinal impulse has already left the source before the
        # synapses of this lesson change. Each target spikes at most once.
        driver = []
        for t, pre in eye.items():
            for post, z in actual.items():
                dt = post - t - 7300
                if 0 <= dt < 600:
                    for idx, lo in ((0, 192), (2, 640)):
                        after = z[:n, lo : lo + 32]
                        if np.any(after):
                            selected = pre
                            if fields:
                                selected = np.where(
                                    fields[idx // 2], second[t][:n, :, None], pre[:n, :, None]
                                )
                            driver.append((idx, selected, after, dt))
        code = observed(7901, 480, 608)
        if dual:
            other = observed(7901, 1059, 1187)
            code = np.where(sources[None, :, :], other[:, :, None], code[:, :, None])
        driver.append((1, code, observed(8301, 608, 640), 200))
        intervention = exchange
        if intervention and not 0 < intervention["step"] <= n:
            raise ValueError("contact exchange outside the recorded history")
        for i in range(n):
            collect_inputs(i)
            if active_until is not None and i >= active_until:
                continue
            for idx, pre, post, dt in driver:
                changes[i, idx] += potentiate(
                    arrays[idx], pre[i], post[i], cfg["rate"], dt, scaled.get(idx)
                )
            if limits and (i + 1) % limits["every"] == 0:
                project(
                    arrays,
                    limits["caps"],
                    i + 1,
                    next(observed_boundaries),
                    sources,
                    inputs_by_field,
                )
            if intervention and i + 1 == intervention["step"]:
                identical(arrays, intervention["before"], exact=checkpoints is not None)
                for bank, selected, reference in zip(
                    arrays, intervention["selected"], intervention["source"], strict=True
                ):
                    if selected:
                        bank[:] = np.asarray(reference, dtype=np.float32).reshape(32, 128).T
            if checkpoints and (i + 1) in checkpoints:
                identical(arrays, checkpoints[i + 1]["weights"], exact=True)
        if next(observed_boundaries, None) is not None:
            raise ValueError("projection during frozen practice")
        identical(arrays, result["weights"], exact=checkpoints is not None)
        if r := result.get("retrieval"):
            project(arrays, r["caps"], n, r["boundary"], sources, inputs_by_field)
            identical(arrays, r["weights"], exact=checkpoints is not None)
        collect_inputs(slice(n, None))
        feedback = compare(
            cfg,
            arrivals,
            actual,
            decay,
            n,
            add,
            probe_charge=probe_charge,
            snapshots=charges,
            initial=frozen,
            prediction_shift=prediction_shift,
        )
        return support, feedback, motor, changes

    return learn


def verify(result, active_until=None, *, probe_charge=None, exchange=None):
    if "exchange" in result and result["exchange"] != exchange:
        raise ValueError("unapproved contact exchange")
    counts = replay(result, reconstruction(active_until, probe_charge, exchange))
    counts["boundaries"] = len(result.get("boundaries", []))
    counts["copies"] = int("retrieval" in result)
    counts["weights"] += counts["copies"] * 12288
    return counts


def threshold_levels(cfg, shift):
    """Rebuild the rounded thresholds in the original order of operations."""
    reg = cfg["regulator"]
    rank = np.tile(np.arange(8, dtype=np.float32), 4)
    span = np.float32(cfg["competition"]["span"])
    gate = np.float32(cfg["threshold"]) + (rank * span / 7 - span / 2)
    low, high = map(np.float32, (reg["low"], reg["high"]))
    prediction = low + (high - low) * rank / 7
    return np.concatenate(
        (gate + np.float32(shift["gate"]), prediction + np.float32(shift["prediction"]))
    )


def verify_series(result, *, exchange=None, retrieval=None, shifts=None):
    """Reconstruct training once and fork each panel at the exact measured contact state."""
    if (
        ("retrieval" in result) != (retrieval is not None)
        or (retrieval is not None and result["retrieval"]["caps"] != retrieval)
        or result.get("exchange") != exchange
        or ("threshold_probes" in result) != (shifts is not None)
        or (shifts is not None and (not shifts or exchange or retrieval))
    ):
        raise ValueError("unapproved change of contacts")
    steps = [row["step"] for row in result["trajectory"]]
    if steps != sorted(set(steps)) or any(not 0 < k < len(result["training"]) for k in steps):
        raise ValueError("invalid intermediate boundaries")
    checkpoints = dict(zip(steps, result["trajectory"], strict=True))
    charges = {k: {} for k in steps}
    final = {} if shifts else None
    counts = replay(
        result,
        reconstruction(
            None, probe_charge=final, exchange=exchange, checkpoints=checkpoints, charges=charges
        ),
    )
    counts["boundaries"] = len(result["boundaries"])
    counts["panels"] = len(steps) + 1
    counts["runs"] = 1
    if retrieval is not None:
        counts["copies"] = 1
        counts["weights"] += 12288
    cfg = {k: result[k] for k in ("cells", "contacts", "timed_visual", "seed")}
    for step, reading in checkpoints.items():
        view = cfg | reading | {"training": []}
        counts.update(replay(view, reconstruction(None, frozen=charges[step])))
    if shifts:
        for expected, reading in zip(shifts, result["threshold_probes"], strict=True):
            limits = threshold_levels(cfg["timed_visual"], expected)
            if (
                reading["step"] != len(result["training"])
                or reading["unchanged_contacts"] != result["contacts"]
                or set(reading["shift"]) != {"gate", "prediction"}
                or any(
                    np.float32(reading["shift"][k]) != np.float32(v) for k, v in expected.items()
                )
                or not np.array_equal(limits, np.array(reading["levels"], dtype=np.float32))
                or (not any(expected.values()) and result["tests"] != reading["tests"])
            ):
                raise ValueError("unexpected visual threshold or sham result")
            view = cfg | {"training": [], "weights": result["weights"], "tests": reading["tests"]}
            counts.update(
                replay(
                    view,
                    reconstruction(None, frozen=final, prediction_shift=expected["prediction"]),
                    gate_shift=expected["gate"],
                )
            )
            counts["thresholds"] += 64
            counts["panels"] += 1
    return counts
