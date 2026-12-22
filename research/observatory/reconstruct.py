"""Reconstruct a model at a verified interior point of a desktop journal."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

from . import journal


def reconstruct(source, branch, output, windows):
    os.umask(0o077)
    if windows <= 0:
        raise ValueError("use a positive number of observation windows")
    source, branch, output = (folder.resolve() for folder in (source, branch, output))
    old = journal.validated(source)
    current = json.loads((branch / "meta.json").read_text())
    source_hash = journal.fingerprint(source / "meta.json")
    if (current.get("parent") != str(source) or current.get("parent_hash") != source_hash
            or current.get("new_environment") or current["binary"] != old["binary"]
            or current["config"] != old["config"] or current["mode"] != old["mode"]
            or current.get("motor_homeostasis_input_rate") != old.get("motor_homeostasis_input_rate")
            or current.get("motor_homeostasis_current_limit") != old.get("motor_homeostasis_current_limit")
            or current.get("motor_homeostasis_learning") != old.get("motor_homeostasis_learning")
            or current.get("motor_homeostasis_metaplasticity") != old.get("motor_homeostasis_metaplasticity")
            or current.get("display_awake") != old.get("display_awake")):
        raise ValueError("expected an unchanged continuation of the source checkpoint")
    start = journal.native_input(source, old)
    config = dict(old["config"], bare=False, verify=False)
    output.mkdir(mode=0o700, parents=True)
    end = output / "model.nvm"
    offset = old["native"]["offset"]
    blocked = old["native"].get("last_blocked_motion")
    motor_rate = old.get("motor_homeostasis_input_rate")
    motor_limit = old.get("motor_homeostasis_current_limit", 0.0)
    motor_learning = old.get("motor_homeostasis_learning", False)
    motor_metaplasticity = old.get("motor_homeostasis_metaplasticity", False)
    count = 0
    prefix = sha256()
    with journal.process(config, load_model=start, save_model=end, motor_homeostasis_input_rate=motor_rate,
                         motor_homeostasis_current_limit=motor_limit,
                         motor_homeostasis_learning=motor_learning,
                         motor_homeostasis_metaplasticity=motor_metaplasticity,
                         resume_motor_homeostasis=motor_rate is not None) as (header, query, _):
        executed = journal.native_feedback(old, header)
        for row, _ in journal.replay(branch, query, limit=windows):
            if row["executed"] != executed or row.get("blocked_feedback") != blocked:
                raise ValueError("the journal changed the previous physical action")
            executed, blocked = row["sent"], row.get("blocked_motion")
            count += 1
            prefix.update((journal.compact(row) + "\n").encode())
            if count % 128 == 0:
                print(f"{count}/{windows} verified windows", flush=True)
        if count != windows:
            raise ValueError("the chosen observation window was not recorded")
    report = dict(
        source=str(source), source_hash=source_hash, branch=str(branch), verified_windows=count,
        prefix_sha256=prefix.hexdigest(), offset=offset + count, last_sent=executed,
        last_blocked_motion=blocked, binary=old["binary"], config=old["config"], mode=old["mode"],
        model=journal.fingerprint(end),
    )
    if motor_rate is not None:
        report.update(motor_homeostasis_input_rate=motor_rate, motor_homeostasis_learning=motor_learning,
                      motor_homeostasis_metaplasticity=motor_metaplasticity)
    if motor_limit:
        report["motor_homeostasis_current_limit"] = motor_limit
    journal.store(output / "report.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("branch", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--windows", required=True, type=int)
    reconstruct(**vars(parser.parse_args()))
