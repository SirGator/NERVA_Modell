"""Offline E3/E4 audit against a complete E2b archive. Never connects to a guest."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import ARMS, require, verify_actions as verify_parent, winner
from .run import BINARY, KEYS, circuit
from .transfer import verify_actions

TRANSFER = ("chain", "cursor", "font")
ADAPT = ("shift", "zoom", "retention")
TRAIN = 624
REPETITIONS = 8
PRACTICE = REPETITIONS * len(KEYS)
WINDOW = 50_000
FROZEN = ("increase", "decrease", "formed", "removed", "movement")


def archive(folder, binary_hash):
    meta = json.loads((folder / "meta.json").read_text())
    require(meta.get("completed") and meta["binary"] == binary_hash, f"incomplete or wrong build in {folder}")
    for name in ("journal.jsonl", "actions.jsonl", "clock.jsonl", "guest.mp4"):
        require(journal.fingerprint(folder / name) == meta["hashes"][name], f"changed {folder / name}")
    return meta, list(journal.entries(folder))


def restore(folder, rows, work):
    """Verify every distinct full RGB exposure, including the answer images."""
    images = {}
    work.mkdir()
    for r in rows:
        for field in ("before", "after", "answer"):
            key = r[field]
            if key not in images:
                # Keep filenames independent of image content. restore_frame checks
                # the key against the decoded dimensions and every RGB byte.
                path = work / f"{len(images)}.ppm"
                journal.restore_frame(folder, key, path)
                with path.open("rb") as stream:
                    require(stream.readline() == b"P6\n" and stream.readline() == b"1280 800\n",
                            f"unexpected screen size at {r['i']}")
                images[key] = path
    return images


def check_rows(rows, meta, trained):
    rng = random.Random(meta["seed"])
    adapt = meta.get("adapt", False)
    phases = ("practice",)*REPETITIONS + ADAPT if adapt else TRANSFER
    schedule = [(phase, port) for phase in phases for port in rng.sample(range(len(KEYS)), len(KEYS))]
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    require(len(rows) == len(schedule), f"expected {len(schedule)} observations")
    restarts = [i for i in range(1, len(rows)) if rows[i]["pid"] != rows[i-1]["pid"]]
    require(restarts == ([PRACTICE] if adapt else []), "unexpected process boundary")
    if adapt:
        require(meta["restart_at"] == PRACTICE, "incorrect adaptation boundary")
    last = meta["clock"]
    for i, (r, (phase, index)) in enumerate(zip(rows, schedule, strict=True)):
        issue = f"{phase} row {i}"
        practice = phase == "practice"
        expected = None if practice else KEYS[index]
        require(r["i"] == i and r["phase"] == phase and r["expected"] == expected
                and "noise" not in r and "proposed" not in r, issue+" stimulus order")
        times = [r[k] for k in ("t", "seen", "decided", "captured", "sampled")]
        require(all(type(t) is int for t in times) and times == sorted(times) and last <= times[0],
                issue+" observation order")
        last = times[-1]
        net = r["net"]
        end = (TRAIN+i+1)*WINDOW
        require(net["start"] == end-WINDOW+1 and net["end"] == end, issue+" model clock")
        # During adaptation the external port controls the device. The
        # simultaneous visual readout has no authority over this key.
        choice = winner(net["drive"])
        require(type(net["choice"]) is type(choice) and net["choice"] == choice, issue+" motor readout")
        if practice:
            require(net["neurons"] == trained["neurons"] and
                    net["synapses"] == trained["synapses"]+net["formed"]-net["removed"], issue+" growth")
            trained = net
        else:
            require(all(net[k] == 0 for k in FROZEN) and
                    all(net[k] == trained[k] for k in ("neurons", "synapses", "edges")), issue+" plasticity")
        port = index if practice else choice
        require(type(r["port"]) is type(port) and r["port"] == port, issue+" port")
        require(r["sent"] == (None if port is None else table[port]), issue+" physical key")
    return table


def camera(folder, meta, rows):
    frames = repeated = 0
    observed = 0
    last = meta["clock"]-1
    for line in (folder / "clock.jsonl").read_text().splitlines():
        c = json.loads(line)
        require(c["start"] == meta["clock"] and c["fps"] == 10 and c["captured"] > last and
                c["repeated"] >= 0 and c["frame"] == frames+c["repeated"], "camera clock")
        if not frames:
            require(not c["repeated"] and c["captured"] <= rows[0]["t"], "late camera start")
        last = c["captured"]
        if observed < len(rows) and rows[observed]["decided"] <= last:
            observed += 1
            require(observed == len(rows) or last < rows[observed]["decided"], "camera missed a trial")
        frames = c["frame"]+1
        repeated += c["repeated"]
    require(last >= rows[-1]["sampled"], "early camera stop")
    return dict(frames=frames, repeated=repeated)


def pixels(rows):
    # A clock tick, blinking cursor or other desktop change also changes the
    # full-frame digest. Report these comparisons separately from key scores.
    counts = {r["phase"]: Counter() for r in rows}
    for i, r in enumerate(rows):
        c = counts[r["phase"]]
        c["observations"] += 1
        c["visible_change"] += r["before"] != r["after"]
        c["stimulus_matches_answer"] += r["after"] == r["answer"]
        c["returned_to_start"] += r["before"] == r["answer"]
        if r["phase"] != "practice":
            c["pixel_key_disagreement"] += (r["after"] == r["answer"]) != (r["sent"] == r["expected"])
        if i+1 < len(rows) and rows[i+1]["phase"] == r["phase"]:
            field = "answer" if r["phase"] == "chain" else "before"
            c["transitions"] += 1
            c["next_view_matches"] += r[field] == rows[i+1]["before"]
    return counts


def summarize(rows, codes):
    scores = {}
    for phase in dict.fromkeys(r["phase"] for r in rows):
        pairs = [(r["expected"], key) for r, key in zip(rows, codes, strict=True) if r["phase"] == phase]
        scores[phase] = dict(correct=sum(x == y for x, y in pairs), silent=sum(y is None for _, y in pairs),
                             outputs="".join(y or "-" for _, y in sorted(pairs)),
                             order="".join(x for x, _ in pairs), responses="".join(y or "-" for _, y in pairs))
    return scores


def comparisons(scores):
    # E1 treats fixed_field as a sensor comparison. Early exposure is also
    # separate from the negative controls. Leave visual review to the reader.
    controls = ("frozen", "no_copy", "late", "block", "swapped", "random")
    result = {}
    for phase, measured in scores["plastic"].items():
        result[phase] = dict(l=measured["outputs"][KEYS.index("l")], s=measured["outputs"][KEYS.index("s")],
                             best_negative=max(scores[arm][phase]["correct"] for arm in controls))
        if "prior" in scores:
            # Compare matched keys. The net score difference can hide losses
            # offset by newly acquired responses.
            prior = scores["prior"][phase]["outputs"]
            pairs = list(zip(KEYS, prior, measured["outputs"], strict=True))
            gained = "".join(k for k, old, new in pairs if old != k == new)
            lost = "".join(k for k, old, new in pairs if old == k != new)
            result[phase].update(gained=len(gained), lost=len(lost), gained_keys=gained, lost_keys=lost)
    return result


def audit(parent, folder, binary=BINARY):
    binary_hash = journal.fingerprint(binary)
    original, previous = archive(parent, binary_hash)
    meta, rows = archive(folder, binary_hash)
    adapt = meta.get("adapt", False)
    transfer = meta.get("transfer", False)
    require(original.get("noise") is True and not meta.get("noise") and
            ((adapt is True and transfer is False) or (transfer is True and adapt is False)),
            "expected E2b followed by E3 or E4")
    require(meta["parent_seed"] == original["seed"] and meta["layout"] == original["layout"] and
            meta["iso"] == original["iso"] and meta["depression"] == original["depression"] and
            meta["parent_journal"] == original["hashes"]["journal.jsonl"], "wrong E2b parent")
    initial = meta["initial"] if adapt else meta["checkpoint"]
    require(journal.fingerprint(folder / "trained.nvm") == initial, "changed E2b checkpoint")
    if adapt:
        require(journal.fingerprint(folder / "adapted.nvm") == meta["checkpoint"], "changed E4 checkpoint")
    verify_parent(parent, previous, original)
    history = previous[:TRAIN]  # Omit the parent's original 52 test observations.
    table = check_rows(rows, meta, history[-1]["net"])
    adaptation, probes = (rows[:PRACTICE], rows[PRACTICE:]) if adapt else ([], rows)
    events = verify_actions(folder, rows, meta)
    clock = camera(folder, meta, rows)

    with TemporaryDirectory() as temp:
        work = Path(temp)
        learning = restore(parent, previous, work / "parent")
        images = restore(folder, rows, work / "transfer")
        options = dict(depression=original["depression"], noise_seed=original["seed"])

        def practice(query, arm, samples, frames, *, noisy):
            name = "E2b" if noisy else "E4"
            for r in samples:
                if noisy:
                    proposal = query.exploration()
                    if arm in ("plastic", "early", "prior"):
                        require(proposal == r["noise"], f"noise divergence at {r['i']}")
                copy = r["port"]
                if arm == "swapped" and copy is not None:
                    copy = len(KEYS)-1-copy
                net = query(frames[r["before"]], frames[r["after"]], copy)
                if arm in ("plastic", "prior"):
                    require(net == r["net"], f"{name} replay divergence at {r['i']}")

        def test(query, arm):
            codes = []
            for r in probes:
                net = query(images[r["before"]], images[r["after"]], None)
                require(all(net[k] == 0 for k in FROZEN), f"{arm} probe changed the network")
                if arm == "plastic":
                    require(net == r["net"], f"probe replay divergence at {r['i']}")
                index = winner(net["drive"])
                require(index == net["choice"], f"{arm} readout mismatch")
                codes.append(None if index is None else table[index])
            return summarize(probes, codes)

        def replay(arm):
            steps = 208 if arm == "early" else TRAIN
            model = "plastic" if arm in ("swapped", "early", "prior") else arm
            # One process crosses every recorded restart. Prior sees the
            # very same E4 probes directly after the original E2b history.
            with circuit(binary, model, noise_steps=steps, **options) as (query, _):
                practice(query, arm, history[:steps], learning, noisy=True)
                if adapt and arm != "prior":
                    practice(query, arm, adaptation, images, noisy=False)
                return arm, test(query, arm)

        # Independently recreate each boundary before testing the resumed
        # process. Both files must match the archived bytes.
        state = work / "recreated.nvm"
        with circuit(binary, save=state, save_at=TRAIN, noise_steps=TRAIN, **options) as (query, _):
            practice(query, "plastic", history, learning, noisy=True)
        require(journal.fingerprint(state) == initial, "checkpoint differs from E2b replay")
        if adapt:
            next_state = work / "adapted.nvm"
            with circuit(binary, resume=state, save=next_state, save_at=TRAIN+PRACTICE) as (query, _):
                practice(query, "plastic", adaptation, images, noisy=False)
            require(journal.fingerprint(next_state) == meta["checkpoint"], "checkpoint differs from E4 replay")
            state = next_state
        with circuit(binary, resume=state) as (query, _):
            resumed = test(query, "plastic")
        with ThreadPoolExecutor(max_workers=4) as pool:
            scores = dict(pool.map(replay, (*ARMS, "prior" if adapt else "early")))
        require(resumed == scores["plastic"], "restart disagreement")
    rng = random.Random(meta["seed"] + 991)
    scores["random"] = summarize(probes, [rng.choice(KEYS) for _ in probes])
    report = dict(seed=meta["seed"], layout=meta["layout"], parent_seed=original["seed"],
                  parent_journal=meta["parent_journal"], digest=meta["hashes"]["journal.jsonl"],
                  checkpoint=meta["checkpoint"], binary=binary_hash, events=events, camera=clock,
                  images=len(images), parent_images=len(learning), pixels=pixels(rows), scores=scores,
                  comparisons=comparisons(scores),
                  replay=dict(practice=TRAIN, uninterrupted=len(probes), resumed=len(probes)))
    if adapt:
        report["initial"] = initial
        report["replay"]["adaptation"] = len(adaptation)
        report["adaptation"] = {key: sum(r["net"][key] for r in adaptation) for key in FROZEN}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    print(journal.compact(audit(args.parent, args.folder, args.binary.resolve())))
