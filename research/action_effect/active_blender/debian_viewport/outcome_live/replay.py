"""Strict hardware, exposure and exact native replay checks, independent of behavior scores."""

from contextlib import nullcontext
from random import Random

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture
from ..native_choice import verify as physical
from ...debian_choice import live


def original_tone(scene):
    if scene == "pilot":
        data = runner.load(capture.PILOT)
        images = [e["before"] for e in data["edges"] if e["pose"] == 0]
    else:
        data = runner.load(capture.TRANSFER)
        images = [s["camera_positions"]["0"] for s in data["sessions"] if s["scene"] == scene]
    require(len(images) == 2 and data["coarse"][images[0]] == data["coarse"][images[1]],
            "inconsistent reference views")
    return data["coarse"][images[0]]


def check(session, request=None):
    seed, arm = session["seed"], session["arm"]
    native, frozen = arm != "uniform", arm == "frozen"
    require(session["scene"] == capture.FAMILIES[seed] and session["error"] is None and
            session["readonly"] == [True, True] and len(session["rows"]) == capture.FREE, "incomplete lap")
    require(session["init"] == (capture.INVENTORY if native else None), "changed graph")
    require(native or not session["practice"], "random sequence learned")
    require(session["rows"][0]["tonic"] == original_tone(session["scene"]), "different initial visual code")

    def exchange(payload, expected):
        if request is not None:
            require(runner.encode(request(payload)) == runner.encode(expected), "native reply changed")

    prior = None
    if native:
        exchange(capture.initial(seed, arm), session["init"])
        for n, (payload, receipt) in enumerate(zip(capture.exposures(seed), session["practice"], strict=True), 1):
            exchange(payload, receipt)
            live.audit.verify_receipt(payload, receipt, n, frozen)
            prior = receipt

    choices = Random(seed ^ 0xD17E)
    start, pose = session["camera_positions"]["0"], 0
    known = {"0": start}
    for n, row in enumerate(session["rows"], live.WARM + 1):
        key, target = row["key"], row["after_pose"]
        require(row["before"] == start and row["before_pose"] == pose and row["step"] == n and
                0 < row["display_us"] <= row["elapsed_us"], "broken physical chronology")
        capture.action.check_receipt(pose, key, target, row["reports"], row["event"])
        start, pose = row["after"], target
        require(row["repeat_exact"] == (known.setdefault(str(pose), start) == start), "bad repeat signal")
        proposal, receipt = row["proposal"], row["receipt"]
        if native:
            exchange({"op": "propose", "tonic": row["tonic"]}, proposal)
            require(live.chosen(proposal, prior, n) == key, "unconfirmed motor decision")
            require(proposal["outcome"]["weights"] == prior["outcome_weights"], "detached local trace")
            payload = live.sensory_request(n, key, row["tonic"], row["pulse"])
            exchange(payload, receipt)
            live.audit.verify_receipt(payload, receipt, n, frozen)
            prior = receipt
        else:
            require(proposal is None and receipt is None and choices.choice(live.KEYS) == key, "random arm changed")
    if frozen:
        receipts = session["practice"] + [r["receipt"] for r in session["rows"]]
        require(all(r["outcome_weights"] == receipts[0]["outcome_weights"] for r in receipts),
                "frozen motor memory changed")
    require(session["camera_positions"] == known, "different camera anchors")


def native(session, binary):
    require(fingerprint(binary) == capture.BINARY, "native engine changed")
    with (nullcontext() if session["arm"] == "uniform" else live.engine.host(binary)) as request:
        check(session, request)


def pixels(session, root):
    if session["arm"] != "uniform":
        source = root / f"{session['seed']}-{session['arm']}" / "exposure.json.gz"
        require(runner.load(source) == session["practice"], "changed practice")
    return physical.private_session(session, root)
