"""Check a growing journal on an independent unobserved model; never connect to the guest."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import time

from . import journal
from .serve import Log


def check(source, dest, timeout, split=None, carry_observer=None):
    os.umask(0o077)
    metadata = json.loads((source / "meta.json").read_text())
    if metadata["binary"] != journal.fingerprint():
        raise ValueError("use the recording's original model binary")
    if carry_observer is not None and not metadata.get("new_environment"):
        raise ValueError("an alternate source observer requires a model transfer")
    initial_model, initial_action, initial_limit = None, [], None
    if metadata["parent"]:
        parent = Path(metadata["parent"])
        if journal.fingerprint(parent / "meta.json") != metadata.get("parent_hash"):
            raise ValueError("changed model source")
        old = journal.validated(parent)
        journal.validate_transfer(metadata, old)
        initial_model = journal.native_input(parent, old, observer=carry_observer)
        initial_action = old["native"]["last_sent"]
        initial_limit = old["native"].get("last_blocked_motion")
    motor_rate = metadata.get("motor_homeostasis_input_rate")
    motor_limit = metadata.get("motor_homeostasis_current_limit", 0.0)
    motor_learning = metadata.get("motor_homeostasis_learning", False)
    motor_metaplasticity = metadata.get("motor_homeostasis_metaplasticity", False)
    if motor_rate is not None and initial_model is None:
        raise ValueError("a motor homeostasis replay requires the original starting checkpoint")
    resume_motor_homeostasis = motor_rate is not None and not metadata.get("new_environment")
    settings = dict(metadata["config"], bare=motor_rate is None, verify=False)
    n = metadata["observations"] if metadata.get("completed") else metadata["steps"] * len(metadata["apps"])
    if split is not None and not 0 < split < n:
        raise ValueError("the restart must occur inside the recording")
    dest.mkdir()
    log = Log(source / "journal.jsonl")
    started = time.monotonic()
    results = []
    def replay(query, frame, first, end):
        previous = None
        for i in range(first, end):
            deadline = time.monotonic() + timeout
            while log.count() <= i:
                if metadata.get("stop_markers"):
                    latest = json.loads((source / "meta.json").read_text())
                    if latest.get("completed") and latest.get("stop", {}).get("index") == i:
                        return
                if time.monotonic() > deadline:
                    raise TimeoutError("no complete record")
                time.sleep(0.25)
            row, = json.loads(log.range(i, i))
            if row["i"] != i:
                raise ValueError("gap in journal")
            if split is not None and row["executed"] != (results[-1]["sent"] if i else initial_action):
                raise ValueError("feedback is not the last physical action")
            blocked = row.get("blocked_feedback")
            if split is not None and blocked != (results[-1].get("blocked_motion") if i else initial_limit):
                raise ValueError("feedback is not the last physical travel limit")
            if previous != row["image"]:
                journal.restore_frame(source, row["image"], frame)
                previous = row["image"]
            observed = query(journal.observation(frame, row["executed"], blocked))
            mismatch = [field for field in ("keys", "motor", "start", "end") if observed[field] != row[field]]
            check = dict(i=i, input=row["image"], executed=row["executed"], sent=row.get("sent"),
                         mismatch=mismatch, observed=observed)
            if (metadata["config"].get("blocked_motion_inhibition") is not None
                    or metadata["config"].get("desktop_direction_regulation", False)):
                check.update(blocked_feedback=blocked, blocked_motion=row.get("blocked_motion"))
            results.append(check)
            journal.store(dest / "checks.json.gz", results)
            print(i, observed["model_us"], mismatch, flush=True)
            if mismatch:
                raise ValueError("unobserved replay changed")

    mid, end = dest/"split.nvm", dest/"end.nvm"
    verify_checkpoint = motor_rate is not None or (metadata.get("stop") and metadata.get("native"))
    save_initial = mid if split else end if verify_checkpoint else None
    with tempfile.TemporaryDirectory() as temp:
        frame = Path(temp) / "mirror.ppm"
        with journal.process(settings, load_model=initial_model, save_model=save_initial,
                             enable_visual_exposure=metadata.get("enabled_visual_exposure", False),
                             motor_homeostasis_input_rate=motor_rate,
                             motor_homeostasis_current_limit=motor_limit,
                             motor_homeostasis_learning=motor_learning,
                             motor_homeostasis_metaplasticity=motor_metaplasticity,
                             resume_motor_homeostasis=resume_motor_homeostasis) as (_, query, _):
            replay(query, frame, 0, split or n)
        restarted = split is not None and len(results) == split
        if restarted:
            with journal.process(settings, load_model=mid, save_model=end,
                                 motor_homeostasis_input_rate=motor_rate,
                                 motor_homeostasis_current_limit=motor_limit,
                                 motor_homeostasis_learning=motor_learning,
                                 motor_homeostasis_metaplasticity=motor_metaplasticity,
                                 resume_motor_homeostasis=motor_rate is not None) as (_, query, _):
                replay(query, frame, split, n)
    deadline = time.monotonic() + timeout
    while not json.loads((source / "meta.json").read_text()).get("completed"):
        if time.monotonic() > deadline:
            raise TimeoutError("no final metadata")
        time.sleep(0.25)
    final = journal.validated(source)
    ancestry = ("config", "binary", "parent", "parent_hash", "new_environment",
                "carried_model", "enabled_visual_exposure", "motor_homeostasis_input_rate",
                "motor_homeostasis_learning", "motor_homeostasis_metaplasticity",
                "motor_homeostasis_current_limit", "stop_markers")
    if any(final.get(key) != metadata.get(key) for key in ancestry):
        raise ValueError("source changed")
    for row, check in zip(journal.entries(source), results, strict=True):
        if (row["image"] != check["input"] or row["executed"] != check["executed"]
                or row.get("sent") != check["sent"]
                or row.get("blocked_feedback") != check.get("blocked_feedback")
                or row.get("blocked_motion") != check.get("blocked_motion")
                or any(row[k] != check["observed"][k] for k in ("keys", "motor", "start", "end"))):
            raise ValueError("source changed")
    report = dict(checked=len(results), elapsed=time.monotonic()-started,
                  journal=final["journal_sha256"], binary=final["binary"], settings=settings)
    if split or verify_checkpoint:
        original = journal.native_input(source, final)
        final_model = mid if split and not restarted else end
        if journal.fingerprint(final_model) != journal.fingerprint(original):
            raise ValueError("the mirror and the live save differ")
        report["final"] = journal.fingerprint(final_model)
    if restarted:
        report.update(split=split, intermediate=journal.fingerprint(mid))
    journal.store(dest / "report.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--timeout", type=float, default=900)
    parser.add_argument("--split", type=int, help="restart after N steps and require an identical final save")
    parser.add_argument("--carry-observer", type=Path, help="original program of the carried network")
    args = parser.parse_args()
    check(args.source, args.dest, args.timeout, args.split, args.carry_observer)
