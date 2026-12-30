"""Reconstruct every topology change and pair the actual sensory and action histories."""

from collections import Counter
from functools import cache, lru_cache
from itertools import groupby, pairwise
from math import dist, isfinite
from statistics import median

from .audit_visual_frame import SCREEN_SHA256
from .audit_visual_graph import expected
from .audit_visual_guest import whole
from .cohort import batches
from .visual_guest import ARCHIVE as KEYBOARD_REFERENCE
from .visual_guest import read

REVISION = "39adb4ab10acb045b671d56317f5d06d288ad664"
SEEDS = range(32000, 32024)
NAMES = (
    "native",
    "h1",
    "h2",
    "h3",
    "h4",
    "h6",
    "h8",
    "h16",
    "h4_layers",
    "h4_clusters",
    "fixed_native",
    "fixed_h4_clusters",
)
MAIN = ("h4", "h4_layers", "h4_clusters")
CELLS = range(4096, 4352)
FIRST_CONTACT = 4 * 4096
INITIAL_IDS = range(FIRST_CONTACT, FIRST_CONTACT + 1024)
RADIUS = 0.250001  # Model radius 0.25 plus tolerance for stored positions.


@cache
def keyboard():
    return frozenset(read(KEYBOARD_REFERENCE)["auto"]["keyboard"])


def setup(name):
    kind = name.removeprefix("fixed_")
    opts = ["--fixed-topology"] if kind != name else []
    if kind == "native":
        return opts, None
    parts, *mode = kind.split("_")
    n = int(parts[1:])
    sizes = [256 // n + int(i < 256 % n) for i in range(n)]
    args = ["--hemispheres", str(n)]
    tissue = "Mixed"
    if mode:
        tissue = {mode[0].capitalize(): 4}
        args += ["--" + mode[0], "4"]
    return args + opts, (sizes, int(n != 1), tissue)


def check_session(row, seed, name):
    desc = row["description"]
    data = row["records"]
    report = data["report"]
    options, layout = setup(name)
    if (
        desc["seed"] != seed
        or desc["name"] != name
        or desc["revision"] != REVISION
        or desc["options"]
        != [
            "smoke",
            "--core-graph",
            "--record-frames",
            "--steps",
            "40",
            "--seed",
            str(seed),
            *options,
        ]
        or len(desc["engine"]) != 64
        or any(c not in "0123456789abcdef" for c in desc["engine"])
        or not whole(row["elapsed_ns"])
        or not row["elapsed_ns"]
    ):
        raise ValueError("unmatched live guest plan")
    expected_report = {
        "steps": 40,
        "requested_steps": 40,
        "seed": seed,
        "interrupted": False,
        "sensor_channels": 4096,
        "sensor_resolution": 64,
        "encoding": "Brightness",
        "model_kind": "Recurrent",
        "processing_neurons": 256,
        "motor_channels": 105,
        "distributed_io": False,
        "pulse_keys": False,
        "minimum_motor_spikes": 1,
        "motor_decoder": "count_then_first_spike",
        "distance_decay_length": 3.0,
        "keyboard_layout": "de-iso105",
        "full_layout_verified": True,
        "keyboard_feedback_verified": True,
        "recorded_frames": True,
        "homeostasis_enabled": True,
        "homeostasis_scope": "all",
        "feedback_enabled": True,
        "learning_enabled": True,
        "requested_learning_rule": "Automatic",
        "learning_rule": "PairStdp",
        "weight_update_mode": "DirectF32",
        "neuromodulation": False,
        "development_enabled": not name.startswith("fixed_"),
        "initial_structural_drive": 2.5,
        "pruning_min_below_us": 300000,
        "core_graph": {"initial": "core-initial.json", "final": "core-final.json"},
    }
    if (
        "output" in report
        or any(report[k] != v for k, v in expected_report.items())
        or report["hippocampus"]["architecture"] != "cortical"
    ):
        raise ValueError("different guest profile")
    screens = data["screens"]
    trace = data["trace"]
    if (
        len(trace) != 40
        or len(screens) != 41
        or screens[0] != SCREEN_SHA256
        or any(len(s) != 64 or any(c not in "0123456789abcdef" for c in s) for s in screens)
        or report["frame_changes"] != sum(a != b for a, b in pairwise(screens))
    ):
        raise ValueError("missing or inconsistent VGA frames")
    totals = Counter()
    for i, step in enumerate(trace):
        if (
            int(step["step"]) != i
            or int(step["simulation_end_us"]) != (i + 1) * 50000
            or step["frame_changed"] != str(bool(i and screens[i - 1] != screens[i])).lower()
        ):
            raise ValueError("different clock or observation")
        for key in ("sensory_spikes", "motor_spikes", "weight_changes"):
            value = int(step[key])
            if value < 0:
                raise ValueError("negative count")
            totals[key] += value
        keys = [] if step["key"] == "none" else step["key"].split("+")
        if (
            len(keys) != len(set(keys))
            or not set(keys) <= keyboard()
            or len(keys) > int(step["motor_spikes"])
        ):
            raise ValueError("unrecognized or impossible key choice")
        totals["key_frames"] += step["key"] != "none"
    if any(report[k] != v for k, v in totals.items()):
        raise ValueError("inconsistent session totals")
    return layout


def links(graph):
    edges = {}
    for e in graph["contacts"]:
        i = e["id"]
        if (
            not whole(i)
            or i in edges
            or not whole(e["source"])
            or not whole(e["target"])
            or e["source"] not in CELLS
            or e["target"] not in CELLS
            or e["source"] == e["target"]
            or not whole(e["delay_us"])
            or not e["delay_us"]
            or not isfinite(e["weight"])
            or not 0 <= e["weight"] <= 2
            or e["enabled"] is not True
            or e["plastic"] is not True
        ):
            raise ValueError("invalid or duplicate core contact")
        edges[i] = e
    return edges


def check_graph(data, layout, reference):
    r = data["report"]
    start, final = data["initial"], data["final"]
    parts, targets = expected(r["seed"], layout, first_id=4096)
    if (
        start["cells"] != final["cells"]
        or start["cells"] != reference["cells"]
        or [c["id"] for c in start["cells"]] != list(CELLS)
        or any(
            len(c["position"]) != 3
            or not all(map(isfinite, c["position"]))
            or type(c["inhibitory"]) is not bool
            for c in start["cells"]
        )
        or start["parts"] != final["parts"]
        or start["parts"] != (parts if layout else None)
    ):
        raise ValueError("different processing population")
    owner = {c: p for p, ids in enumerate(parts) for c in ids}
    old = links(start)
    new = links(final)
    if set(old) != set(INITIAL_IDS) or len(new) != r["final_core_synapses"]:
        raise ValueError("different contact budget")
    for e in reference["contacts"]:
        source, slot = divmod(e["id"] - FIRST_CONTACT, 4)
        src = 4096 + source
        target = targets[src][slot] if targets else e["target"]
        if e["source"] != src or old[e["id"]] != e | {"target": target}:
            raise ValueError("different starting weight, delay or target")
    if layout is None:
        if "hemispheres" in r:
            raise ValueError("partition on the reference")
    else:
        recipe = {"sizes": layout[0], "bridges": layout[1], "tissue": layout[2]}
        if r["hemispheres"]["recipe"] != recipe:
            raise ValueError("wrong grouping")
        for state, edges in (("initial", old), ("final", new)):
            measured = {k: [0] * len(parts) for k in ("local", "incoming", "outgoing")}
            for e in edges.values():
                a = owner[e["source"]]
                b = owner[e["target"]]
                if a == b:
                    measured["local"][a] += 1
                else:
                    measured["outgoing"][a] += 1
                    measured["incoming"][b] += 1
            if measured != r["hemispheres"][state]:
                raise ValueError("wrong bridge or local count")
    return old, new, parts


@lru_cache(maxsize=1)
def neighborhoods(positions):
    """Positions are shared by all layouts for this seed."""
    return {
        target: frozenset(
            source for source, x in positions if target != source and dist(x, y) <= RADIUS
        )
        for target, y in positions
    }


def replay(data, old, new, positions, labels):
    active = {i: (e["source"], e["target"]) for i, e in old.items()}
    incoming = {c: set() for c in CELLS}
    for src, dst in active.values():
        incoming[dst].add(src)
    if sum(map(len, incoming.values())) != len(active):
        raise ValueError("duplicate starting endpoints")
    near = neighborhoods(tuple((c, tuple(x)) for c, x in positions.items()))
    expected_inner = []
    created = {}
    last = -1
    counts = Counter()
    curve = []
    for step, events in groupby(data["events"], lambda e: int(e["step"])):
        if not 0 <= step < 40 or step < last or (step + 1) % 2:
            raise ValueError("out of order event or outside the 100 ms development clock")
        last = step
        while len(curve) < step:
            curve.append(len(active))
        # All choices see the graph before the entire development step.
        additions = {}
        removals = set()
        targets = set()
        for event in events:
            i = int(event["synapse"])
            kind = event["event"]
            counts[kind] += 1
            if kind == "formed":
                src, dst = int(event["source"]), int(event["target"])
                if i <= INITIAL_IDS[-1] or i in created or dst not in CELLS or dst in targets:
                    raise ValueError("invalid or reused formation")
                choices = near[dst] - incoming[dst]
                if src not in choices:
                    raise ValueError("source is outside the free neighborhood")
                # Exploratory geometric comparison, before any activity or score filter.
                local = sum(labels[c][0] == labels[dst][0] for c in choices)
                expected_inner.append(local / len(choices))
                targets.add(dst)
                additions[i] = created[i] = (src, dst)
            elif kind == "pruned":
                if i not in active or i in removals or event["source"] or event["target"]:
                    raise ValueError("invalid removal")
                removals.add(i)
            else:
                raise ValueError("unknown structural event")
        for i in removals:
            src, dst = active.pop(i)
            incoming[dst].remove(src)
        for i, (src, dst) in additions.items():
            active[i] = (src, dst)
            incoming[dst].add(src)
    curve.extend([len(active)] * (40 - len(curve)))
    r = data["report"]
    if (
        counts["formed"] != r["formed"]
        or counts["pruned"] != r["pruned"]
        or (not r["development_enabled"] and data["events"])
        or active != {i: (e["source"], e["target"]) for i, e in new.items()}
        or any(old[i]["delay_us"] != new[i]["delay_us"] for i in new.keys() & old.keys())
    ):
        raise ValueError("replayed and observed topology disagree")
    return created, curve, expected_inner


def population(edges, positions, labels, tissue):
    counts = Counter()
    lengths = []
    for src, dst in edges:
        p, i = labels[src]
        q, j = labels[dst]
        counts["inner"] += p == q
        counts["adjacent"] += p == q and (j - i) % 4 == 1
        counts["same_group"] += p == q and i == j
        lengths.append(dist(positions[src], positions[dst]))
    n = len(lengths)
    result = {
        "count": n,
        "near": sum(v <= RADIUS for v in lengths),
        "mean_distance": sum(lengths) / n if n else None,
        "max_distance": max(lengths, default=None),
    }
    if tissue is not None:
        result.update(inner=counts["inner"], fraction=counts["inner"] / n if n else None)
        if tissue != "Mixed":
            result.update(adjacent=counts["adjacent"], same_group=counts["same_group"])
    return result


def single(row, seed, name, reference):
    layout = check_session(row, seed, name)
    data = row["records"]
    old, new, parts = check_graph(data, layout, reference)
    positions = {v["id"]: v["position"] for v in data["initial"]["cells"]}
    labels = {cell: (i, j // 16) for i, part in enumerate(parts) for j, cell in enumerate(part)}
    created, curve, expected_inner = replay(data, old, new, positions, labels)
    retained = old.keys() & new.keys()
    grown = new.keys() - old.keys()
    result = {
        "curve": curve,
        "pruned": data["report"]["pruned"],
        "new_lost": len(created) - len(grown),
        "image_changes": data["report"]["frame_changes"],
        "retained_with_weight_change": sum(old[i]["weight"] != new[i]["weight"] for i in retained),
    }
    for stage, ids in (("initial", old), ("retained", retained), ("grown", grown), ("final", new)):
        graph = old if stage == "initial" else new
        result[stage] = population(
            ((graph[i]["source"], graph[i]["target"]) for i in sorted(ids)),
            positions,
            labels,
            layout[2] if layout else None,
        )
    result["formed"] = population(
        created.values(), positions, labels, layout[2] if layout else None
    )
    if layout and expected_inner:
        result["formed"]["free_neighbor_fraction"] = sum(expected_inner) / len(expected_inner)
    if name in MAIN:
        a = result["retained"]
        b = result["grown"]
        result["passed"] = bool(
            a["count"]
            and b["count"]
            and 5 * (a["inner"] * b["count"] - b["inner"] * a["count"]) >= a["count"] * b["count"]
        )
    return result


def contrast(live, fixed):
    if live["initial"] != fixed["initial"]:
        raise ValueError("unmatched fixed reference")
    first_action = None
    first_input = None
    n = 0
    for i, (l, r) in enumerate(zip(live["trace"], fixed["trace"], strict=True)):
        if first_input is None:
            if live["screens"][i] != fixed["screens"][i]:
                first_input = i + 1
            elif l["sensory_spikes"] != r["sensory_spikes"]:
                raise ValueError("different sensor counts for an identical input history")
        if l["key"] != r["key"]:
            first_action = first_action or i + 1
            n += 1
    return {
        "first_action": first_action,
        "first_image": first_input,
        "different_windows": n,
        "same_prefix": first_action is not None
        and (first_input is None or first_action < first_input),
    }


def summarize(items):
    result = {
        "changed_screens": sum(d["image_changes"] > 0 for d in items),
        "pruned": sum(d["pruned"] for d in items),
        "new_lost": sum(d["new_lost"] for d in items),
        "retained_with_weight_change": sum(d["retained_with_weight_change"] for d in items),
    }
    for stage in ("initial", "retained", "formed", "grown", "final"):
        panels = [v[stage] for v in items]
        count = sum(d["count"] for d in panels)
        result[stage] = totals = {
            "count": count,
            "near": sum(d["near"] for d in panels),
            "mean_distance": sum((d["mean_distance"] or 0) * d["count"] for d in panels) / count
            if count
            else None,
            "max_distance": max((d["max_distance"] for d in panels if d["count"]), default=None),
        }
        for k in ("inner", "same_group", "adjacent"):
            if k in panels[0]:
                totals[k] = sum(d[k] for d in panels)
        if "inner" in totals:
            fractions = [d["fraction"] for d in panels if d["count"]]
            totals["median_fraction"] = median(fractions) if fractions else None
            if stage == "formed" and count:
                totals["median_free_neighbor_fraction"] = median(
                    d["free_neighbor_fraction"] for d in panels if d["count"]
                )
    if "contrast" in items[0]:
        outcome = [v["contrast"] for v in items]
        result["paired"] = {
            "different": sum(v["first_action"] is not None for v in outcome),
            "same_prefix": sum(v["same_prefix"] for v in outcome),
            "different_images": sum(v["first_image"] is not None for v in outcome),
            "different_windows": sum(v["different_windows"] for v in outcome),
        }
    return result


def trial(seed, group):
    if len(group) != len(NAMES):
        raise ValueError("missing or duplicate guest")
    reference = group[0]["records"]["initial"]
    values = {}
    for name, row in zip(NAMES, group, strict=True):
        values[name] = single(row, seed, name, reference)
    data = {name: row["records"] for name, row in zip(NAMES, group, strict=True)}
    for name in ("native", "h4_clusters"):
        values[name]["contrast"] = contrast(data[name], data["fixed_" + name])
    return values


def evaluate(rows):
    starts = {}
    engines = set()
    times = []
    for seed, (n, group) in zip(SEEDS, batches(rows), strict=True):
        if seed != n:
            raise ValueError("wrong start")
        starts[str(seed)] = trial(seed, group)
        engines.update(row["description"]["engine"] for row in group)
        times.extend(row["elapsed_ns"] / 1e9 for row in group)
    if len(engines) != 1:
        raise ValueError("mixed executables")
    totals = {k: summarize([d[k] for d in starts.values()]) for k in NAMES}
    passing = {k: sum(d[k]["passed"] for d in starts.values()) for k in MAIN}
    return {
        "starts": starts,
        "totals": totals,
        "decisions": {k: {"starts": n, "passed": n >= 18} for k, n in passing.items()},
        "time": {
            "model_seconds_per_session": 2,
            "host_seconds_median": median(times),
            "min_host_seconds": min(times),
            "max_host_seconds": max(times),
            "sessions": len(times),
        },
    }
