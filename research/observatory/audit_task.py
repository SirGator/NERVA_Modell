"""Check a recorded desktop handover and the downstream physical inputs, offline."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
from itertools import islice
import json
import math
from pathlib import Path

from . import instruction, journal, partitions
from .live import DESKTOP_BUTTONS, DESKTOP_MOVES, DESKTOP_POINTER, physical_channels


def audit_document(meta, setup):
    """Reconstruct facilitator keystrokes outside the neural process."""
    doc = meta["document"]
    stages = [a for a in setup if a["type"] not in ("keys", "button", "abs")]
    if "steady_type" in doc:
        points = doc["steady_type"]
        if (not doc["preopened"] or not doc["fixed_clock"]
                or [a["type"] for a in stages] !=
                ["document", "caret", "editor", "font", "compose", "save", "handover"]
                or stages[3]["values"] != [points] or stages[1]["values"] or stages[2]["values"]):
            raise ValueError("unexpected typography stages")
        for i in (1, 2, 3):
            events = setup[setup.index(stages[i])+1:setup.index(stages[i+1])]
            if i == 2:
                launch = [["alt", "f2"], ["ctrl", "a"], *instruction.keypresses("mousepad"), ["ret"]]
                expected = [("keys", state) for chord in launch for state in (chord, [])]
            else:
                expected = [(kind, values) for kind, values, _ in
                            instruction.display_actions(points, stages[i]["type"])]
            if [(a["type"], a["values"]) for a in events] != expected:
                raise ValueError("different keyboard or pointer events during typography setup")
        stages = stages[:1]+stages[4:]
    if [a["type"] for a in stages] != ["document", "compose", "save", "handover"]:
        raise ValueError("unexpected document setup")
    if stages[0]["values"] != ["open" if doc["preopened"] else "closed"]:
        raise ValueError("wrong starting condition")
    def pressed(start, end):
        return [a["values"] for a in setup[setup.index(start):setup.index(end)]
                if a["type"] == "keys" and a["values"]]
    codes = pressed(stages[1], stages[2])
    sentence = "".join({"dot": ".", "spc": " "}.get(k[-1], k[-1].upper() if len(k)>1 else k[-1])
                       for k in codes)
    instruction.validate(sentence)
    if codes != list(instruction.keypresses(sentence)) or sha256(sentence.encode()).hexdigest() != doc["sha256"]:
        raise ValueError("task typing differs")
    save = [["ctrl", "s"], ["ctrl", "a"], *instruction.keypresses(instruction.DOCUMENT), ["ret"]]
    if not doc["preopened"]:
        save.append(["alt", "f4"])
    if pressed(stages[2], stages[3]) != save:
        raise ValueError("unexpected document save or close")
    return sentence


def recorded_inputs(folder, through):
    log = folder / "actions.jsonl"
    if through is None:
        meta = journal.validated(folder)
        with log.open() as stream:
            actions = list(map(json.loads, stream))
        return meta, list(journal.entries(folder)), actions
    if type(through) is not int or through < 1:
        raise ValueError("use a positive device audit prefix")
    meta = json.loads((folder / "meta.json").read_text())
    prefix = list(islice(journal.entries(folder, partial=True), through+1))
    if len(prefix) != through + 1 or prefix[-1]["t"] <= prefix[-2]["t"]:
        raise ValueError("prefix requires a subsequent observation to bound the last action")
    cutoff = prefix.pop()["t"]
    actions = []
    with log.open() as stream:
        for line in stream:
            if not line.endswith("\n"):
                break
            action = json.loads(line)
            if action["t"] >= cutoff:
                break
            actions.append(action)
    return meta, prefix, actions


def audit(folder, through=None):
    meta, rows, actions = recorded_inputs(folder, through)
    independent = meta.get("protocol") == "independent-desktop"
    carried = meta.get("new_environment") and (meta.get("document") or independent)
    continued = independent and meta["parent"] and not meta.get("new_environment")
    if (not (independent or meta.get("task") or meta.get("document"))
            or meta["apps"] != ["continue"] or (meta["parent"] and not (carried or continued))
            or (carried and not meta["parent"])):
        raise ValueError("expected a desktop handover or an independent continuation")
    with gzip.open(folder / "header.json.gz") as stream:
        header = json.load(stream)
        layout = header["keys"]
    partitions.check_header(meta.get("config", {}), header)
    if meta.get("framework_revision") != header.get("framework_revision"):
        raise ValueError("observer framework revision differs from the session")
    motor_rate = meta.get("motor_homeostasis_input_rate")
    recorded_rate = header.get("motor_homeostasis_input_rate")
    current_limit = meta.get("motor_homeostasis_current_limit", 0.0)
    recorded_limit = header.get("motor_homeostasis_current_limit", 0.0)
    motor_learning = meta.get("motor_homeostasis_learning", False)
    motor_metaplasticity = meta.get("motor_homeostasis_metaplasticity", False)
    if motor_rate is not None:
        if (not (carried or continued) or meta.get("enabled_visual_exposure") or not independent
                or not isinstance(recorded_rate, (int, float))
                or not math.isclose(motor_rate, recorded_rate, rel_tol=1e-6)
                or not isinstance(current_limit, (int, float)) or current_limit < 0
                or not isinstance(recorded_limit, (int, float)) or recorded_limit < 0
                or not math.isfinite(current_limit) or not math.isfinite(recorded_limit)
                or not math.isclose(current_limit, recorded_limit, rel_tol=1e-6)
                or header.get("motor_homeostasis_learning", False) != motor_learning
                or header.get("motor_homeostasis_metaplasticity", False) != motor_metaplasticity):
            raise ValueError("unexpected motor homeostasis trial configuration")
    elif (recorded_rate is not None or current_limit != 0.0 or recorded_limit != 0.0
          or motor_learning or motor_metaplasticity):
        raise ValueError("unreported motor homeostasis trial")
    handover, = [i for i, a in enumerate(actions) if a["type"] == "handover"]
    first = actions[0]
    if continued or (independent and not (meta.get("document") or meta.get("task"))):
        if handover != 0 or first["values"]:
            raise ValueError("unexpected external action at the desktop handover")
        task = None
    elif meta.get("document"):
        task = audit_document(meta, actions[:handover+1])
        if "steady_type" in meta["document"]:
            for i in range(4):
                instruction.check_start(folder/f"steady{i}.png", folder/"start.png")
    elif first["type"] != "task" or first["values"] != [meta["task"]]:
        raise ValueError("missing external task presentation")
    else:
        task = meta["task"]
    if any(a["type"] == "open" or a["origin"] != "extern" for a in actions[:handover+1]):
        raise ValueError("unexpected setup action")
    if any(a["origin"] != "neuronal" for a in actions[handover+1:]):
        raise ValueError("external intervention after handover")
    times = [a["t"] for a in actions]
    if times != sorted(times):
        raise ValueError("unordered device log")
    events = actions[handover+1:]
    stop = meta.get("stop") if through is None else None
    if ((not rows and stop is None) or (through is None and len(rows) != meta["observations"])
            or (rows and rows[0]["t"] < times[handover])):
        raise ValueError("invalid task boundary")
    if stop is not None:
        from . import rate_audit, visual_events

        sample, = visual_events.load_markers({stop["marker"]: meta["stop_markers"][stop["marker"]]})
        frame = rate_audit.frame(folder, stop["frame"])
        if (visual_events.first_visible(frame, [sample]) is None
                or stop["t"] <= (rows[-1]["decided"] if rows else times[handover])):
            raise ValueError("invalid visual stop boundary")
    period = meta.get("act_every", 1)
    planned_windows = len(rows) if through is None and stop is None else meta["steps"] * len(meta["apps"])
    if (type(period) is not int or not 1 <= period <= planned_windows
            or (period > 1 and (meta["mode"] != "tap"
                or not meta.get("document", {}).get("preopened")))):
        raise ValueError("invalid release clock")
    cursor, previous = 0, []
    pointer = [16384, 16384]
    blocked_feedback = None
    motion_feedback = (meta["config"].get("blocked_motion_inhibition") is not None
                       or meta["config"].get("desktop_direction_regulation", False))
    if carried or continued:
        parent = Path(meta["parent"])
        if journal.fingerprint(parent / "meta.json") != meta["parent_hash"]:
            raise ValueError("changed model source")
        old = journal.validated(parent)
        journal.validate_transfer(meta, old)
        if continued:
            inherited = ("config", "protocol", "mode", "iso", "library", "display_awake",
                         "motor_homeostasis_input_rate", "motor_homeostasis_learning",
                         "motor_homeostasis_metaplasticity", "motor_homeostasis_current_limit", "stop_markers")
            if (not old.get("native") or old.get("pointer") is None
                    or any(meta.get(key) != old.get(key) for key in inherited)):
                raise ValueError("different desktop or missing continuation state")
            pointer = old["pointer"]
        previous = journal.native_feedback(old, header)
        blocked_feedback = old["native"].get("last_blocked_motion")
    counts = Counter()
    for i, row in enumerate(rows):
        if motor_rate is not None:
            regions = row["regions"]
            topology_changed = row["formed"] or row["removed"]
            weights_changed = row["increase"] or row["decrease"]
            motor_only = len(regions) == 11 and row["homeostasis"] == regions[9][3]
            if topology_changed or (weights_changed and not motor_learning) or not motor_only:
                raise ValueError(f"plasticity outside the motor maintenance trial at step {i}")
        if row["executed"] != previous:
            raise ValueError(f"action copy differs at step {i}")
        if row.get("blocked_feedback") != blocked_feedback:
            raise ValueError(f"blocked motion feedback differs at step {i}")
        sent = physical_channels(meta["mode"], layout, row)
        if (i + 1) % period:
            sent = []
            counts["withheld"] += bool(row["keys"])
        else:
            counts["opportunities"] += 1
        if sent != row.get("sent", row["keys"]):
            raise ValueError(f"transmitted channels differ at step {i}")
        previous = sent
        until = rows[i+1]["t"] if i+1 < len(rows) else (stop["t"] if stop else float("inf"))
        actual = []
        while cursor < len(events) and events[cursor]["t"] < until:
            item = events[cursor]
            if item["t"] < row["decided"]:
                raise ValueError("device event preceded the neural decision")
            actual.append((item["type"], item["values"]))
            cursor += 1
        blocked_motion = None
        if meta["mode"] == "tap":
            expected = [("keys", sent)]
            if sent:
                expected.append(("keys", []))
        elif meta["mode"] in ("desktop", "desktop-peak"):
            keys = [k for k in sent if k not in DESKTOP_POINTER]
            expected = [("keys", keys)]
            for key in sent:
                if key in DESKTOP_MOVES:
                    target = [min(32767, max(0, p+1024*step))
                              for p, step in zip(pointer, DESKTOP_MOVES[key])]
                    if target == pointer:
                        counts["blocked_moves"] += 1
                        if motion_feedback:
                            blocked_motion = key
                    else:
                        counts["position_changes"] += 1
                    pointer = target
                    expected.append(("abs", pointer))
                    counts["moves"] += 1
                if key in DESKTOP_BUTTONS:
                    button = DESKTOP_BUTTONS[key]
                    expected.extend(("button", [button, state]) for state in [True, False])
                    counts[button] += 1
            if keys:
                expected.append(("keys", []))
        else:
            raise ValueError("unsupported physical device profile")
        if actual != expected:
            raise ValueError(f"device events differ at step {i}")
        if row.get("blocked_motion") != blocked_motion:
            raise ValueError(f"recorded travel limit differs at step {i}")
        blocked_feedback = blocked_motion
        counts["active_outputs"] += bool(sent)
        counts["twin_matches"] += row["identical"] is True
    if cursor != len(events):
        raise ValueError("unaccounted device events")
    if through is None and meta.get("pointer") is not None and meta["pointer"] != pointer:
        raise ValueError("saved pointer differs from the device events")
    result = dict(task=task, handover_seconds=(times[handover]-meta["clock"])/1e6,
                  windows=len(rows), **counts, **({"prefix": True} if through is not None else {}))
    if stop is not None:
        result["stop_marker"] = stop["marker"]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--through", type=int, help="audit this many windows of the growing journal")
    args = parser.parse_args()
    for directory in args.folders:
        print(directory.name, audit(directory, args.through))
