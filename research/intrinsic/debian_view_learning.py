"""Capture, adapt and test a Debian observer with a separate frozen control."""

import argparse
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import time

from observatory import classroom, file_choice as bench, journal
from observatory.rig import now
from . import debian_development as lab, lookup_score, tolerance_build, tolerance_study
from .anticipation_study import header
from .audit import require
from .exposure import filter_frame
from .folder_lines import image
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .local_study import capture_turn
from .terminal_audit import N, TICKS


REPORT = Path(__file__).with_name("DEBIAN-ANSICHTSLERNEN.md")
SECOND_REPORT = REPORT.with_name("DEBIAN-ZWEITER-LERNBLOCK.md")
ARMS = {"first": ("plastic", "frozen"), "second": ("recall", "direct", "frozen")}
SECOND_NAMES = (("Bivox", "Ymoox"), ("Bivoy", "Xmoox"))
SECOND_QUESTIONS = (
    "Find the opening letter of the final directory name.",
    "Find the ending letter of the initial directory name.",
)


def learning_design():
    return [(pair, role, ordinary) for pair in lab.KNOWN for role in (0, 1) for ordinary in (True, False)]


def test_design(stage="first"):
    pairs, count, seed = (SECOND_NAMES, 6, 20261219) if stage == "second" else (lab.NAMES, 4, 20261218)
    cases = [(pair, q) for pair in pairs for q in range(count)]
    random.Random(seed).shuffle(cases)
    return cases


def show_question(device, question):
    if question < 4:
        lab.present(device, question)
    else:
        lab.write_question(device, SECOND_QUESTIONS[question - 4])


def oracle(origin, guest, folder):
    reference = tolerance_build.verify(origin / "H275")
    require(reference["iso"] == (guest / "iso.sha256").read_text().split()[0], "different Debian image")
    cases = [("second", pair, q) for pair, q in test_design("second")]
    with bench.record(guest, folder, lab.BLANK) as (device, camera, take, tmp):
        devices = classroom.check_device(device.stream, guest, training=False)
        images = lab.calibrate(device, take, tmp, folder, cases, present_question=show_question)
    journal.store(folder / "meta.json", dict(oracle=images, stage="second", iso=reference["iso"],
                  devices=devices, clock=camera.start, hashes={p: journal.fingerprint(folder / p)
                  for p in ("actions.jsonl", "clock.jsonl", "guest.mp4")}))


@contextmanager
def arm_process(arm, candidate, start, save=None, *, tick):
    flags = {"NERVA_VIEW_PLASTICITY": "0" if arm == "frozen" else "1",
             "NERVA_VIEW_SOURCE": "recall" if arm == "recall" else "direct"}
    previous = {key: os.environ.get(key) for key in flags}
    with ExitStack() as stack:
        try:
            os.environ.update(flags)
            instance = stack.enter_context(process(candidate, N, start, save, expected_tick=tick))
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        yield instance


def open_online(stack, candidate, start, destination, stage):
    destination.mkdir(mode=0o700)
    tick = header(start)["tick"]
    queries = {}
    for arm in ARMS[stage]:
        _, queries[arm] = stack.enter_context(arm_process(arm, candidate, start, destination / f"{arm}.nvm", tick=tick))
    return queries


def capture(origin, guest, folder, candidate=None, start=None, online=None, stage="first"):
    reference = tolerance_build.verify(origin / "H275")
    require(reference["iso"] == (guest / "iso.sha256").read_text().split()[0], "different Debian image")
    require((candidate is None) == (start is None) == (online is None), "provide all online arguments")
    samples = []
    with bench.record(guest, folder, lab.BLANK) as (device, camera, take, tmp), ExitStack() as stack:
        plan = folder / "protocol.md"
        plan.write_bytes((SECOND_REPORT if stage == "second" else REPORT).read_bytes())
        devices = classroom.check_device(device.stream, guest, training=False)
        queries = open_online(stack, candidate, start, online, stage) if online else {}
        raw, filtered = tmp / "original.ppm", tmp / "sensor.ppm"
        last = None
        for i, (pair, role, ordinary) in enumerate(learning_design()):
            if pair != last:
                lab.fixture(device, pair)
                for key in ("l", "s", "ret"):
                    device.tap([key], "fixture")
                time.sleep(.65)
                last = pair
            device.log(dict(t=now(), origin="extern", type="view", values=[i, role, ordinary]))
            if stage == "second":
                show_question(device, (2 if ordinary else 4) + role)
            elif ordinary:
                tolerance_study.present(device, 43+role)
            else:
                lab.present(device, 2+role)
            t = take(raw)
            filter_frame(raw, filtered)
            sample = dict(pair=pair, role=role, ordinary=ordinary, captured=t,
                          image=journal.save_frame(folder, raw), sensor=journal.save_frame(folder, filtered))
            if queries:
                sample["online"] = {arm: query(filtered, []) for arm, query in queries.items()}
            samples.append(sample)
            print(i, pair, role, ordinary, flush=True)
    journal.store(folder / "meta.json", dict(samples=samples, iso=reference["iso"], clock=camera.start,
                  devices=devices, stage=stage, plan=journal.fingerprint(plan),
                  hashes={p: journal.fingerprint(folder / p)
                          for p in ("actions.jsonl", "clock.jsonl", "guest.mp4", "protocol.md")}))
    if online:
        journal.store(online / "meta.json", dict(before=journal.fingerprint(start), stage=stage,
                      exposure=journal.fingerprint(folder / "meta.json"), candidate=journal.fingerprint(candidate),
                      arms={arm: journal.fingerprint(online / f"{arm}.nvm") for arm in ARMS[stage]}))


def unchanged_binding(checkpoint):
    return {k: v for k, v in checkpoint["binding"].items() if k != "views"}


def observe_samples(archive, query, samples, frame):
    events = []
    for row in samples:
        journal.restore_frame(archive, row["sensor"], frame)
        result = query(frame, [])
        events.append(dict(sensor=row["sensor"], views=result["displacement"]["views"],
                           keys=result["keys"], binding=result["binding"]["fired"]))
    return events


def adapt(origin, archive, candidate, start, folder, swap=False):
    reference = tolerance_build.verify(origin / "H275")
    require(sizes(candidate) == reference["dims"], "incompatible observer")
    meta = json.loads((archive / "meta.json").read_text())
    stage = meta.get("stage", "first")
    require(meta["iso"] == reference["iso"], "different Debian exposure image")
    require(all(journal.fingerprint(archive / p) == h for p, h in meta["hashes"].items()), "changed exposure")
    folder.mkdir(mode=0o700)
    base = header(start)
    prior_entries = base["binding"].get("views", {}).get("entries", [])
    if stage == "second":
        require(base["tick"] == 36272 and len(prior_entries) == 2
                and all(e["confirmations"] == 2 and not e["conflict"] for e in prior_entries),
                "second block requires the two previously confirmed associations")
    require(unchanged_binding(base) == unchanged_binding(header(origin / "H275/course.nvm")),
            "changed pre-existing optical contacts")
    weights = ("prediction", "source", "required")
    records = {}
    plan = learning_design()
    samples = meta["samples"]
    require(len(samples) == len(plan) and all((tuple(r["pair"]), r["role"], r["ordinary"]) == spec
            for spec, r in zip(plan, samples, strict=True)), "changed learning order")
    if swap:
        order = [i+j for i in range(0, len(samples), 4) for j in (0, 3, 2, 1)]
        samples = [samples[i] for i in order]
    for arm in ARMS[stage]:
        out = folder / f"{arm}.nvm"
        budget(folder, N, reference["dims"], 0)
        with TemporaryDirectory() as work, arm_process(arm, candidate, start, out, tick=base["tick"]) as (_, query):
            events = observe_samples(archive, query, samples, Path(work) / "sensor.ppm")
        after = header(out)
        require(after["tick"] == base["tick"] + TICKS*len(plan)
                and all(after[key] == base[key] for key in weights)
                and unchanged_binding(after) == unchanged_binding(base), "changed earlier memory weights")
        entries = after["binding"]["views"]["entries"]
        confirmed = sum(e["confirmations"] == 2 and not e["conflict"] for e in entries)
        records[arm] = dict(sha=journal.fingerprint(out), tick=after["tick"], events=events,
                            associations=confirmed, retained=sum(e in entries for e in prior_entries),
                            recalled_updates=sum(e["views"].get("recalled_updates", 0) for e in events))
        print(arm, {k: records[arm][k] for k in ("associations", "retained", "recalled_updates")}, flush=True)
    journal.store(folder / "meta.json", dict(candidate=journal.fingerprint(candidate), swap=swap,
                  stage=stage, exposure=journal.fingerprint(archive / "meta.json"),
                  before=journal.fingerprint(start), arms=records))


def conflict(archive, candidate, state_dir, folder):
    exposure = json.loads((archive / "meta.json").read_text())
    learned = json.loads((state_dir / "meta.json").read_text())
    start = state_dir / "recall.nvm"
    base = learned["arms"]["recall"]
    require(exposure["stage"] == learned["stage"] == "second" and not learned["swap"]
            and learned["candidate"] == journal.fingerprint(candidate) and base["sha"] == journal.fingerprint(start)
            and learned["exposure"] == journal.fingerprint(archive / "meta.json"), "different second block")
    first, derived, opposite = exposure["samples"][:3]
    paired = [opposite, first]
    probes = [first, derived]
    folder.mkdir(mode=0o700)
    results = {}
    with TemporaryDirectory() as work:
        frame = Path(work) / "sensor.ppm"
        for arm in ("recall", "frozen"):
            endpoint = folder / f"{arm}.nvm"
            with arm_process(arm, candidate, start, endpoint, tick=base["tick"]) as (_, query):
                updates = observe_samples(archive, query, paired, frame)
            after = header(endpoint)
            with arm_process("frozen", candidate, endpoint, tick=base["tick"] + TICKS * len(paired)) as (_, query):
                responses = observe_samples(archive, query, probes, frame)
            entries = after["binding"]["views"]["entries"]
            results[arm] = dict(sha=journal.fingerprint(endpoint), updates=updates, probes=responses,
                                conflicting=sum(e["conflict"] for e in entries))
    journal.store(folder / "meta.json", dict(candidate=learned["candidate"], exposure=learned["exposure"],
                  before=base["sha"], arms=results))
    print({arm: dict(conflicting=r["conflicting"], matched=[p["views"]["matched"] for p in r["probes"]],
                     keys=[p["keys"] for p in r["probes"]]) for arm, r in results.items()}, flush=True)


def anchor_file(anchor, stage):
    return anchor / ("meta.json" if stage == "second" else "audit.json")


def test(origin, guest, candidate, state_dir, anchor, folder, arm):
    reference = tolerance_build.verify(origin / "H275")
    require(reference["iso"] == (guest / "iso.sha256").read_text().split()[0], "different Debian image")
    learned = json.loads((state_dir / "meta.json").read_text())
    stage = learned.get("stage", "first")
    state = state_dir / f"{arm}.nvm"
    saved = learned["arms"][arm]
    require(saved["sha"] == journal.fingerprint(state) and learned["candidate"] == journal.fingerprint(candidate),
            "changed observer or state")
    cases = test_design(stage)
    meta = dict(arm=arm, stage=stage, cases=cases, checkpoint=saved["sha"], observer=learned["candidate"],
                anchor=journal.fingerprint(anchor_file(anchor, stage)), runs=[])
    with bench.record(guest, folder, lab.BLANK) as (device, camera, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        journal.store(folder / "meta.json", meta)
        peak = 0
        for i, (pair, question) in enumerate(cases):
            guard = budget(folder, N, reference["dims"], peak)
            lab.fixture(device, pair)
            previous = []
            with arm_process("frozen", candidate, state, tick=saved["tick"]) as (info, query):
                for slot in range(lab.WINDOWS):
                    if slot == lab.HANDOVER:
                        show_question(device, question)
                    obs = capture_turn(device, take, tmp, folder, query, previous,
                                       "own" if slot else "preview", -1, slot, saved["tick"] + slot*TICKS)
                    print(journal.compact(dict(i=i*lab.WINDOWS+slot, trial=i, slot=slot, **obs)), file=log, flush=True)
                    previous = obs["sent"]
            peak = max(peak, info["peak"])
            require(peak < guard["reserve"], "unexpected memory use")
            meta["runs"].append(info)
            journal.store(folder / "meta.json", meta)
            print(arm, i, pair, question, flush=True)
    meta["hashes"] = {p: journal.fingerprint(folder / p)
                      for p in ("actions.jsonl", "clock.jsonl", "journal.jsonl", "guest.mp4")}
    journal.store(folder / "meta.json", meta)


def audit(origin, anchor, folder):
    meta = json.loads((folder / "meta.json").read_text())
    ref = json.loads((anchor / "meta.json").read_text())
    stage = meta.get("stage", "first")
    if stage == "second":
        require(ref["stage"] == stage and all(journal.fingerprint(anchor / p) == h for p, h in ref["hashes"].items()),
                "changed second-block oracle")
    require(meta["anchor"] == journal.fingerprint(anchor_file(anchor, stage))
            and all(journal.fingerprint(folder / p) == h for p, h in meta["hashes"].items()), "changed test or oracle")
    book = lookup_score.reference(origin / "H277")
    listings = {tuple(row["pair"]): image(anchor, row["image"])[1] for row in ref["oracle"]["listings"]}
    bands = {int(q): image(anchor, key)[0] for q, key in ref["oracle"]["questions"].items()}
    with (folder / "journal.jsonl").open() as stream:
        rows = [json.loads(line) for line in stream]
    cases = test_design(stage)
    require(len(rows) == len(cases)*lab.WINDOWS and meta["cases"] == json.loads(json.dumps(cases)), "changed design")
    lab.verify_motor_events(folder, rows, meta)
    results = []
    for i, (pair, q) in enumerate(cases):
        batch = rows[i*lab.WINDOWS:(i+1)*lab.WINDOWS]
        require(all(row["net"]["displacement"]["views"]["updated"] == 0 for row in batch), "training during test")
        observed = lab.score_trial(folder, batch, pair, q, listings[pair], bands[q], book)
        results.append(dict(trial=i, pair=pair, question=q, **observed,
                            matches=batch[lab.HANDOVER]["net"]["displacement"]["views"]["matched"]))
    summary = dict(old=sum(r["passed"] for r in results if r["question"] < 2),
                   listed=sum(r["listing"] for r in results))
    new = 4 if stage == "second" else 2
    summary["new"] = sum(r["passed"] for r in results if r["question"] >= new)
    if stage == "second":
        summary["prior_learned"] = sum(r["passed"] for r in results if 2 <= r["question"] < new)
    journal.store(folder / "audit.json", dict(arm=meta["arm"], stage=stage, summary=summary, results=results))
    print(summary, flush=True)


def replay(candidate, start, record, mode):
    """Check the old trajectory or replay to the first changed physical action."""
    meta = json.loads((record / "meta.json").read_text())
    require(journal.fingerprint(record / "journal.jsonl") == meta["hashes"]["journal.jsonl"], "changed recorded vision")
    with (record / "journal.jsonl").open() as stream:
        rows = [json.loads(line) for line in stream]
    output = []
    if mode == "legacy":
        trial = 7
        batch = rows[trial*lab.WINDOWS:(trial+1)*lab.WINDOWS]
        require(journal.fingerprint(start) == meta["runs"][trial]["before"], "different archived start")
        indices = [trial]
    elif mode == "swapped":
        indices = [i for i, (_, q) in enumerate(meta["cases"]) if q >= 2]
    else:
        indices = list(range(len(meta["cases"])))
        require(journal.fingerprint(start) == meta["checkpoint"]
                and journal.fingerprint(candidate) == meta["observer"], "different test checkpoint or observer")
    tick = header(start)["tick"]
    with TemporaryDirectory() as work:
        frame = Path(work) / "sensor.ppm"
        for i in indices:
            batch = rows[i*lab.WINDOWS:(i+1)*lab.WINDOWS]
            with arm_process("frozen", candidate, start, tick=tick) as (_, query):
                difference = None
                for row in batch:
                    journal.restore_frame(record, row["sensor"], frame)
                    net = query(frame, row["executed"])
                    if mode == "legacy":
                        net["displacement"].pop("views")
                        require(exact(net, row["net"]), "rebuilt observer diverged from H275")
                    elif mode == "same":
                        require(exact(net, row["net"]), "different native observation on replay")
                    if (net["keys"] if row["slot"] else []) != row["sent"]:
                        difference = dict(slot=row["slot"], recorded=row["sent"], actual=net["keys"])
                        break
            if mode != "swapped":
                require(difference is None, "changed decision on replay")
            output.append(dict(trial=i, windows=row["slot"]+1, difference=difference))
    journal.store(record / f"view-replay-{mode}.json", dict(observer=journal.fingerprint(candidate),
                  start=journal.fingerprint(start), mode=mode, results=output))
    print(output, flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="experiment", required=True)
    for mode, fields in (("capture", ("guest", "folder")), ("oracle", ("guest", "folder")),
                         ("adapt", ("archive", "candidate", "start", "folder")),
                         ("test", ("guest", "candidate", "state_dir", "anchor", "folder")),
                         ("audit", ("anchor", "folder"))):
        cmd = sub.add_parser(mode)
        cmd.add_argument("origin", type=lambda p: Path(p).resolve())
        for field in fields:
            cmd.add_argument(field, type=lambda p: Path(p).resolve())
        if mode == "test":
            cmd.add_argument("arm", choices=sorted({arm for arms in ARMS.values() for arm in arms}))
        if mode == "adapt":
            cmd.add_argument("--swap", action="store_true")
        if mode == "capture":
            cmd.add_argument("--stage", choices=tuple(ARMS), default="first")
            for name in ("candidate", "start", "online"):
                cmd.add_argument(f"--{name}", type=lambda p: Path(p).resolve())
    cmd = sub.add_parser("replay")
    for field in ("candidate", "start", "record"):
        cmd.add_argument(field, type=lambda p: Path(p).resolve())
    cmd.add_argument("mode", choices=("legacy", "swapped", "same"))
    cmd = sub.add_parser("conflict")
    for field in ("archive", "candidate", "state_dir", "folder"):
        cmd.add_argument(field, type=lambda p: Path(p).resolve())
    args = vars(parser.parse_args())
    selected = args.pop("experiment")
    dict(capture=capture, oracle=oracle, adapt=adapt, conflict=conflict, test=test, audit=audit, replay=replay)[selected](**args)
    if selected == "test":
        audit(args["origin"], args["anchor"], args["folder"])
