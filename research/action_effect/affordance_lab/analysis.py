"""Reconstruct the table of physical outcomes without any controller access to its labels."""

import argparse
import json
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as run
from .lab import QCODE
from .expectation import uniform as uniform_table

START = (0, -1, -1)


def states():
    for folder in range(3):
        yield folder, -1, -1
        for document in range(2):
            yield folder, document, -1
            for page in range(2):
                yield folder, document, page


def advance(state, action):
    folder, document, page = state
    if action == "ret":
        return folder, max(0, document), (0 if document >= 0 and page < 0 else page)
    if action == "esc":
        return folder, (document if page >= 0 else -1), -1
    delta = {"up": -1, "down": 1}[action]
    if page >= 0:
        return folder, document, max(0, min(page + delta, 1))
    if document >= 0:
        return folder, max(0, min(document + delta, 1)), -1
    return max(0, min(folder + delta, 2)), -1, -1


def receipt(row, key):
    return (row["event"] == {"key": key, "hardware": QCODE[key]}
            and row["reports"] == [[key], []] and row["elapsed_us"] > 0)


def code(state):
    return "/".join(str(x + 1) for x in state if x >= 0)


def classify(state, key, target):
    if target == state:
        return "unchanged"
    if key == "esc":
        return "close_file" if state[2] >= 0 else "leave_folder"
    if key == "ret":
        return "open_file" if state[1] >= 0 else "enter_folder"
    return "turn_page" if state[2] >= 0 else "select"


def evidence(session, images, tones):
    arm = session["arm"]
    records = session["records"]
    schedule = list(run.schedule(arm))
    require(len(records) <= len(schedule) and (len(records) == len(schedule) or session["failure"]),
            "incomplete run without failure report")
    effects = {tuple(p["pair"]): p for p in session["effects"]}
    require(len(effects) == len(session["effects"]), "duplicate image pair")
    state, rows = START, []
    for i, (phase, index, key) in enumerate(schedule):
        target = advance(state, key)
        if phase == "test":
            require(state == list(states())[(index - 1) // 4], "incorrect test prefix")
        row = records[i] if i < len(records) else None
        valid = changed = False
        signals = {"pulse": [], "old": [], "pixels": 0}
        if row:
            require((row["phase"], row["index"], row["action"]) == (phase, index, key),
                    "unexpected physical order")
            before, after = row["before"], row["after"]
            signals = effects[before, after]
            changed = before != after
            valid = (receipt(row, key) and (i == 0 or before == records[i - 1]["after"])
                     and changed == (target != state) and changed == (signals["pixels"] > 0))
            for expected, image in ((state, before), (target, after)):
                pulses = session["tonic"][image]
                reference = images.setdefault(expected, image)
                prior = tones.setdefault(image, pulses)
                valid = valid and reference == image and prior == pulses
        rows.append({"arm": arm, "phase": phase, "index": index,
                     "from": code(state), "key": key, "target": code(target),
                     "function": classify(state, key, target), "valid": int(valid),
                     "visible": int(changed and valid), "pixels": signals["pixels"],
                     "pulse": len(signals["pulse"]), "old": len(signals["old"])})
        state = target
    return rows


def summary(arm, rows):
    valid = [r for r in rows if r["valid"]]
    entered = {r["target"] for r in valid if r["function"] == "enter_folder"}
    opened = {r["target"] for r in valid if r["function"] == "open_file"}
    visits = {r[k] for r in valid for k in ("from", "target")}
    pages = {s for s in visits if len(s.split("/")) == 3}
    return {"arm": arm, "n": len(rows), "valid": len(valid),
            "visible": sum(r["visible"] for r in rows), "states": len(visits),
            "folders": len(entered), "files": len(opened), "pages": len(pages),
            "valid_edges": len({(r["from"], r["key"]) for r in valid if r["visible"]}),
            "distinct_functions": len({r["function"] for r in valid if r["visible"]}),
            "detected": sum(int(r["pulse"] > 0) for r in valid if r["visible"])}


def analyze(data):
    require(data["sources"] == run.sources() and data["seed"] == run.SEED and
            data["threshold"] == run.room.THRESHOLD, "dependencies changed")
    require(tuple(s["arm"] for s in data["sessions"]) == run.ARMS, "wrong guests")
    images, tones, rows = {}, {}, []
    for session in data["sessions"]:
        rows += evidence(session, images, tones)
    totals = [summary(arm, [r for r in rows if r["phase"] == "main" and r["arm"] == arm])
              for arm in run.ARMS]
    uniform, reference = totals
    tests = [r for r in rows if r["phase"] == "test"]
    require(len(tests) == 84 and {(r["from"], r["key"]) for r in tests}
            == set(product(map(code, states()), run.KEYS)), "incomplete condition plan")
    keys = []
    for key in run.KEYS:
        group = [r for r in tests if r["key"] == key]
        keys.append({"key": key, "n": len(group), "valid": sum(r["valid"] for r in group),
                     "visible": sum(r["visible"] for r in group),
                     "unchanged": sum(r["valid"] and not r["visible"] for r in group),
                     "detected": sum(r["visible"] and bool(r["pulse"]) for r in group)})
    states_table = []
    for state in states():
        group = [r for r in tests if r["from"] == code(state)]
        states_table.append({"state": code(state), "screen": images.get(state),
                             "actions": sum(r["visible"] for r in group),
                             **{r["key"]: r["target"] if r["valid"] else "" for r in group}})
    complete = all(not s["failure"] for s in data["sessions"]) and all(r["valid"] for r in rows)
    valid = [r for r in tests if r["valid"]]
    changed = sum(r["visible"] for r in valid)
    detected = sum(int(r["pulse"] > 0) for r in valid if r["visible"])
    false = sum(int(r["pulse"] > 0) for r in valid if not r["visible"])
    patterns = len({tuple(map(tuple, p)) for p in tones.values()})
    carriers = len({frozenset(address for _, address in p) for p in tones.values()})
    gate = {
        "complete": complete, "planned": len(rows), "valid": sum(r["valid"] for r in rows),
        "screens": len(tones), "tonic": patterns, "active_address_sets": carriers,
        "visible_tests": changed, "detected_tests": detected, "false_tests": false,
        "sensor_passed": complete and patterns >= 18 and 10 * detected >= 9 * changed and false == 0,
        "physical_passed": complete and len(tones) == len(images) == 21
        and all(0 < k["visible"] < 21 for k in keys)
        and reference["visible"] == 64 and reference["files"] == 6 and reference["pages"] == 12
        and uniform["visible"] <= 52,
    }
    tables = {"trials.csv.gz": rows, "summary.csv": totals, "tests.csv": tests,
              "keys.csv": keys, "states.csv": states_table}
    if complete and len(tones) == len(images) == 21:
        edges = {(r["from"], r["key"]): r["target"] for r in tests}
        tables["uniform_expectation.csv"] = [uniform_table(edges, code(START), 64)]
    return tables, gate


def replay(data, root):
    for session in data["sessions"]:
        folder = root / session["arm"]
        rows = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
        require(rows == session["records"], "journal differs")
        signals = run.sensors(folder / "frames", rows)
        require(all(session[key] == value for key, value in signals.items()), "native pulses changed")
        print(session["arm"], len(rows), "confirmed inputs and exact sensor replay")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify", "replay"))
    parser.add_argument("--private", type=Path)
    opt = parser.parse_args()
    saved = runner.load(run.ARCHIVE)
    tables, gate = analyze(saved)
    if opt.command == "write":
        for name, rows in tables.items():
            write(run.RESULTS / name, rows)
        runner.save(run.RESULTS / "gate.json", gate)
    else:
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (run.RESULTS / name).read_bytes(), "changed " + name)
            require(gate == runner.load(run.RESULTS / "gate.json"), "changed criteria")
        if opt.command == "replay":
            require(opt.private is not None, "private RGB directory required")
            replay(saved, opt.private)
    print(gate, tables["summary.csv"])


if __name__ == "__main__":
    main()
