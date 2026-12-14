"""One-window motor interventions on the recorded Debian error histories."""

import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import debian_development as lab, regional_choice as motor, tolerance_build, tolerance_control
from .anticipation_study import header
from .audit import require
from .hundred import process
from .hundred_audit import exact
from .terminal_audit import N, PORTS


def load(folder):
    independent = folder / "audit.json"
    meta = json.loads((folder / "meta.json").read_text())
    audit = json.loads(independent.read_text())
    require(meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder / "journal.jsonl"), "changed observations")
    with (folder / "journal.jsonl").open() as stream:
        rows = [json.loads(line) for line in stream]
    require(len(rows) == len(audit["results"])*lab.WINDOWS, "incomplete audited trials")
    return meta, audit, rows


def mechanism(origin, folder):
    independent = folder / "audit.json"
    meta, audit, rows = load(folder)
    binary = origin / "H274/retinal_motor"
    manifest = json.loads((binary.parent / "choices.json").read_text())
    require(manifest["program"] == journal.fingerprint(binary) and manifest["native"] == journal.fingerprint(motor.SRC),
            "changed motor implementation")
    course = origin / "H275/course.nvm"
    verify = tolerance_build.verify(course.parent)
    require(verify["artifacts"] == meta["inputs"], "changed H275 configuration")
    limits = json.loads((course.parent / "limits.json").read_text())["limits"]
    state = header(course)
    initial = {k: state[k] for k in ("tick", "motor")}
    results = []
    with motor.engine(binary) as engine:
        for result in audit["results"]:
            i = result["trial"]
            batch = rows[i*lab.WINDOWS:(i+1)*lab.WINDOWS]
            intended = [dict(row, sent=row["intended"]) for row in batch]
            trial = motor.Trial(engine, initial, intended)
            measured = trial.compute(tuple(trial.actual))
            motor.validate(measured, tolerance_control.record([r["net"] for r in batch], intended, 0, limits))
            if not result["applied"]:
                continue
            probe, = [row["slot"] + 1 for row in batch if row["applied"]]
            target = {"omit-command": "s", "substitute-copy": "backspace", "pass-no-copy": None}.get(
                result["arm"], result["expected"])
            enabled, inhibited = trial.actual[probe]
            observed_net = batch[probe]["net"]
            binding = [PORTS[index] for index in observed_net["binding"]["fired"]]
            if observed_net["binding"]["quiet"]:
                binding.append("quiet")
            require(motor.drive(observed_net, binding, False) == trial.actual[probe], "different recorded drive")
            without_local = dict(observed_net, local=dict(observed_net["local"], fired=[]))
            tests = {"disinhibited": (enabled, False),
                     "without_binding": motor.drive(observed_net, [], False),
                     "without_local": motor.drive(without_local, binding, False),
                     "without_prediction": motor.drive(observed_net, binding, True)}
            outputs = {}
            for name, effect in tests.items():
                trace = trial.compute(tuple(trial.actual[:probe]) + (effect,))
                require(len(trace) == probe + 1, "unexpected change before intervention")
                outputs[name] = trace[-1]["sent"]
            results.append(dict(trial=i, arm=result["arm"], probe=probe, needed=target, inhibited=inhibited,
                                observed=measured[probe]["sent"], **outputs,
                                input_candidates=[PORTS[index] for index in enabled],
                                visual_candidates=[PORTS[index] for index in observed_net["binding"]["fired"]]))
    counts = Counter(result["arm"] for result in results)
    summary = {}
    for arm, total in counts.items():
        group = [r for r in results if r["arm"] == arm]
        correct = [r for r in group if r["needed"] and r["observed"] == [r["needed"]]]
        summary[arm] = dict(total=total, inhibited=sum(r["inhibited"] for r in group),
                            useful_after_release=sum(bool(r["needed"]) and r["observed"] != [r["needed"]]
                                                     and r["disinhibited"] == [r["needed"]] for r in group),
                            correct_now=len(correct),
                            lost_without_binding=sum(r["without_binding"] != r["observed"] for r in correct),
                            lost_without_prediction=sum(r["without_prediction"] != r["observed"] for r in correct),
                            quiet_without_local=sum(bool(r["observed"]) and not r["without_local"] for r in group))
    journal.store(folder / "motor-control.json", dict(summary=summary, results=results,
                  audit=journal.fingerprint(independent), motor=journal.fingerprint(binary)))
    print(summary, flush=True)


def replay(origin, folder):
    meta, audit, rows = load(folder)
    model = origin / "H275"
    require(tolerance_build.verify(model)["artifacts"] == meta["inputs"], "changed model inputs")
    selected = {}
    for result in audit["results"]:
        selected.setdefault(result["arm"], result["trial"])
    results = []
    with TemporaryDirectory() as temp:
        sensor = Path(temp) / "sensor.ppm"
        for arm, i in selected.items():
            batch = rows[i*lab.WINDOWS:(i+1)*lab.WINDOWS]
            with process(model / "joined", N, model / "course.nvm", expected_tick=lab.START) as (_, query):
                for row in batch:
                    journal.restore_frame(folder, row["sensor"], sensor)
                    require(exact(query(sensor, row["executed"]), row["net"]), "different neural output on replay")
            results.append(dict(arm=arm, trial=i, windows=len(batch)))
    journal.store(folder / "replay.json", dict(results=results, audit=journal.fingerprint(folder / "audit.json")))
    print(f"Replayed {sum(row['windows'] for row in results)} neural windows", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("origin", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--replay", action="store_true", help="repeat one recorded trial per intervention from its raw inputs")
    args = cli.parse_args()
    action = replay if args.replay else mechanism
    action(args.origin.resolve(), args.output.resolve())
