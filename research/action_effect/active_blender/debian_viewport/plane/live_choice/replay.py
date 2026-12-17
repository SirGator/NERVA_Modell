"""Check the sensory and keyboard chain and optionally repeat the exact native messages."""

import json

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture as c


def validate_exposure(samples):
    source = runner.load(c.optics.ARCHIVE)
    c.optics.summarize(source)
    pairs = {tuple(p["pair"]): p["pulse"] for p in source["phasic"]}
    edges, codes = set(), {}
    for packet, r in zip(samples, source["rows"][1:9], strict=True):
        expected = {"op": "experience", "motor": c.KEYS.index(r["key"]), "tonic": packet["tonic"],
                    "pulses": pairs[r["before"], r["after"]]}
        require(packet == expected and packet["pulses"], "different measured experience")
        c.optics.packets(packet["tonic"], 64)
        a, b = tuple(r["before_pose"]), tuple(r["after_pose"])
        require(codes.setdefault(a, packet["tonic"]) == packet["tonic"], "inconsistent appearance")
        edges.add((a, b))
    require(len(edges) == 8 and len(codes) == 5, "incomplete pre-exposure")
    return edges


def check(session, samples, request=None):
    arm = session["arm"]
    native, frozen = arm != "uniform", arm == "frozen"
    require(session["seed"] == c.SEED and not session["error"] and session["readonly"] == [True, True] and
            len(session["rows"]) == 32, "invalid physical session")
    require(session["init"] == (c.INVENTORY if native else None), "wrong network")
    require(native or not session["practice"], "random controller trained")
    require(session["rows"][0]["tonic"] == samples[0]["tonic"], "changed starting input")

    def exchange(payload, expected):
        if request is not None:
            require(runner.encode(request(payload)) == runner.encode(expected), "native response mismatch")

    prior = None
    if native:
        exchange(c.initial(arm), session["init"])
        for n, (payload, response) in enumerate(zip(samples * 2, session["practice"], strict=True), 1):
            exchange(payload, response)
            c.live.audit.verify_receipt(payload, response, n, frozen)
            prior = response
    random = c.Random(c.SEED ^ 0xD17E)
    start, pose = session["rows"][0]["before"], [0, 0]
    first = {tuple(pose): start}
    for n, row in enumerate(session["rows"], 17):
        key, target = row["key"], row["after_pose"]
        require(row["before"] == start and row["before_pose"] == pose and row["step"] == n and
                0 < row["display_us"] <= row["elapsed_us"], "broken physical chronology")
        c.plane.receipt(pose, key, target, row["reports"], row["event"])
        start, pose = row["after"], target
        first.setdefault(tuple(pose), start)
        for k in ("tonic", "old", "pulse"):
            c.optics.packets(row[k], 64)
        proposal, receipt = row["proposal"], row["receipt"]
        if native:
            exchange({"op": "propose", "tonic": row["tonic"]}, proposal)
            require(c.chosen(proposal, prior, n) == key, "unconfirmed motor decision")
            payload = c.feedback(key, row["pulse"])
            exchange(payload, receipt)
            c.live.audit.verify_receipt(payload, receipt, n, frozen)
            prior = receipt
        else:
            require(proposal is None and receipt is None and random.choice(c.KEYS) == key, "random arm changed")
    if frozen:
        receipts = session["practice"] + [r["receipt"] for r in session["rows"]]
        require(all(r["outcome_weights"] == receipts[0]["outcome_weights"] for r in receipts),
                "frozen trace changed")
    return first


def native(session, samples, binary):
    require(fingerprint(binary) == c.linear.BINARY, "changed executable")
    with (c.nullcontext() if session["arm"] == "uniform" else c.live.engine.host(binary)) as request:
        return check(session, samples, request)


def private(folder, session, first):
    require(runner.load(folder / "completed.json.gz") == session, "guest completion mismatch")
    rows = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
    require(rows == session["rows"], "raw journal mismatch")
    if session["arm"] != "uniform":
        require(runner.load(folder / "exposure.json.gz") == session["practice"], "changed exposure")
    frames = folder / "frames"
    native = c.live.display.prior.sensors(frames, rows)
    effects = {tuple(r["pair"]): r for r in native["effects"]}
    for r in rows:
        require(native["tonic"][r["before"]] == r["tonic"] and all(
            effects[r["before"], r["after"]][k] == r[k] for k in ("pixels", "old", "pulse")),
            "native input recalculation failed")
    rgb = {d: c.live.ROOM.desktop.read_rgb(frames, d) for d in native["tonic"]}
    return c.optics.measure(rows, rgb, first)
