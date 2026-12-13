"""H223 post hoc inhibition control on the first *actual* follow-up image.

python -B -m intrinsic.follow_inhibition "$INTR/H223" "$INTR/setup-H223/inhibition.json"
Use an 8 GiB cgroup with swap disabled. No guest, later decisions or edited pixels.
"""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import follow_audit as check, follow_study as lab, quiet_release as release
from .audit import require
from .hundred import budget, process
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .letter_optics import sensor
from .sequence_origin import archive
from .terminal_audit import COMMANDS, N, TICKS, read

START = release.START
PROGRAMS = ("local", "open")


def follow_up(row, spec, pending):
    arm, part, trial, first, task = spec
    require(first in (8, 9) and row["i"] == trial*17+9 and row["slot"] == 9
            and (row["arm"], row["episode"], row["trial"], row["task"]) == (arm, part, trial, task)
            and row["stage"] == "second" and row["role"] == "own"
            and row["external"] == row["perturb"] == [] and row["executed"] == pending
            and row["sent"] == row["net"]["keys"], "wrong follow-up or motor copy")
    return dict(arm=arm, trial=trial, episode=part, first=first, task=task, i=row["i"],
                repeated=first%2 == task%2, image=row["image"], sensor=row["sensor"],
                pending=pending, sent=row["sent"], target=COMMANDS[task%2][0])


def compare(row, local, control):
    """Match the entire live output before attributing a change to the current."""
    require(exact(local, row["net"]) and local["keys"] == row["sent"], "different original response")
    change = release.compare(local, control)
    require(not control["quiet"]["connected"] and
            all(b["inhibition"] == int(net["quiet"]["connected"])
                for net in (local, control) for b in net["bins"]), "inhibition mismatch")
    target = [COMMANDS[row["task"]%2][0]]
    return dict(change, available=bool(control["keys"]), correct=control["keys"] == target,
                suppressed_correct=change["suppressed"] and control["keys"] == target)


def totals(group):
    result = dict(cases=len(group), reproduced=len(group))
    for branch in PROGRAMS:
        windows = [c[branch] for c in group]
        result[branch] = dict(connected=sum(r["quiet"]["connected"] for r in windows),
                              impulses=sum(r["impulses"] for r in windows),
                              correct=sum(c[branch]["keys"] == [c["target"]] for c in group),
                              **{k:sum(r["reason"] == k for r in windows)
                                 for k in ("choice", "tie", "silent")})
    result.update({k:sum(c["comparison"][k] for c in group)
                   for k in ("changed", "available", "suppressed", "suppressed_correct",
                             "impulse_difference")})
    return result


def endpoints(prior, parent, runs, report, rows):
    saved = {}
    for arm, part, trial, task in lab.old.schedule():
        if arm != "local" or task not in (8, 9):
            continue
        run, last = runs[trial], rows[trial*9+8]
        name = f"tests/states/local-{part}.nvm"
        end = report["endpoints"][name]
        require(run["save"] == name and run["count"] == 9 and run["first"] == trial*9
                and run["binary"] == arm and run["before"] == parent["sha256"]
                and run["tick"] == parent["tick"] and not run["previous"]
                and run["after"] == end["sha256"] == journal.fingerprint(prior/name)
                and run["pending"] == end["last_action"] == last["sent"] == last["net"]["keys"]
                and (last["trial"], last["task"], last["slot"], last["arm"]) == (trial, task, 8, arm)
                and end["tick"] == START and last["net"]["end"] == 10000*START,
                "H220 local endpoint")
        saved[task] = (name, end)
    require(set(saved) == {8, 9}, "missing H220 endpoint")
    return saved


def measure(root, tmp):
    prior = root.parent/"H220"
    study = lab.verify(root)  # includes the native H220 binaries and shared starting state
    programs = read(prior/"study.json")["artifacts"]
    runs, report, rows = archive(root, "tests")
    old_runs, baseline, original = archive(prior, "tests")
    require(root.name == "H223" and report["trials"] == len(runs) == 16
            and report["windows"] == len(rows) == 272 and baseline["windows"] == len(original) == 216
            and len(old_runs) == baseline["trials"] == 24 and START == lab.START + 9*TICKS
            and report["source"] == journal.fingerprint(Path(check.__file__))
            and baseline["source"] == journal.fingerprint(Path(check.quiet.__file__)), "full audited series")
    common, pairs = check.matched(root/"tests", rows, original)
    require(common == report["matched_h220"] == 144 and pairs == report["pairs"], "history or pairing")
    saved = endpoints(prior, study["parent"], old_runs, baseline, original)
    cases = []
    peak = 0
    ppm = tmp/"sensor.ppm"
    for spec in lab.schedule():
        arm, part, trial, first, task = spec
        run, row = runs[trial], rows[trial*17+9]
        name, end = saved[first]
        case = follow_up(row, spec, end["last_action"])
        score = report["arms"][arm]["trials"][part]
        require(run["before"] == study["parent"]["sha256"] and run["tick"] == lab.START
                and run["binary"] == "local" and not run["previous"] and run["first"] == trial*17
                and run["count"] == 17 and all(r["task"] == first and r["slot"] == j
                    for j, r in enumerate(rows[17*trial:17*trial+9]))
                and (score["previous"]["task"], score["task"], score["trial"]) == (first, task, trial)
                and row["sent"] == ([score["slots"][0]] if score["slots"][0] else []),
                "different task history or recorded key")
        # sensor() checks both lossless hashes and the existing attenuation.
        # Both restarts consume exactly the archived sensor bytes and pending copy.
        data = sensor(root/"tests", row).tobytes()
        ppm.write_bytes(b"P6\n1280 800\n255\n"+data)
        case.update(saved=name, endpoint=end["sha256"])
        branches = {}
        for program in PROGRAMS:
            require(journal.fingerprint(prior/name) == end["sha256"] and
                    journal.fingerprint(prior/program) == programs[program], "changed endpoint or program")
            guard = budget(tmp, N, study["dims"], peak)
            with process(prior/program, N, prior/name, expected_tick=START) as (info, query):
                net = query(ppm, case["pending"])
            require(info["peak"] < guard["reserve"] and net["start"] == START*10000+1
                    and net["end"] == (START+TICKS)*10000, "resource use or timing")
            peak = max(peak, info["peak"])
            branches[program] = net
            case[program] = release.outcome(net, case["pending"])
        case["comparison"] = compare(row, branches["local"], branches["open"])
        cases.append(case)
        print(arm, first, task, case["sent"], case["open"]["keys"], case["target"], flush=True)
    require(len(cases) == 16, "incomplete paired comparison")
    return dict(protocol="H223", source=journal.fingerprint(Path(__file__)),
                release=journal.fingerprint(Path(release.__file__)),
                study=journal.fingerprint(root/"study.json"), audit=journal.fingerprint(root/"tests/audit.json"),
                reference=study["reference"], baseline=study["audit"],
                programs={k:programs[k] for k in PROGRAMS}, matched_h220=common, tick=START, peak=peak,
                cases=cases, totals={a:totals([c for c in cases if c["arm"] == a]) for a in lab.TEST})


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and output == root.parent/"setup-H223/inhibition.json", "private output")
    memory_limit(100_000_000)
    output.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        result = measure(root, Path(tmp))
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(result["totals"], result["peak"], journal.fingerprint(output))
