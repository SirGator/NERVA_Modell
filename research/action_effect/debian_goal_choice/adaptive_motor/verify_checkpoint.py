"""Compare cold adaptive motor resumes with independent sessions and archived traces."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from subprocess import PIPE, Popen, TimeoutExpired
from tempfile import TemporaryDirectory, TemporaryFile

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from . import study


@contextmanager
def process(binary, folder):
    with TemporaryFile() as logs, Popen([binary], stdin=PIPE, stdout=PIPE, stderr=logs, cwd=folder) as host:
        try:
            yield host
        finally:
            host.stdin.close()
            try:
                status = host.wait(timeout=10)
            except TimeoutExpired:
                host.kill()
                host.wait()
                raise
            require(status == 0, f"Native motor process exited with {status}")


def ask(host, op, **fields):
    reply = exchange(host, {"op": op, **fields})
    require(reply["op"] == op, f"Unexpected {op}: {reply}")
    return reply


def rejected(host, op, **fields):
    reply = exchange(host, {"op": op, **fields})
    require(reply["op"] == "error", f"Unexpectedly accepted {op}: {reply}")


def match_probe(host, expected, tonic):
    identity = {key: expected[key] for key in ("scene", "context")}
    pulses = tonic[identity["scene"], identity["context"]]
    require({**identity, **ask(host, "probe", tonic=pulses)} == expected, "Archived probe differs")


def cycle(host, row, stimuli, sequenced):
    tonic, effect = stimuli["pattern", row["context"], row["physical_action"]]
    fields = {"expected_opportunity": row["proposal"]["opportunity"]} if sequenced else {}
    require(ask(host, "propose", tonic=tonic, **fields) == row["proposal"], "Archived proposal differs")
    require(ask(host, "feedback", motor=row["physical_action"], pulses=effect, **fields) == row["receipt"],
            "Archived feedback differs")


def find_boundary(acquisition):
    # Keep a confirmed observation on the old context while the first new
    # input in the fresh process activates the other context.
    positions = [count for count in range(12, 25)
                 if acquisition[count - 1]["context"] != acquisition[count]["context"]
                 and acquisition[count - 1]["physical_action"] == acquisition[count]["context"]]
    require(bool(positions), "No matched checkpoint across a context change")
    return min(positions, key=lambda count: abs(count - 18))


def verify_bad_files(host, options, path):
    original = path.read_bytes()
    for name, data in (
        ("malformed", b"not a checkpoint"),
        ("truncated", original[:100]),
        ("corrupt", original[:-1] + bytes([original[-1] ^ 1])),
    ):
        bad = path.with_name(f"{name}.bin")
        bad.write_bytes(data)
        rejected(host, "resume", **(options | {"path": str(bad)}))
    large = path.with_name("oversized.bin")
    with large.open("wb") as handle:
        handle.truncate(64 * 1024 * 1024 + 1)
    rejected(host, "resume", **(options | {"path": str(large)}))
    alias = path.with_name("alias.bin")
    alias.symlink_to(path)
    rejected(host, "resume", **(options | {"path": str(alias)}))


def check(binary, display, stimuli, tonic, *, invalid):
    seed, mode = display["seed"], display["mode"]
    groups = study.driver.binding(seed, "intrinsic")
    motor = {"seed": seed, "mode": mode, "motor_groups": groups}
    rows = display["acquisition"]
    split = find_boundary(rows)
    with TemporaryDirectory(prefix="nerva-adaptive-motor-checkpoint-") as temporary:
        folder = Path(temporary)
        original = folder / "uninterrupted.bin"
        copied = folder / "restart.bin"
        with process(binary, folder) as continuous:
            require(ask(continuous, "init", **motor) == display["init"], "Init differs from archive")
            with process(binary, folder) as prefix:
                require(ask(prefix, "init", **motor) == display["init"], "Independent init differs")
                for expected in display["pre"]:
                    match_probe(continuous, expected, tonic)
                    match_probe(prefix, expected, tonic)
                rejected(prefix, "save", path=str(copied), expected_completed=0)
                for row in rows[:split]:
                    cycle(continuous, row, stimuli, False)
                    cycle(prefix, row, stimuli, True)
                expected = ask(continuous, "save", path=str(original), expected_completed=split)
                saved = ask(prefix, "save", path=str(copied), expected_completed=split)
                require(saved == expected and original.read_bytes() == copied.read_bytes(),
                        "Identical prefix sessions produced different checkpoint bytes")
                rejected(prefix, "save", path=str(copied), expected_completed=split)
                rejected(prefix, "save", path=str(folder / "stale.bin"), expected_completed=split - 1)
                require(not (folder / "stale.bin").exists(), "Stale save created a file")
                require(saved["queued_events"] > 0, "Checkpoint contains no intrinsic continuation")
                if mode == "local":
                    require(saved["local_evidence"]["saw_effect"] > 0, "Missing confirmed local pending copy")
                if mode in ("frozen", "copy_off"):
                    require(saved["local_evidence"]["open"] == 0, "Inactive copy armed the local rule")

            with process(binary, folder) as resumed:
                options = {**motor, "path": str(copied), "expected_completed": split,
                           "checkpoint_hash": saved["checkpoint_hash"]}
                if invalid:
                    verify_bad_files(resumed, options, copied)
                    reversed_groups = {"a": groups["b"], "b": groups["a"]}
                    for mismatch in ({"expected_completed": split + 1}, {"seed": seed + 1},
                                     {"mode": "frozen"}, {"motor_groups": reversed_groups},
                                     {"checkpoint_hash": "0" * 16}):
                        rejected(resumed, "resume", **(options | mismatch))
                restored = ask(resumed, "resume", **options)
                require(restored == saved | {"op": "resume"}, "Resume changed the saved evidence")
                rejected(resumed, "resume", **options)
                reproduced = folder / "resaved.bin"
                require(ask(resumed, "save", path=str(reproduced), expected_completed=split) == saved
                        and reproduced.read_bytes() == copied.read_bytes(), "Cold roundtrip changed the stored state")

                first = rows[split]
                pulses, effects = stimuli["pattern", first["context"], first["physical_action"]]
                rejected(resumed, "feedback", motor=first["physical_action"], pulses=effects,
                         expected_opportunity=split)
                rejected(resumed, "propose", tonic=pulses, expected_opportunity=split)
                cycle(continuous, first, stimuli, False)
                require(ask(resumed, "propose", tonic=pulses, expected_opportunity=split + 1) == first["proposal"],
                        "First proposal across the context switch differs")
                pending = folder / "pending.bin"
                rejected(resumed, "save", path=str(pending), expected_completed=split + 1)
                require(not pending.exists(), "Pending feedback produced a checkpoint")
                rejected(resumed, "feedback", motor=first["physical_action"], pulses=effects,
                         expected_opportunity=split)
                require(ask(resumed, "feedback", motor=first["physical_action"], pulses=effects,
                            expected_opportunity=split + 1) == first["receipt"], "First resumed feedback differs")
                for row in rows[split + 1:]:
                    cycle(continuous, row, stimuli, False)
                    cycle(resumed, row, stimuli, True)
                for expected in display["post"]:
                    match_probe(continuous, expected, tonic)
                    match_probe(resumed, expected, tonic)
                end_a, end_b = folder / "end-original.bin", folder / "end-restored.bin"
                require(ask(continuous, "save", path=str(end_a), expected_completed=len(rows))
                        == ask(resumed, "save", path=str(end_b), expected_completed=len(rows))
                        and end_a.read_bytes() == end_b.read_bytes(), "Continued checkpoint differs after a full run")
    return {"seed": seed, "mode": mode, "cycles": len(rows), "resumed_cycles": len(rows) - split,
            "checkpoint_after": split, "open": saved["local_evidence"]["open"],
            "confirmed": saved["local_evidence"]["saw_effect"], "queued": saved["queued_events"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    binary_hash = checksum(binary)
    archived = runner.load(study.ARCHIVE)
    require(study.summary(archived) == runner.load(study.RESULTS / "summary.json"), "Archive summary differs")
    stimuli, tonic = study.stimuli()
    runs = {(row["seed"], row["mode"]): row for row in archived["histories"]}
    cases = [(study.SEEDS.start, mode) for mode in study.MODES]
    cases.extend((seed, "local") for seed in range(study.SEEDS.start + 1, study.SEEDS.start + 4))
    with ThreadPoolExecutor(max_workers=2) as pool:
        checked = list(pool.map(lambda case: check(binary, runs[case], stimuli, tonic,
                                                   invalid=case == cases[0]), cases))
    require(checksum(binary) == binary_hash, "Checkpoint binary changed during verification")
    print(runner.encode({"cases": checked, "archived_cycles": sum(r["cycles"] for r in checked),
                         "resumed_cycles": sum(r["resumed_cycles"] for r in checked)}).decode())


if __name__ == "__main__":
    main()
