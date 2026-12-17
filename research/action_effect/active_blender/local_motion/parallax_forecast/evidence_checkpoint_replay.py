"""Verify cold continuation for both native camera checkpoint formats."""

import argparse
from filecmp import cmp
from pathlib import Path
import json
from subprocess import run

from action_effect.active_blender.debian_viewport.parallax import step_forecast as study
from action_effect.active_blender.debian_viewport.parallax.shape_transfer import native as shapes
from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

SOURCE = "b1440113927f1415bd127d84e9c075fc0fb2d5b7312c2179ee3fb5cb5b0b348f"
SHAPES = "682c84942d8fa45d425eaa6072fa4652376fec8d4e3a07dc56f20898f4bb3eeb"
OLD_MIDDLE = "006f5caf19ec9594130ea847c9932ad97b1b7f8ae633dd998bb7b4c5c4a318ac"
OLD_FINAL = "614d2d9c345b53cd5a8ae56e42c0c5798aa6e84c00c3f9d70abf594340562677"
MODE = {"magnitude_relay": "dual", "evidence": "three_state"}
PAIR_MAGIC = b"NERVAFORECAST\0\x01"
EVIDENCE_MAGIC = b"NERVAFORECAST\0\x02"


def fields(training, probes, mode=None):
    return {"architecture": "cohort", "control": "intact", "training": training, "probes": probes} | (mode or {})


def launch(binary, request, *flags, expect_error=None):
    child = run([binary, *flags], input=runner.encode(request), capture_output=True, timeout=360)
    if expect_error:
        require(child.returncode != 0 and not child.stdout and expect_error in child.stderr.decode(),
                f"did not reject {expect_error}: {child.stderr.decode()}")
        return
    require(child.returncode == 0, f"native checkpoint run failed: {child.stderr.decode()}")
    return json.loads(child.stdout)


def resume(path, completed, digest):
    return ("--resume", path, "--expect-completed", str(completed), "--expect-hash", digest)


def evidence(args, training, input_bundle):
    labels = [r | {"port2": shapes.PORT[r["key"]]} for r in input_bundle["triples"]]
    require(len(labels) == 18, "unexpected physical probe design")
    measured = [study.spec(row, input_bundle) for row in labels]
    probes = [row | {"c": None} for row in measured] + measured
    full, middle, final = (args.private / (name + ".nerva") for name in ("full", "middle", "final"))
    first = launch(args.binary, fields(training[:48], probes[:1], MODE), "--checkpoint-out", middle)
    middle_sha = fingerprint(middle)
    entire = launch(args.binary, fields(training, probes, MODE), "--checkpoint-out", full)
    flags = resume(middle, 48, first["checkpoint"]["hash"])
    retained = launch(args.binary, fields(training[48:], probes, MODE), *flags, "--checkpoint-out", final)
    require(entire["training"] == first["training"] + retained["training"], "cold restart altered acquisition")
    require(entire["probes"] == retained["probes"] and entire["checkpoint"] == retained["checkpoint"],
            "cold restart altered later probes or state receipt")
    require(cmp(full, final, shallow=False), "final evidence checkpoint bytes differ")
    with full.open("rb") as stream:
        require(stream.read(len(EVIDENCE_MAGIC)) == EVIDENCE_MAGIC, "wrong evidence envelope")
    first_after = retained["training"][0]
    require(first_after["weight_changes"] > 0 and first_after["local_evidence"]["confirmed"] > 0,
            "split failed to witness retained local acquisition")
    require(all(a["early"] == b["early"] and a["parallel"] == b["parallel"] and not a["outcome"]
                for a, b in zip(retained["probes"][:len(labels)], retained["probes"][len(labels):], strict=True)),
            "withheld future changed the paired probe")
    require([p for p in retained["probes"] if p["forecast"]], "all physical probes stayed silent")
    evidence_hash = first["checkpoint"]["hash"]
    malformed = args.private / "truncated-v2.nerva"
    malformed.write_bytes(EVIDENCE_MAGIC + b"bad")
    empty = args.private / "ordinary-evidence.nerva"
    no_relay = {"evidence": "three_state"}
    initial = launch(args.binary, fields([], [], no_relay), "--checkpoint-out", empty)
    failures = (
        (fields([], probes[:1], MODE), resume(middle, 47, evidence_hash), "completed sequence mismatch"),
        (fields([], probes[:1], MODE), resume(middle, 48, "0000000000000000"), "expected hash"),
        (fields([], probes[:1], MODE | {"magnitude_relay": "dual_sham"}), flags, "evidence policy or magnitude relay mismatch"),
        (fields([], probes[:1], MODE) | {"control": "frozen"}, flags, "architecture, control"),
        (fields([], probes[:1]), flags, "unsupported checkpoint version"),
        (fields([], probes[:1], MODE), resume(args.old_middle, 48, "ab59b5d54335150d"), "unsupported checkpoint version"),
        (fields([], probes[:1], MODE), resume(malformed, 48, evidence_hash), "truncated checkpoint header"),
        (fields([], probes[:1], {"evidence": "confirm_only"}), resume(empty, 0, initial["checkpoint"]["hash"]),
         "evidence policy or magnitude relay mismatch"),
        (fields([], [], MODE), ("--checkpoint-out", middle), "exists"),
    )
    for request, options, reason in failures:
        launch(args.binary, request, *options, expect_error=reason)
    require(fingerprint(middle) == middle_sha, "midpoint was modified")
    return {"episodes": list(map(len, (first["training"], retained["training"]))),
            "probes": len(probes), "moving_objects_probe_count": len(labels),
            "before_checkpoint": first["checkpoint"], "final_checkpoint": retained["checkpoint"],
            "before_checkpoint_sha256": middle_sha, "final_checkpoint_sha256": fingerprint(final),
            "full_native_trace_sha256": runner.digest(entire),
            "first_resumed_weight_changes": first_after["weight_changes"],
            "first_resumed_local_evidence": first_after["local_evidence"],
            "blind_with_forecast": sum(bool(r["forecast"]) for r in retained["probes"][:len(labels)]),
            "rejection_checks": len(failures), "same_final_bytes": True}


def pair(args, training, source):
    old = study.prepare(source)["heldout"]
    probes = [study.spec(row, source) for row in old]
    output = args.private / "new-pair-final.nerva"
    flags = resume(args.old_middle, 48, "ab59b5d54335150d")
    continued = launch(args.binary, fields(training[48:], probes), *flags, "--checkpoint-out", output)
    require(cmp(output, args.old_final, shallow=False), "v1 checkpoint bytes changed")
    with output.open("rb") as stream:
        require(stream.read(len(PAIR_MAGIC)) == PAIR_MAGIC, "wrong Pair-STDP envelope")
    require(continued["checkpoint"]["hash"] == "1062a24319fd79ee", "original v1 payload hash changed")
    return {"episodes": 96, "probes": len(probes), "checkpoint": continued["checkpoint"],
            "sha256": fingerprint(output), "same_final_bytes_as_published_v1": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "shapes", "binary", "old_middle", "old_final", "private", "output"):
        parser.add_argument("--" + name.replace("_", "-"), type=lambda s: Path(s).resolve(), required=True)
    parser.add_argument("--binary-sha256", required=True)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    require(not args.output.exists(), "preserve previous assay")
    pins = {"source": SOURCE, "shapes": SHAPES, "binary": args.binary_sha256,
            "old_middle": OLD_MIDDLE, "old_final": OLD_FINAL}
    require(all(fingerprint(getattr(args, name)) == digest for name, digest in pins.items()),
            "unexpected checkpoint or stimulus sources")
    require(not args.private.is_relative_to(Path(__file__).resolve().parents[5]), "checkpoint work must stay private")
    args.private.mkdir(mode=0o700, parents=True)
    source = runner.load(args.source)
    training = study.training_cases(source, study.prepare(source)["source"])
    report = {"pins": pins, "evidence": evidence(args, training, runner.load(args.shapes)),
              "pair": pair(args, training, source)}
    require(all(fingerprint(getattr(args, name)) == digest for name, digest in pins.items()),
            "input changed during replay")
    if args.verify_against:
        require(runner.load(args.verify_against) == report, "different full checkpoint replay")
    runner.save(args.output, report)
    print(report, flush=True)
