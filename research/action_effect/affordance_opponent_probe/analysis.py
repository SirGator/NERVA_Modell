"""Reconstruct choices and first-arrival evidence outside the network."""

import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import fixture, study


KEYS = fixture.KEYS
COMPARISONS = (*study.CONDITIONS[1:], "frozen")
CONTROLS = (*COMPARISONS, *fixture.VIEWS[1:])


def action(reply):
    times = reply["quorum_us"]
    require(len(times) == 4, "incomplete motor times")
    candidates = sorted((t, i) for i, t in enumerate(times) if t is not None)
    if not candidates or (len(candidates) >= 2 and candidates[1][0] - candidates[0][0] < 50):
        winner = "wait"
    else:
        winner = candidates[0][1]
    require(reply["action"] == winner, "winner disagrees with motor quorum")
    return winner


def decision(reply, ports, outgoing, p, q, r, physical, arm):
    """No model sees outgoing, p, q or r. A valid swap requires both winners."""
    back = ports.index(outgoing[q, p][0])
    ahead = ports.index(outgoing[q, r][0])
    winner = action(reply)
    key = ports[winner] if winner != "wait" else "wait"
    destination = q if key == "wait" else physical[q, key][0]
    prepared = reply["prepared_us"]
    forecasts = reply["forecast"]
    brakes = reply["opponent_us"]
    motor = reply["quorum_us"]
    require(len(prepared) == len(brakes) == len(forecasts) == 4, "missing opponent events")
    cutoff = min((t for t in motor if t is not None), default=43_000)

    def before(port):
        return {address for t, address in forecasts[port] if t < cutoff}

    def expected(port):
        return {i for t, i in physical[q, ports[port]][1]}

    def precedes(port):
        return (prepared[port] is not None and prepared[port] < cutoff and
                any(prepared[port] <= t < cutoff for t, i in forecasts[port]))

    qualified = all(precedes(i) for i in (back, ahead))
    exact = all(before(i) == expected(i) for i in (back, ahead))
    signal = brakes[back] is not None and brakes[back] < cutoff
    no_positive = not any(before(i) for i in range(4))
    return {"arm": arm, "action": key, "success": int(destination == r), "effective": int(destination != q),
            "back": int(destination == p), "wait": int(key == "wait"),
            "inactive_key": int(key != "wait" and destination == q),
            "third_exit": int(destination not in (p, q, r)), "qualified": int(qualified),
            "exact_support": int(exact), "return_signal": int(signal),
            "witness": int(destination == r and qualified and signal),
            "no_positive": int(no_positive), "back_port": back, "ahead_port": ahead,
            "back_forecast": len(before(back)), "ahead_forecast": len(before(ahead)),
            "back_opponent_us": brakes[back], "ahead_opponent_us": brakes[ahead],
            "back_quorum_us": motor[back], "ahead_quorum_us": motor[ahead]}


def pair_totals(trials):
    groups = {}
    for trial in trials:
        index = tuple(trial[k] for k in ("seed", "panel", "q", "arm"))
        groups.setdefault(index, []).append(trial)
    rows = []
    for (seed, panel, q, arm), pair in groups.items():
        require(len(pair) == 2 and {t["direction"] for t in pair} == {0, 1}, "unpaired probe")
        row = {"seed": seed, "panel": panel, "q": q, "arm": arm,
               "choice_change": int(pair[0]["action"] != pair[1]["action"])}
        for name in ("success", "qualified", "exact_support", "return_signal", "witness"):
            row[name] = int(all(t[name] for t in pair))
        for name in ("effective", "back", "wait", "inactive_key", "third_exit", "no_positive"):
            row[name] = sum(t[name] for t in pair)
        require(row["effective"] + row["wait"] + row["inactive_key"] == 2,
                "decision denominator changed")
        rows.append(row)
    return rows


def by_start(pairs, seeds):
    output = []
    for seed, arm, panel in product(seeds, ("intact", *CONTROLS), ("twin", "new", "repeat")):
        subset = [r for r in pairs if r["seed"] == seed and r["arm"] == arm and
                  (r["panel"] == panel or (panel == "new" and r["panel"] == "twin" and r["q"] != "3"))]
        require(len(subset) == {"twin": 8, "new": 7, "repeat": 4}[panel], "missing center")
        tally = Counter()
        for row in subset:
            tally.update({k: v for k, v in row.items() if k not in ("seed", "panel", "q", "arm")})
        output.append({"seed": seed, "arm": arm, "panel": panel,
                       "pairs": len(subset), "directions": len(subset) * 2, **tally})
    return output


def gates(grouped):
    starts = {r["seed"] for r in grouped}
    require(starts == set(fixture.SEEDS), "incomplete series")
    scores = {(r["seed"], r["arm"], r["panel"]): r for r in grouped}
    require(len(scores) == len(grouped), "duplicate condition")
    wins = sum(all(scores[seed, "intact", "twin"]["success"] > scores[seed, ctrl, "twin"]["success"]
                   for ctrl in COMPARISONS) for seed in starts)
    medians = {panel: median(scores[s, "intact", panel]["witness"] for s in starts)
               for panel in ("twin", "new", "repeat")}
    return {"starts": len(starts), "wins_over_all": wins, "median_witnessed_pairs": medians,
            "passed": wins >= 5 and medians["twin"] >= 4 and medians["repeat"] >= 2}


def aggregate(grouped):
    totals = {}
    for row in grouped:
        key = row["arm"], row["panel"]
        totals.setdefault(key, Counter()).update(
            {k: v for k, v in row.items() if k not in ("seed", "panel", "arm")})
    return [{"arm": arm, "panel": panel, **counts} for (arm, panel), counts in totals.items()]


def evidence_rows(seed, pair, record, data):
    measured, maps, states, routes, *_ = data
    ports = study.binding(seed)
    trials = []
    for d, (p, q, r) in enumerate(pair.directions()):
        for arm in ("intact", *CONTROLS):
            group = "frozen" if arm == "frozen" else "learned"
            condition = "intact" if arm == "frozen" else arm
            view = arm if arm in fixture.VIEWS else "original"
            reply = record[group]["outputs"][f"{condition}-{d}"]
            traced = [maps[view][origin] for origin in (p, q, r)]
            values = decision(reply, ports, routes[view], *traced, measured[view][2], arm)
            intact = record[group]["outputs"][f"intact-{d}"]
            values.update(unchanged_forecast=int(reply["forecast"] == intact["forecast"]),
                          active_trace=len(reply["trace_latches"]),
                          back_matches=len(reply["matches"][values["back_port"]]),
                          ahead_matches=len(reply["matches"][values["ahead_port"]]))
            trials.append({"seed": seed, "panel": pair.panel, "direction": d, "p": states[p],
                           "q": states[q], "r": states[r], "view": view, **values})
    return trials


def controls_for(seed, pair, record, data):
    measured, _, states, _, *_ = data
    ports = study.binding(seed)
    q = pair.center
    physical = measured["original"][2]
    control = []
    for group in study.ARMS:
        outputs = record[group]["outputs"]
        for tag in ("before", "after_wait", "intact-0", "intact-1"):
            reply = outputs[tag]
            winner = action(reply)
            key = ports[winner] if winner != "wait" else "wait"
            end = physical[q, key][0] if key != "wait" else q
            control.append({"seed": seed, "panel": pair.panel, "q": states[q], "arm": group, "probe": tag,
                            "positive_ports": sum(bool(f) for f in reply["forecast"]), "action": key,
                            "wait": int(key == "wait"), "effective": int(end != q),
                            "ineffective_key": int(key != "wait" and end == q)})
    return control


def score_records(seed, data, batch):
    records = {(r["center"], r["arm"]): r for r in batch}
    trials, absent, ranks = [], [], []
    expected = {(pair.center, arm) for pair in study.centers(data) for arm in study.ARMS}
    require(len(records) == len(batch) and set(records) == expected, "incomplete starting cohort")
    for pair in study.centers(data):
        runs = {arm: records[pair.center, arm] for arm in study.ARMS}
        for arm, record in runs.items():
            check_record(seed, pair, arm, record, data)
        require(runs["learned"]["outputs"]["before"] == runs["frozen"]["outputs"]["before"],
                "different initial probes")
        trials.extend(evidence_rows(seed, pair, runs, data))
        absent.extend(controls_for(seed, pair, runs, data))
        ranks.append(priority(seed, pair, runs["learned"], data))
    return trials, absent, ranks


def absent_totals(control):
    totals = {}
    for row in control:
        key = (row["arm"], row["probe"].split("-")[0])
        t = totals.setdefault(key, Counter())
        no_signal = not row["positive_ports"]
        t.update(n=1, no_positive=int(no_signal), wait=int(no_signal and row["wait"]),
                 ineffective_key=int(no_signal and row["ineffective_key"]),
                 effective=int(no_signal and row["effective"]))
    return [{"arm": arm, "probe": probe, **counts} for (arm, probe), counts in totals.items()]


def addresses(trials):
    """Descriptive input-to-forecast stability and intervention effect at fixed Q."""
    totals = {}
    for trial in trials:
        key = trial["arm"], trial["panel"]
        counts = totals.setdefault(key, Counter())
        counts.update(n=1)
        for field in ("success", "return_signal", "effective", "exact_support", "unchanged_forecast",
                      "active_trace", "back_forecast", "back_matches", "ahead_forecast", "ahead_matches"):
            counts[field] += trial[field]
    return [{"arm": arm, "panel": panel, **counts} for (arm, panel), counts in totals.items()]


def aggregate_results():
    data = fixture.fixtures()
    sources = study.sources()
    trials, quiet, priority_rows, training = [], [], [], []
    binaries = set()
    for seed in fixture.SEEDS:
        bundle = runner.load(study.archive(seed))
        require(bundle["sources"] == sources, "input drift")
        binaries.add(bundle["host"])
        selected, controls, ranks = score_records(seed, data, bundle["records"])
        trials.extend(selected)
        quiet.extend(controls)
        priority_rows.extend(ranks)
        for record in bundle["records"]:
            exposures = [r for tag, r in record["outputs"].items() if tag.startswith("acquire-")]
            training.append({"seed": seed, "q": data[2][record["center"]], "arm": record["arm"],
                             "experiences": len(exposures),
                             "copies": sum(len(r["copy"]) for r in exposures),
                             "visible": sum(bool(r["sensory"]) for r in exposures),
                             "sensed": sum(len(r["sensory"]) for r in exposures),
                             "changes": sum(r["changes"] for r in exposures)})
    require(len(binaries) == 1, "more than one native revision")
    pairs = pair_totals(trials)
    summary = by_start(pairs, fixture.SEEDS)
    return ({"topology.csv": data[-1], "responses.csv.gz": trials, "pairs.csv": pairs, "seeds.csv": summary,
             "summary.csv": aggregate(summary), "priority.csv": priority_rows,
             "acquisition.csv": training, "availability.csv": quiet, "absence.csv": absent_totals(quiet),
             "addresses.csv": addresses(trials)},
            {"binary": binaries.pop(), **gates(summary)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    tables, result = aggregate_results()
    with TemporaryDirectory() as work:
        for name, rows in tables.items():
            path = fixture.OUT / name
            if args.command == "write" and name != "topology.csv":
                write(path, rows)
            else:
                rebuilt = Path(work) / name
                write(rebuilt, rows)
                require(path.read_bytes() == rebuilt.read_bytes(), "changed table: " + name)
    gate_file = fixture.OUT / "gates.json"
    if args.command == "write":
        runner.save(gate_file, result)
    else:
        require(runner.load(gate_file) == result, "gate comparison changed")
    print(result)


def priority(seed, pair, learned, data):
    """Check the conditional rank ceiling without changing the registered denominator."""
    ports = study.binding(seed)
    q = pair.center
    keys = [data[3]["original"][q, p][0] for p in (pair.left, pair.right)]
    outputs = learned["outputs"]
    cut = [outputs[f"cut-{d}"]["quorum_us"] for d in (0, 1)]
    learned = [outputs[f"intact-{d}"] for d in (0, 1)]
    available = cut[0] == cut[1] and None not in cut[0] and len(set(cut[0])) == 4
    if available:
        times = sorted(cut[0])
        available = all(b - a >= 50 for a, b in zip(times, times[1:]))
    rank = [ports[i] for i in sorted(range(4), key=cut[0].__getitem__)] if available else []
    rank_ok = int(set(keys) == set(rank[:2])) if rank else None
    selective = 0
    delay = []
    for direction, key in enumerate(keys):
        target = ports.index(key)
        new, old = learned[direction]["quorum_us"], cut[direction]
        others = [i for i in range(4) if i != target]
        latency = new[target] - old[target] if new[target] is not None and old[target] is not None else None
        delay.append(latency)
        selective += int(available and all(new[i] == old[i] for i in others) and
                         (new[target] is None or new[target] >= min(old[i] for i in others) + 50)
                         and (latency is None or latency > 0))
    changed = int(all(action(reply) == ports.index(keys[1 - d]) for d, reply in enumerate(learned)))
    if selective == 2:
        require(changed == rank_ok, "selective delay contradicts observed rank")
    return {"seed": seed, "panel": pair.panel, "q": data[2][q], "left": keys[0], "right": keys[1],
            "priority": "/".join(rank), "top_two": rank_ok, "selective": selective, "success": changed,
            "left_delay_us": delay[0], "right_delay_us": delay[1]}


def verify_receipt(payload, response, n, frozen=False):
    """The afferent refractory period admits the first spike on each sensory address."""
    port = payload["motor"]
    expected = [] if port == "wait" else [[46_000, port]]
    require(response["op"] == payload["op"] and response["motor"] == port and
            response["opportunity"] == n and response["copy"] == expected, "motor receipt mismatch")
    first = {}
    for at, address in payload["pulses"]:
        first.setdefault(address, at)
    sensory = sorted([49_000 + t, a] for a, t in first.items())
    require(sorted(response["sensory"]) == sensory, "physical input did not reach sensory activity")
    require(not frozen or not response["changes"], "frozen control changed weights")


def verify_probe(payload, reply, n):
    action(reply)
    copy = payload["trace_motor"]
    require(reply["opportunity"] == n and reply["changes"] == 0, "test state changed")
    require(reply["trace_copy"] == ([] if copy == "wait" else [[1, copy]]),
            "previous motor copy does not match the trace")
    events = [*reply["matches"], *reply["forecast"], reply["trace_latches"]]
    require(all(0 < t <= 43_000 and 0 <= a < 384 for batch in events for t, a in batch),
            "invalid forecast or trace spike")
    require(len(reply["matches"]) == len(reply["forecast"]) == 4, "missing port")
    trace = {i for t, i in reply["trace_latches"]}
    expected = {i for t, i in payload["trace"]} if copy != "wait" else set()
    require(trace == expected, "altered receptor support on predecessor copy")
    for forecast, matches in zip(reply["forecast"], reply["matches"], strict=True):
        require({i for t, i in matches} <= {i ^ 1 for i in trace} & {i for t, i in forecast},
                "comparison without opposite signed evidence")
    require(all(t is None or 0 < t <= 43_000 for k in ("prepared_us", "opponent_us", "quorum_us")
                for t in reply[k]), "invalid native delay")


def check_record(seed, pair, arm, record, data):
    require((record["seed"], record["center"], record["arm"], record["binding"]) ==
            (seed, pair.center, arm, study.binding(seed)), "study pairing mismatch")
    inputs = dict(study.requests(seed, pair, arm, data))
    outputs = record["outputs"]
    require(record["inputs"] == {tag: runner.digest(req) for tag, req in inputs.items()}
            and set(outputs) == set(inputs), "different episode sequence or incomplete replies")
    require(outputs["repeat_anchor"] == outputs["intact-0"], "fork changed later probe")
    for tag, payload in inputs.items():
        reply = outputs[tag]
        require(reply["op"] == payload["op"], "wrong receipt")
        if reply["op"] == "init":
            require(reply["ports"] == 4 and reply["frame_us"] == 64_000 and reply["read_us"] == 43_000
                    and reply["cells"] == 11157 and reply["contacts"] == 1206544, "incompatible graph")
        elif reply["op"] == "experience":
            verify_receipt(payload, reply, int(tag.split("-")[1]), arm == "frozen")
        else:
            verify_probe(payload, reply, 1 if tag == "before" else 33)
    if arm == "learned":
        for d in (0, 1):
            intact, cut = (outputs[f"{ctrl}-{d}"] for ctrl in ("intact", "cut"))
            for k in ("forecast", "opponent_us", "trace_copy", "trace_latches", "matches", "prepared_us"):
                require(intact[k] == cut[k], "motor lesion changed upstream activity")


if __name__ == "__main__":
    main()
