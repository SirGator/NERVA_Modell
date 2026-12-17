"""Cold-restart the adaptive motor host while its offline Debian guest stays live."""

import argparse
import json
import os
import traceback
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack, contextmanager
from multiprocessing import get_context
from pathlib import Path
from struct import unpack
from subprocess import PIPE, Popen, TimeoutExpired
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import QEMU, require
from ndm_desktop.model import exchange
from ndm_desktop.vm import ISO
from neural_scaling import runner

from ..adaptive_motor.study import audit_proposal
from ..saturation_live import room
from ..saturation_live.capture import groups
from ..layout_native.study import sources as guest_sources


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = {94511: "aba", 94512: "bab"}
SPLIT = 16
FRAMES = 48
SCENE = "pattern"
DURABLE_COMMIT = "74ae0716199e78af5628843e175b40ac1b773897"
MAGIC = b"NERVAAMOTOR\0\x01"


def ask(host, op, **fields):
    reply = exchange(host, {"op": op, **fields})
    require(reply["op"] == op, f"unexpected {op} reply")
    return reply


@contextmanager
def host_process(binary, folder, label):
    with (folder / f"{label}.log").open("xb") as logs, Popen(
        [binary], stdin=PIPE, stdout=PIPE, stderr=logs, cwd=folder,
    ) as host:
        try:
            yield host
        finally:
            host.stdin.close()
            try:
                result = host.wait(timeout=10)
            except TimeoutExpired:
                host.kill()
                host.wait()
                raise
            require(result == 0, f"native {label} process did not exit cleanly")


def checkpoint_bytes(path, receipt):
    raw = path.read_bytes()
    require(raw.startswith(MAGIC) and len(raw) == receipt["bytes"] <= 64 * 1024 * 1024,
            "checkpoint header or size differs from receipt")
    start = len(MAGIC) + 16
    length, reported = unpack("<QQ", raw[len(MAGIC):start])
    require(length == len(raw) - start, "checkpoint header length differs")
    checksum = 0xcbf29ce484222325
    for byte in memoryview(raw)[start:]:
        checksum = ((checksum ^ byte) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    require(checksum == reported and f"{checksum:016x}" == receipt["checkpoint_hash"],
            "external checkpoint checksum differs")
    return raw, fingerprint(path)


def snapshots(authority, twin, folder, at):
    path = folder / f"authority-{at}.bin"
    other = folder / f"twin-{at}.bin"
    saved = ask(authority, "save", path=str(path), expected_completed=at)
    reference = ask(twin, "save", path=str(other), expected_completed=at)
    require(saved == reference, "checkpoint receipts differ between independent sessions")
    raw, sha = checkpoint_bytes(path, saved)
    require((raw, sha) == checkpoint_bytes(other, reference), "checkpoint bytes differ between sessions")
    return path, saved, raw, sha


def resume(host, path, init, saved):
    completed = saved["completed"]
    reply = ask(host, "resume", path=str(path), expected_completed=completed,
                checkpoint_hash=saved["checkpoint_hash"], **init)
    require(reply == (saved | {"op": "resume"}), "cold resume receipt differs")
    return reply


def probe_pair(authority, twin, tonic, mapping):
    decision = ask(authority, "probe", tonic=tonic)
    require(decision == ask(twin, "probe", tonic=tonic), "read-only context decision differs")
    audit_proposal(decision, mapping)
    return decision


def check_physical(outcome, expected, action):
    acknowledged = {} if action == "wait" else {"hid": action, "key": action, "hardware": room.lab.QCODE[action]}
    reports = [] if action == "wait" else [[action], []]
    require(outcome["action"] == action and outcome["event"] == acknowledged and outcome["reports"] == reports,
            "physical HID disagrees with the unique authoritative proposal")
    require((outcome["before"], outcome["after"], outcome["pixels"], outcome["pulse"]) ==
            (expected["before"], expected["after"], expected["pixels"], expected["feedback"]),
            "physical frames or calibrated feedback differ from the prepared scene")


def restart(vm, frames, before, authority, twin, active, binary, folder, init, emit):
    guest_image, tonic = room.prestate(vm, frames, before)
    first_probe = probe_pair(authority, twin, tonic, init["motor_groups"])
    path, saved, raw, sha = snapshots(authority, twin, folder, SPLIT)
    require(saved["completed"] == SPLIT and saved["local_evidence"]["contexts"]
            and saved["local_evidence"]["open"] and saved["queued_events"],
            "checkpoint lacks continued contextual or intrinsic state")
    # This exits only the native process. The guest and twin are outside
    # the ExitStack being closed.
    pid = authority.pid
    active.close()
    require(authority.poll() == 0 and twin.poll() is None, "improper native restart isolation")
    restarted = active.enter_context(host_process(binary, folder, "resumed"))
    require(restarted.pid != pid, "native process did not restart")
    restored = resume(restarted, path, init, saved)
    observed, replay_tonic = room.prestate(vm, frames, before)
    require((observed.key, replay_tonic) == (guest_image.key, tonic), "guest context changed during cold restart")
    final_probe = probe_pair(restarted, twin, replay_tonic, init["motor_groups"])
    require(first_probe == final_probe, "previous context did not survive native restart")
    roundtrip = folder / "immediately-resaved.bin"
    require(ask(restarted, "save", path=str(roundtrip), expected_completed=SPLIT) == saved
            and checkpoint_bytes(roundtrip, saved) == (raw, sha), "immediate checkpoint roundtrip differs")
    emit({"kind": "restart", "frame_before": guest_image.key, "frame_after": observed.key,
          "tonic": tonic, "probe_before": first_probe, "probe_after": final_probe,
          "saved": saved, "resumed": restored, "sha256": sha, "cold": True})
    return restarted


def session(folder, seed, binary, emit):
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    refs = room.reference()
    init = {"seed": seed, "mode": "local", "motor_groups": groups(seed)}
    with room.lab.guest(folder, None, room.desktop.ORIGIN) as vm, host_process(
        binary, folder, "uninterrupted",
    ) as twin, ExitStack() as active:
        authority = active.enter_context(host_process(binary, folder, "authority"))
        initial = ask(authority, "init", **init)
        require(initial == ask(twin, "init", **init), "independent initial inventories differ")
        emit({"kind": "start", "init": init, "inventory": initial})
        for phase, context in enumerate(SEEDS[seed], 1):
            pre, context_keys = room.fill(vm, frames, SCENE, context, phase == 1, phase > 1)
            require(pre.key == refs[SCENE, context, "wait"]["before"], "different physical context")
            emit({"kind": "context", "phase": phase, "context": context, "keys": context_keys, "before": pre.key})
            for slot in range(16 * (phase - 1) + 1, 16 * phase + 1):
                before, tonic = room.prestate(vm, frames, pre)
                require(tonic == refs[SCENE, context, "wait"]["tonic"], "different tonic sensor context")
                proposal = ask(authority, "propose", tonic=tonic, expected_opportunity=slot)
                reference = ask(twin, "propose", tonic=tonic, expected_opportunity=slot)
                require(proposal == reference and proposal["opportunity"] == slot,
                        "independent native proposals differ; no physical action executed")
                audit_proposal(proposal, init["motor_groups"])
                emit({"kind": "proposal", "slot": slot, "tonic": tonic, "native": proposal})
                action = proposal["action"]
                outcome = room.act(vm, frames, before, action)
                emit({"kind": "physical", "slot": slot, "outcome": outcome})
                check_physical(outcome, refs[SCENE, context, action], action)
                delivered = outcome["event"].get("hid", "wait")
                args = {"motor": delivered, "pulses": outcome["pulse"], "expected_opportunity": slot}
                received = ask(authority, "feedback", **args)
                require(received == ask(twin, "feedback", **args)
                        and received["opportunity"] == slot and received["motor"] == delivered,
                        "independent native feedback differs")
                emit({"kind": "receipt", "slot": slot, "native": received})
                returned = room.restore(vm, frames, before, context, action)
                emit({"kind": "completed", "slot": slot, **returned})
                if slot == SPLIT:
                    require(journal(folder, seed)["records"][-1]["slot"] == SPLIT,
                            "physical journal did not close the checkpoint boundary")
                    authority = restart(vm, frames, pre, authority, twin, active, binary, folder, init, emit)
                if slot % 8 == 0:
                    print(seed, slot, "acknowledged", flush=True)
        _, saved, _, sha = snapshots(authority, twin, folder, FRAMES)
        emit({"kind": "end", "saved": saved, "sha256": sha})


def journal(folder, seed):
    rows = (folder / "journal.jsonl").read_text().splitlines()
    return {"seed": seed, "records": [json.loads(row) for row in rows]}


def collect(root, seed, binary):
    folder = root / str(seed)
    folder.mkdir(mode=0o700)
    with (folder / "journal.jsonl").open("x") as log:
        def emit(row):
            log.write(runner.encode(row).decode() + "\n")
            log.flush()
            os.fsync(log.fileno())
        try:
            session(folder, seed, binary, emit)
        except Exception as error:
            (folder / "failure.log").write_text(traceback.format_exc())
            emit({"kind": "failure", "reason": type(error).__name__})
            print(seed, "stopped", type(error).__name__, flush=True)
    return journal(folder, seed)


def provenance(binary):
    sources = guest_sources() | {
        str(path.relative_to(room.LAB)): fingerprint(path)
        for path in (Path(__file__), HERE / "PLAN.md", Path(room.__file__), room.DETAIL, room.THRESHOLD_LOG,
                     room.detail.CORPUS, Path(audit_proposal.__code__.co_filename))
    }
    return {"durable_binary": fingerprint(binary), "durable_commit": DURABLE_COMMIT,
            "sources": sources, "iso": ISO, "qemu": fingerprint(QEMU),
            "sensor": fingerprint(room.corpus.BINARY), "phasic": fingerprint(room.detail.BINARY),
            "threshold": room.THRESHOLD}


def capture(binary, root):
    require(not ARCHIVE.exists() and not root.is_relative_to(room.LAB.parent),
            "keep private files outside the repository and preserve earlier data")
    meta = provenance(binary)
    root.mkdir(mode=0o700)
    runner.save(root / "provenance.json", meta)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as pool:
        jobs = [pool.submit(collect, root, seed, binary) for seed in SEEDS]
        sessions = [job.result() for job in jobs]
    require(provenance(binary) == meta, "pinned capture dependencies changed")
    RESULTS.mkdir(exist_ok=True)
    runner.save(ARCHIVE, {"provenance": meta, "sessions": sessions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    capture(args.binary.resolve(strict=True), args.private.resolve())


if __name__ == "__main__":
    main()
