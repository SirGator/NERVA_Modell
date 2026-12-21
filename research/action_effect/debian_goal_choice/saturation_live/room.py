"""Technical surface, checked RGB references and unlabeled tonic/phasic receptors."""

import json
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
from time import monotonic_ns

from action_effect.debian_trajectories import capture
from baby0.vm import require
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner

from ..layout_native import lab
from ..saturation import study as corpus
from ..saturation_detail import study as detail

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
THRESHOLD_LOG = detail.RESULTS / "decision.json"
DETAIL = detail.RESULTS / "observations.json.gz"
THRESHOLD = runner.load(THRESHOLD_LOG)["threshold"]


def reference():
    """External checks only. These images never replace the foreground sensor."""
    records = detail.records()
    audit = runner.load(DETAIL)["audit"]
    require(audit["threshold"] == THRESHOLD, "different receptor threshold")
    phasic = {tuple(p["pair"]): p for p in audit["pairs"]}
    images = {}
    for r in records:
        context = (r["scene"], r["context"])
        key = (*context, r["action"])
        pair = phasic[r["before"], r["after"]]
        entry = {
            "before": r["before"], "after": r["after"],
            "tonic": r["pulses"]["before"]["contrast_1"],
            "feedback": pair["calibrated_8"], "pixels": pair["audit"]["pixels"]["changed"],
        }
        require(images.setdefault(key, entry) == entry, "unstable historical reference")
    require(len(images) == 16, "incomplete reference")
    return images


def tonic(frames, reference_hash, before_hash):
    model.BIN = corpus.BINARY.resolve(strict=True)
    records = corpus.transduce(frames, [reference_hash, before_hash], bands=False)
    require(records[0]["actual"]["contrast_1"] == records[1]["actual"]["contrast_1"] and
            not records[1]["actual"]["difference_8"], "moving pre-state")
    return records[1]["actual"]["contrast_1"]


def feedback(prior, outcome):
    """Use the fixed calibration of the earlier sensor audit, with fresh full RGB."""
    with TemporaryDirectory() as work:
        a, b = [Path(work) / name for name in ("before.rgb", "after.rgb")]
        a.write_bytes(prior)
        b.write_bytes(outcome)
        signals = json.loads(check_output([detail.BINARY, a, b, repr(THRESHOLD)], timeout=15))
    coarse = signals["coarse"]
    require(not coarse["stationary_nonzero"], "nonzero static difference")
    return {"pulse": coarse["adjusted_8"], "old": coarse["standard_8"],
            "pixels": signals["pixels"]["changed"]}


def fill(vm, frames, scene, letter, refresh, filled, *, physical_key=None):
    if refresh:
        corpus.setup(vm, scene, filled)
    receipts = [lab.key(vm, physical_key or letter) for _ in range(48)]
    require(all(e["key"] == letter for e in receipts), "wrong physical context keys")
    before = capture.Image.save(frames, capture.stable(vm))
    return before, receipts


def prestate(vm, frames, reference_image):
    before = capture.Image.save(frames, vm.read())
    require(before.content == reference_image.content, "different pre-action frame")
    return before, tonic(frames, reference_image.key, before.key)


def act(vm, frames, before, action):
    require(action in corpus.ACTIONS, "unsupported physical action")
    require(vm.read() == before.content, "pre-action state changed during selection")
    events = []
    vm.device.log = events.append
    started = monotonic_ns()
    event = None if action == "idle" else lab.key(vm, action)
    effect = desktop.next_picture(vm, started / 1e9)
    elapsed_us = (monotonic_ns() - started) // 1_000
    after = capture.Image.save(frames, effect)
    return {
        "action": action, "reports": [r["values"] for r in events if r["type"] == "keys"],
        "event": event, "elapsed_us": elapsed_us, "before": before.key, "after": after.key,
        **feedback(before.content, after.content),
    }


def restore(vm, frames, before, letter, action):
    # Every actual key gets exactly the same cleanup within a context.
    # No readout, inferred efficacy or model decision selects the cleanup branch.
    if action in lab.QCODE:
        capture.erase(vm)
        receipt = lab.key(vm, letter)
        require(receipt["key"] == letter, "wrong cleanup key")
    else:
        receipt = None
    restored = capture.Image.save(frames, desktop.next_picture(vm, monotonic_ns() / 1e9))
    require(restored.content == before.content, "failed to restore the same physical context")
    return {"restored": restored.key, "refill": receipt}
