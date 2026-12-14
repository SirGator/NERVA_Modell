"""Offline motor interventions and deterministic checkpoint replay on the Debian records."""

import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import regional_choice as motor, tolerance_build, tolerance_control
from .anticipation_study import header
from .audit import require
from .debian_development import HANDOVER, WINDOWS
from .hundred import process
from .hundred_audit import exact
from .terminal_audit import N, PORTS


def load(folder):
    meta = json.loads((folder / "meta.json").read_text())
    audit = json.loads((folder / "audit.json").read_text())
    require(journal.fingerprint(folder / "journal.jsonl") == meta["hashes"]["journal.jsonl"], "changed record")
    with (folder / "journal.jsonl").open() as log:
        rows = [json.loads(line) for line in log]
    return meta, audit, [rows[i:i+WINDOWS] for i in range(0, len(rows), WINDOWS)]


def start_state(origin, folder, i, result):
    return folder / "states" / f"{i-1:02d}.nvm" if result["carried"] else origin / "H275/course.nvm"


def controls(origin, folder, meta, audit, batches):
    binary = origin / "H274/retinal_motor"
    manifest = json.loads((binary.parent / "choices.json").read_text())
    require(manifest["program"] == journal.fingerprint(binary) and manifest["native"] == journal.fingerprint(motor.SRC),
            "changed isolated motor engine")
    limit_file = origin / "H275/limits.json"
    require(tolerance_build.verify(origin / "H275")["artifacts"]["limits.json"] == journal.fingerprint(limit_file),
            "changed prediction limits")
    limits = json.loads(limit_file.read_text())["limits"]
    results = []
    with motor.engine(binary) as engine:
        for i, (batch, result) in enumerate(zip(batches, audit["results"], strict=True)):
            checkpoint = start_state(origin, folder, i, result)
            require(journal.fingerprint(checkpoint) == meta["runs"][i]["before"], "changed start checksum")
            state = header(checkpoint)
            trial = motor.Trial(engine, {field: state[field] for field in ("tick", "motor")}, batch)
            binding = [[PORTS[p] for p in row["net"]["binding"]["fired"]]
                       + (["quiet"] if row["net"]["binding"]["quiet"] else []) for row in batch]
            observed = trial.replay(binding)
            motor.validate(observed, tolerance_control.record([r["net"] for r in batch], batch, 0, limits))
            cuts = dict(binding=trial.replay([[] for _ in batch]),
                        prediction=trial.replay(binding, cut=range(len(batch))),
                        binding_after_question=trial.replay(binding[:HANDOVER] + [[] for _ in batch[HANDOVER:]]),
                        prediction_after_question=trial.replay(binding, cut=range(HANDOVER, len(batch))))
            arms = {}
            for name, trace in cuts.items():
                last = len(trace) - 1
                same = all(trace[last][field] == observed[last][field] for field in ("sent", "inhibition"))
                require(not same or len(trace) == len(batch), "incomplete counterfactual prefix")
                arms[name] = dict(first_difference=None if same else last, windows=len(trace),
                                  prefix_retained=same, observed_success_retained=bool(same and result["passed"]),
                                  decision=trace[-1]["sent"], measured=observed[last]["sent"])
            results.append(dict(trial=i, group=result["group"], observed_passed=result["passed"], cuts=arms))
    counts = Counter(result["group"] for result in results)
    arms = ("binding", "prediction", "binding_after_question", "prediction_after_question")
    summary = {group: dict(total=total, observed_success=sum(r["observed_passed"] for r in results if r["group"] == group),
                           **{name: sum(r["cuts"][name]["observed_success_retained"] for r in results if r["group"] == group)
                              for name in arms}) for group, total in counts.items()}
    journal.store(folder / "components.json", dict(summary=summary, results=results,
                  motor=journal.fingerprint(binary), depends_on=journal.fingerprint(folder / "audit.json")))
    print(summary, flush=True)


def replay(origin, folder, meta, audit, batches):
    model = origin / "H275/joined"
    require(meta.get("observer", meta["archive"]["joined"]) == journal.fingerprint(model), "changed model program")
    selected = [i for i, r in enumerate(audit["results"]) if r["carried"]] or [0]
    results = []
    with TemporaryDirectory() as temp:
        temp = Path(temp)
        for i in selected:
            record = meta["runs"][i]
            checkpoint = start_state(origin, folder, i, audit["results"][i])
            output = temp / f"{i}.nvm"
            screen = temp / "sensor.ppm"
            require(journal.fingerprint(checkpoint) == record["before"], "changed start checkpoint")
            with process(model, N, checkpoint, output, expected_tick=record["start"]) as (_, query):
                for row in batches[i]:
                    journal.restore_frame(folder, row["sensor"], screen)
                    require(exact(query(screen, row["executed"]), row["net"]), "different outputs on replay")
            require(journal.fingerprint(output) == record["after"], "different end checkpoint on replay")
            results.append(dict(trial=i, windows=len(batches[i]), start=record["before"], end=record["after"]))
    journal.store(folder / "replay.json", dict(results=results, depends_on=journal.fingerprint(folder / "audit.json")))
    print(f"Replayed {len(results)} trials with byte-identical checkpoints", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("controls", "replay"))
    parser.add_argument("origin", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    folder = args.output.resolve()
    {"controls": controls, "replay": replay}[args.stage](args.origin.resolve(), folder, *load(folder))
