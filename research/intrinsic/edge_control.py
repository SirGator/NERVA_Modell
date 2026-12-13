"""H258. Check competing learned proposals and motor responses on the common H257 prefixes."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import shift_control as control
from .anticipation_study import header
from .audit import require
from .hundred import budget, process
from .hundred_controls import memory_limit
from .prediction_prefix import motor
from .sequence_origin import archive
from .terminal_audit import N, PORTS, TICKS

PAIRS = (("Brinxx", "Ymint"), ("Brinxy", "Ymint"), ("Brinyy", "Xmint"),
         ("Brinyx", "Xmint"), ("Brinax", "Ymint"), ("Brinay", "Xmint"))
TASKS = (43, 44, 44, 43, 44, 43, 43, 44, 43, 44, 44, 43)
OUTPUTS = (*PORTS, "quiet")
digest = journal.fingerprint


def contacts(binding):
    """Output labels are motor ports in the checkpoint, never task answers."""
    result = []
    for unit in binding["units"]:
        weights = unit["weights"]
        require(len(weights) == len(OUTPUTS) and all(w in (0, 1, 2) for w in weights),
                "unknown contact weights")
        result.append([p for p,w in zip(OUTPUTS, weights, strict=True) if w == 2])
    return result


def proposals(event, outputs):
    """All groups must match at zero to be a fixed-location candidate."""
    detected = []
    for item in event["offsets"]:
        index, shifts = item["unit"], item["offsets"]
        require(0 <= index < len(outputs) and len(shifts) == 3 and all(shifts), "unknown unit or group")
        detected.append(dict(item, signals=outputs[index], fixed=all(0 in group for group in shifts)))
    require(len({u["unit"] for u in detected}) == len(detected), "repeated unit")
    for key in ("recorded", "replay"):
        selected = [u for u in detected if key == "recorded" or u["fixed"]]
        active = {signal for u in selected for signal in u["signals"]}
        side = event[key]
        require(side["hits"] == len(selected) and side["quiet"] == ("quiet" in active)
                and side["proposed"] == [p for p in PORTS if p in active],
                "learned outputs or fixed-location matches differ")
    return detected


def roots(row, replay, same_history):
    """Keep the original tick counts, timing and ties, with arrivals separate from relay spikes."""
    result = {}
    for key, net in (("recorded", row["net"]), ("replay", replay)):
        rank = motor(net, row["executed"], net["prediction"]["relay"])
        gate = [b["inhibition"] for b in net["bins"]]
        require(gate == [int(net["quiet"]["connected"])]*TICKS, "inconsistent inhibition")
        result[key] = dict(channels=rank, inhibit=gate,
                           impulses=sum(c["count"] for c in rank.values()),
                           arrivals=sum(c["arrivals"] for c in rank.values()),
                           relay=sum(len(c["relay"]) for c in rank.values()))
    a, b = (result[k]["channels"] for k in ("recorded", "replay"))
    equal = all(a[p]["core"] == b[p]["core"] for p in PORTS)
    require(equal or not same_history, "core arrivals changed before effective intervention")
    result["same_arrivals"] = equal
    result["changed_ports"] = [p for p in PORTS if a[p]["spikes"] != b[p]["spikes"]]
    return result


def replay(batch, query, outputs):
    """Inspect only the window prefix admitted by the same stopping rule as H256."""
    received = []
    def capture(sensor, previous):
        net = query(sensor, previous)
        received.append(net)
        return net
    trial = control.prefix(batch, capture, shifted_guest=True)
    first = trial["first"]
    require(len(received) == trial["windows"], "hidden suffix")
    for event, net in zip(trial["events"], received, strict=True):
        j = event["slot"]
        event["units"] = proposals(event, outputs)
        if j in (9, 10, first["choice"], first["drive"], first["spikes"]):
            before = first["drive"] is None or j <= first["drive"]
            event["motor"] = roots(batch[j], net, before)
    return trial


def verify_case(trial, state, report, rows, course):
    pair, task = PAIRS[trial//2], TASKS[trial]
    canonical = 38 if task == 43 else 40
    expected = pair[1][0].lower() if task == 43 else pair[0][-1]
    require((report["trial"], report["episode"], tuple(report["pair"]), report["task"],
             report["canonical"], report["spaces"], report["expected"]) ==
            (trial, trial, pair, task, canonical, 0, expected), "wrong case")
    require((state["arm"], state["part"], state["first"], state["count"], state["previous"],
             state["binary"], state["before"], state["old"], state["tick"], state["save"]) ==
            ("joined", trial, 17*trial, 17, [], "joined", course, "course.nvm", control.START,
             f"tests/states/joined-{trial}.nvm"), "checkpoint provenance")
    batch = rows[17*trial:17*(trial+1)]
    require(len(batch) == 17 and all(
        (r["trial"], r["episode"], r["arm"], r["slot"], r["task"], r["net"]["start"], r["net"]["end"]) ==
        (trial, trial, "joined", j, 8 if j < 9 else task, (control.START+j*TICKS)*10000+1,
         (control.START+(j+1)*TICKS)*10000) for j,r in enumerate(batch)), "task timeline")
    return batch


def summary(trials):
    reached = [t["events"][10] for t in trials if t["windows"] >= 11]
    conflict = [e for e in reached if e["recorded"]["quiet"] and e["recorded"]["proposed"]]
    return dict(reached=len(reached), competing=len(conflict),
                reached_but_no_conflict=len(reached)-len(conflict),
                both_inhibited=sum(e["recorded"]["inhibition"] and e["replay"]["inhibition"]
                                   for e in conflict),
                changed_at_ten=sum(e["changes"]["choice"] for e in reached),
                key_to_pause=sum(bool(e["sent"]) and not e["alternative"] for e in conflict),
                repeated=sum(e["copy"] == e["sent"] and bool(e["sent"]) for e in conflict))


def run(parent, tmp):
    guest, old = parent/"H257", parent/"H252"
    current = control.identity(parent,"H257")
    model = control.identity(parent,"H252")
    build = control.identity(parent,"H254")
    require(current["artifacts"]["joined"] == build["artifacts"]["joined"] != model["artifacts"]["joined"]
            and current["reference"] == digest(parent/"H254/study.json"), "unexpected observer pair")
    states, audit, rows = archive(guest, "tests")
    cases = audit["arms"]["joined"]["trials"]
    require(len(states) == len(cases) == audit["trials"] == 12 and len(rows) == audit["windows"] == 204
            and audit["manifest_sha256"] == digest(guest/"tests/meta.json"), "recording coverage")
    binary, start = old/"joined", old/"course.nvm"
    outputs = contacts(header(start)["binding"])
    require(len(outputs) == 16 and sum(map(len, outputs)) == 16, "wrong H248 layer")
    frame, save = tmp/"sensor.ppm", tmp/"replayed.nvm"
    trials, peak = [], 0
    for j,(state,label) in enumerate(zip(states,cases,strict=True)):
        batch = verify_case(j,state,label,rows,model["parent"]["sha256"])
        require(digest(binary) == model["artifacts"]["joined"] and digest(start) == state["before"]
                and digest(guest/state["save"]) == state["after"] == audit["endpoints"][state["save"]]["sha256"],
                "changed files")
        check = budget(tmp, N, model["dims"], peak)
        with process(binary, N, start, save, expected_tick=control.START) as (info, query):
            def observe(sensor, pending):
                journal.restore_frame(guest/"tests", sensor, frame)
                return query(frame, pending)
            detail = replay(batch, observe, outputs)
        require(info["peak"] < check["reserve"], "unexpected memory peak")
        peak = max(peak, info["peak"])
        complete = detail["first"]["choice"] is None
        endpoint = digest(save)
        save.unlink()
        trials.append(dict(trial=j, pair=label["pair"], task=label["task"], expected=label["expected"],
                           recorded_state=state["after"], replay_state=endpoint, both=label["both"],
                           same_end=endpoint == state["after"] if complete else None, **detail))
        print(j, detail["windows"], detail["first"], flush=True)
    return dict(protocol="H258", plan=digest(Path(__file__).with_name("H258.md")),
                source=digest(Path(__file__)), prefix=digest(Path(control.__file__)),
                study=digest(guest/"study.json"), audit=digest(guest/"tests/audit.json"),
                course=digest(start), recorded=digest(guest/"joined"), observer=digest(binary),
                peak=peak, windows=sum(t["windows"] for t in trials),
                slot10=summary(trials), trials=trials)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    parent = cli.parse_args().archive.resolve()
    memory_limit(100_000_000)
    out = parent/"H258"
    out.mkdir(exist_ok=True, mode=0o700)
    path = out/"results.json"
    require(not out.is_symlink() and not path.exists() and not path.is_symlink(), "private output")
    with TemporaryDirectory(dir=out) as name:
        result = run(parent, Path(name))
    with path.open("x") as handle:
        handle.write(journal.compact(result))
    print(path.name, result["slot10"], digest(path))
