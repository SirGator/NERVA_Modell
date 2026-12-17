"""Check physical journals and reproduce both native paths from the public pulse archive."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import study


DECISION = study.RESULTS / "decision.json"


def rows(session, references):
    seed = session["seed"]
    records = iter(session["records"])

    def item(kind, slot=None):
        value = next(records, None)
        require(value is not None and value["kind"] == kind and
                (slot is None or value["slot"] == slot), f"journal order differs in {seed}: {kind}, {slot}")
        return value

    start = item("start")
    init = {"seed": seed, "mode": "local", "motor_groups": study.groups(seed)}
    require(start["init"] == init and start["inventory"] == {
        "op": "init", "cells": 26_997, "contacts": 87_952, "frame_us": 94_000, "quorum": 6,
    }, "unexpected native initialization")
    entries = []
    restart = None
    for phase, context in enumerate(study.SEEDS[seed], 1):
        setup = item("context")
        expected = references[study.SCENE, context, "wait"]
        expected_key = {"hid": context, "key": context, "hardware": study.room.lab.QCODE[context]}
        require((setup["phase"], setup["context"], setup["before"], setup["keys"])
                == (phase, context, expected["before"], [expected_key] * 48), "physical setup differs")
        for slot in range(16 * (phase - 1) + 1, 16 * phase + 1):
            proposal = item("proposal", slot)
            physical = item("physical", slot)["outcome"]
            receipt = item("receipt", slot)["native"]
            closed = item("completed", slot)
            action = proposal["native"]["action"]
            study.audit_proposal(proposal["native"], init["motor_groups"])
            require(proposal["tonic"] == expected["tonic"] and proposal["native"]["opportunity"] == slot,
                    "proposed opportunity or tonic stream differs")
            study.check_physical(physical, references[study.SCENE, context, action], action)
            require(receipt["opportunity"] == slot and receipt["motor"] == action
                    and closed["restored"] == expected["before"]
                    and closed["refill"] == (None if action == "wait" else expected_key),
                    "physical confirmation or published return differs")
            entries.append((proposal, physical, receipt, closed))
            if slot == study.SPLIT:
                restart = item("restart")
                saved = restart["saved"]
                probe = restart["probe_before"]
                study.audit_proposal(probe, init["motor_groups"])
                require(restart["cold"] and restart["frame_before"] == restart["frame_after"] == expected["before"]
                        and restart["tonic"] == expected["tonic"] and probe == restart["probe_after"]
                        and probe["opportunity"] == slot + 1 and probe["op"] == "probe"
                        and restart["resumed"] == (saved | {"op": "resume"})
                        and saved["local_evidence"]["contexts"] > 0 and saved["local_evidence"]["open"] > 0
                        and saved["queued_events"] > 0, "recorded cold boundary differs")
                check_receipt(saved, init, slot, restart["sha256"])
    end = item("end")
    check_receipt(end["saved"], init, study.FRAMES, end["sha256"])
    require(next(records, None) is None and restart is not None, "unexpected trailing journal entry")
    return start, entries, restart, end


def check_receipt(saved, init, slot, sha):
    require(all(saved[key] == init[key] for key in init) and saved["op"] == "save"
            and saved["completed"] == slot and saved["next_opportunity"] == slot + 1
            and saved["time_us"] == slot * 94_000 and 0 < saved["bytes"] <= 64 * 1024 * 1024
            and saved["cells"] == 26_997 and saved["contacts"] == 87_952
            and len(sha) == 64 and len(saved["checkpoint_hash"]) == 16,
            "recorded checkpoint has an invalid boundary")


def summarize(bundle):
    references = study.room.reference()
    require([session["seed"] for session in bundle["sessions"]] == list(study.SEEDS), "different guest set")
    guests = []
    for session in bundle["sessions"]:
        seed = session["seed"]
        if session["records"][-1]["kind"] == "failure":
            guests.append({"seed": seed, "passed": False, "failure": session["records"][-1]["reason"],
                           "completed": sum(row["kind"] == "completed" for row in session["records"])})
            continue
        _, entries, restart, _ = rows(session, references)
        after = entries[study.SPLIT:]
        guests.append({"seed": seed, "passed": True, "completed": len(entries),
                       "post_restart": len(after),
                       "physical_actions": sum(bool(entry[1]["event"]) for entry in entries),
                       "visible_before": sum(bool(entry[1]["pixels"]) for entry in entries[:study.SPLIT]),
                       "visible_after": sum(bool(entry[1]["pixels"]) for entry in after),
                       "first_action_after_restart": after[0][1]["action"],
                       "queued_events": restart["saved"]["queued_events"],
                       "preserved_evidence": restart["saved"]["local_evidence"]})
    return {"passed": all(guest["passed"] for guest in guests), "guests": guests,
            "planned": len(study.SEEDS) * study.FRAMES,
            "completed": sum(row["completed"] for row in guests),
            "post_restart": sum(row.get("post_restart", 0) for row in guests)}


def verify_private(folder, session, entries, restart, end):
    seed = session["seed"]
    require(study.journal(folder, seed) == session, "private physical journal differs")
    frames = folder / "frames"
    rgb = study.room.desktop.read_rgb
    for proposal, physical, _, returned in entries:
        before, after = physical["before"], physical["after"]
        require(study.room.tonic(frames, before, returned["restored"]) == proposal["tonic"],
                "private RGB tonic replay differs")
        measured = study.room.feedback(rgb(frames, before), rgb(frames, after))
        require(measured == {key: physical[key] for key in measured}, "private RGB feedback differs")
    require(rgb(frames, restart["frame_before"]) == rgb(frames, restart["frame_after"]),
            "private RGB context differs across the cold restart")
    for number, saved in ((study.SPLIT, restart), (study.FRAMES, end)):
        check = [study.checkpoint_bytes(folder / f"{name}-{number}.bin", saved["saved"])
                 for name in ("authority", "twin")]
        require(check[0] == check[1] and check[0][1] == saved["sha256"], "private checkpoint bytes differ")
        if number == study.SPLIT:
            require(study.checkpoint_bytes(folder / "immediately-resaved.bin", saved["saved"]) == check[0],
                    "private immediate resave differs")


def replay(session, binary, private):
    start, entries, restart, end = rows(session, study.room.reference())
    if private is not None:
        verify_private(private / str(session["seed"]), session, entries, restart, end)
    init = start["init"]
    with TemporaryDirectory(prefix="nerva-restart-replay-") as temp, ExitStack() as active:
        folder = Path(temp)
        with study.host_process(binary, folder, "uninterrupted") as twin:
            authority = active.enter_context(study.host_process(binary, folder, "authority"))
            require(all(study.ask(host, "init", **init) == start["inventory"] for host in (authority, twin)),
                    "native replay initialization differs")
            for proposal, physical, receipt, closed in entries:
                slot = closed["slot"]
                for host in (authority, twin):
                    require(study.ask(host, "propose", tonic=proposal["tonic"], expected_opportunity=slot)
                            == proposal["native"], "native replay proposal differs")
                    require(study.ask(host, "feedback", motor=physical["action"], pulses=physical["pulse"],
                                      expected_opportunity=slot) == receipt, "native replay receipt differs")
                if slot == study.SPLIT:
                    probe = study.probe_pair(authority, twin, restart["tonic"], init["motor_groups"])
                    require(probe == restart["probe_before"], "native replay context before restart differs")
                    path, saved, raw, sha = study.snapshots(authority, twin, folder, slot)
                    require((saved, sha) == (restart["saved"], restart["sha256"]), "replayed split checkpoint differs")
                    pid = authority.pid
                    active.close()
                    authority = active.enter_context(study.host_process(binary, folder, "resumed"))
                    require(authority.pid != pid, "native replay was not a cold restart")
                    require(study.resume(authority, path, init, saved) == restart["resumed"], "replayed restore differs")
                    require(study.probe_pair(authority, twin, restart["tonic"], init["motor_groups"])
                            == restart["probe_after"], "native replay context after restart differs")
                    immediate = folder / "immediate.bin"
                    require(study.ask(authority, "save", path=str(immediate), expected_completed=slot) == saved
                            and study.checkpoint_bytes(immediate, saved) == (raw, sha), "replayed resave differs")
            _, saved, _, sha = study.snapshots(authority, twin, folder, study.FRAMES)
            require((saved, sha) == (end["saved"], end["sha256"]), "replayed final checkpoint differs")
            active.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify", "replay"))
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    bundle = runner.load(study.ARCHIVE)
    result = summarize(bundle)
    if args.command == "write":
        require(not DECISION.exists(), "preserve previous decision")
        runner.save(DECISION, result)
    else:
        require(runner.load(DECISION) == result, "recorded decision differs")
    if args.command == "replay":
        require(args.binary is not None and result["passed"], "completed experiment and explicit binary required")
        binary = args.binary.resolve(strict=True)
        identity = fingerprint(binary)
        if args.private is not None:
            require(all(fingerprint(path) == bundle["provenance"][key] for path, key in (
                (study.room.corpus.BINARY, "sensor"), (study.room.detail.BINARY, "phasic"),
            )), "private RGB transduction binaries differ")
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(replay, session, binary, args.private) for session in bundle["sessions"]]
            for job in jobs:
                job.result()
        require(fingerprint(binary) == identity, "replay binary changed")
        print("exact native and checkpoint replay; original executable:", identity == bundle["provenance"]["durable_binary"])
    print(runner.encode(result).decode())


if __name__ == "__main__":
    main()
