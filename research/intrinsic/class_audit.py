"""Offline H101/H102 audit. Never connect to a guest, partner or input device."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image

from observatory import audit_task, instruction, journal, partner, teaching_audit
from . import class_scale as c, exposure, hundred_audit as h
from .audit import require


# Acquisition revision bb0fa096. The current controller also supports H102.
H101_CONTROLLER = "6317aaddda9449dcd29ec9c6dfc9982b9c17284136e293322546dce10b3d45f6"
SCREENS = ("initial", "clock", "composed", "destination", "saved", "start")
DEVICES = ["compat_monitor0", "compat_monitor1", "parallel0", "serial0"]


def score(task, text):
    require(task in c.TASKS and set(text) <= set("ad"), "unexpected task or alphabet")

    def hits(word):
        return len(word) == 4 and (word.count("a") == 2 if task == "equal" else len(set(word)) == 1)

    return dict(primary=hits(text), first_four=hits(text[:4]), prefix=text[:4],
                extra=max(0, len(text)-4), missing=max(0, 4-len(text)))


def expected_setup(task):
    """Full external action prefix, including the panel and Mousepad launch."""
    if task is None:
        return [("classroom", ["interactive"]), ("keys", ["f3"]), ("keys", []), ("handover", [])]
    events = [("document", ["open"])]

    def tap(keys):
        events.extend([("keys", keys), ("keys", [])])

    def click(x, y, button="left"):
        events.extend([("abs", [round(x*32767/1279), round(y*32767/799)]),
                       ("button", [button, True]), ("button", [button, False])])

    click(1132, 12, "right")
    for x, y in ((1178, 73), (332, 423), (129, 487), (320, 527)):
        click(x, y)
    tap(["end"])
    tap(["ret"])
    click(215, 569)
    tap(["ctrl", "a"])
    tap(["minus"])
    for x, y in ((212, 489), (379, 619), (309, 673), (640, 400)):
        click(x, y)
    for keys in (["alt", "f2"], ["ctrl", "a"], *instruction.keypresses("mousepad"), ["ret"]):
        tap(keys)
    events.append(("compose", []))
    for keys in instruction.keypresses(c.TASKS[task]):
        tap(keys)
    events.append(("save", []))
    for keys in (["ctrl", "s"], ["ctrl", "a"], *instruction.keypresses(instruction.DOCUMENT), ["ret"]):
        tap(keys)
    return events + [("handover", [])]


def controls(fork, meta, rows, actions, previous, prior):
    setup = expected_setup(fork.task)
    prefix = actions[:len(setup)]
    require([(e["type"], e["values"]) for e in prefix] == setup and
            all(e["origin"] == "extern" for e in prefix), "external preparation")
    times = [e["t"] for e in actions]
    require(times == sorted(times) and meta["clock"] <= times[0] and
            prefix[-1]["t"] <= rows[0]["t"], "handover or device clock")
    if fork.task:
        require(audit_task.audit_document(meta, prefix) == c.TASKS[fork.task], "assignment")
    events = iter(actions[len(setup):])
    prev, ever = prior["core"], prior["ever"]
    require(len(rows) == fork.steps and previous == meta["previous"], "initial state")
    for i, row in enumerate(rows):
        require((row["i"], row["slot"], row["cells"], row["seed"], row["trial"],
                 row["teaching"], row["task"]) ==
                (i, i, fork.cells, c.SEED, *fork), "window order or branch")
        require(row["executed"] == previous, "motor echo")
        prev, ever = h.check_net(row, fork.tick+4*i, prev, ever)
        require(row["t"] <= row["decided"] <= row["released"], "decision clock")
        if row["sent"]:
            for values in (row["sent"], []):
                e = next(events, None)
                require(e and (e["origin"], e["type"], e["values"]) == ("neuronal", "keys", values)
                        and row["decided"] <= e["t"] <= row["released"], "physical tap")
        previous = row["sent"]
        if i+1 < len(rows):
            t = rows[i+1]["t"]
            require(t-row["t"] >= 1_800_000 and
                    t-row["released"] >= (150_000 if fork.task else 1_800_000), "observation interval")
        else:
            require(row["final_t"]-row["released"] >= (1_000_000 if fork.task else 3_000_000)
                    and row["final_image"], "missing final display")
    require(next(events, None) is None and meta["last_sent"] == previous, "extra controls or final echo")


def camera(folder, meta, rows):
    # The independent 10 Hz film must cover every action. The final still
    # is taken outside the sensor sequence and can fall between camera frames.
    through_actions = [*rows[:-1], dict(rows[-1], final_t=rows[-1]["released"])]
    result = h.read_camera(folder, meta["clock"], through_actions)
    clock = h.lines(folder/"clock.jsonl")
    last = clock[-1]["captured"]
    gap = rows[-1]["final_t"]-last
    require(last <= meta["process"]["saving"] and gap <= 200_000, "camera or final still gap")
    media = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-count_packets", "-show_entries",
        "stream=codec_type,width,height,avg_frame_rate,nb_read_packets", "-of", "json",
        str(folder/"guest.mp4")]))
    stream, = media["streams"]
    require((stream["codec_type"], stream["width"], stream["height"], stream["avg_frame_rate"],
             int(stream["nb_read_packets"])) == ("video", 1280, 800, "10/1", result["frames"]),
            "MP4 camera trace")
    return dict(result, final_still_minus_camera_us=gap, last_action_covered=True)


def sensor_images(folder, rows, tmp, attenuate):
    originals = h.restore(folder, rows, tmp)
    for path in originals.values():
        with Image.open(path) as image:
            require(image.mode == "RGB" and image.size == (1280, 800), "full screen")
    if not attenuate:
        require(all("sensor" not in r for r in rows), "unexpected sensor transform")
        return originals
    corrected = {}
    seen = {}
    table = bytes(i//5 for i in range(256))
    for r in rows:
        key, sensor = r["image"], r["sensor"]
        require(seen.setdefault(key, sensor) == sensor, "inconsistent sensor mapping")
        if key in corrected:
            continue
        path = tmp/("filtered-"+key+".ppm")
        exposure.filter_frame(originals[key], path)
        saved = tmp/("recorded-"+key+".ppm")
        journal.restore_frame(folder, sensor, saved)
        with Image.open(originals[key]) as raw, Image.open(saved) as actual, Image.open(path) as check:
            require(actual.size == check.size == (1280, 800) and actual.mode == check.mode == "RGB"
                    and actual.tobytes() == check.tobytes() == raw.tobytes().translate(table),
                    "sensor mismatch")
        corrected[key] = path
    return corrected


def teaching(folder, fork, meta, rows, port):
    room = meta["social"]
    app = Path(partner.__file__).parent
    require(room["arm"] == "interactive" and room["teaching"] == fork.teaching
            and room["model"] == (partner.MODEL if fork.teaching == "correct" else "illustrated-examples")
            and room["midpoint"] == 8 and room["auto_send"] == 4
            and room["image"] == {p: journal.fingerprint(app/"social"/p) for p in ("guest.py", "build.sh")},
            "classroom configuration")
    events = h.lines(folder/"dialogue.jsonl")
    times = [e["t"] for e in events]
    start = events[0]
    require(times == sorted(times) and meta["clock"] <= times[0] <= rows[0]["t"]
            and rows[-1]["final_t"] <= times[-1] <= meta["process"]["saving"]
            and start["port"] == port and start["num_gpu"] == 0 and start["seed"] == partner.SEED
            and start["history"] == partner.HISTORY, "bridge clock or environment")
    # trace follows the original bright GTK screenshots, also in H102.
    turns = teaching_audit.trace(folder, room, rows, events, len(rows))
    for item in turns:
        visible = item["visible_step"]
        item["after_visible"] = ("".join(k for r in rows[visible-1:] for k in r["sent"])[:4]
                                 if visible else "")
    eligible = [t for t in turns if t["visible_step"] and not t["fallback"]
                and not teaching_audit.balance(t["post"])]
    complete = [t for t in eligible if len(t["after_visible"]) == 4]
    return dict(turns=turns, visible=sum(bool(t["visible_step"]) for t in turns),
                fallback=sum(bool(t["fallback"]) for t in turns), outcomes=teaching_audit.outcomes(turns),
                visible_unequal=len(eligible), complete_after_visible=len(complete),
                balanced_after_visible=sum(teaching_audit.balance(t["after_visible"]) for t in complete))


def file_setup(root, folder, index, fork, meta, rows):
    doc = meta["document"]
    require(doc["name"] == "Aufgabe.txt" and doc["preopened"] is True and doc["fixed_clock"] is True
            and doc["setup_sha256"] == index["sources"]["instruction.py"]
            and doc["sha256"] == sha256(c.TASKS[fork.task].encode()).hexdigest(), "file condition")
    for stage in SCREENS:
        with Image.open(folder/(stage+".png")) as screen:
            require(screen.mode == "RGB" and screen.size == (1280, 800), "setup image")
    panel = Path(index["blind"]["panel"])
    require(meta["panel_reference"] == journal.fingerprint(panel), "clock reference")
    instruction.check_start(folder/"clock.png", panel, panel_only=True)
    reference = root/c.CLASSES[0]._replace(task=fork.task).name/"start.png"
    require(meta["start_reference"] == (None if folder == reference.parent else
                                        journal.fingerprint(reference)), "wrong start reference")
    instruction.check_start(folder/"start.png", reference)
    # A blinking cursor can still move between setup and the actual observation.
    with Image.open(folder/"start.png") as screen:
        return rows[0]["image"] == sha256(b"1280,800:"+screen.tobytes()).hexdigest()


def files_and_clock(folder, index, fork, meta, last, peak):
    proc, budget = meta["process"], meta["budget"]
    require((meta["protocol"], meta["name"], meta["trial"], meta["cells"], meta["teaching"],
             meta["task"], meta["steps"], meta["tick"], meta["seed"]) ==
            (index["protocol"], fork.name, fork.trial, fork.cells, fork.teaching,
             fork.task, fork.steps, fork.tick, c.SEED), "run identity")
    require(meta["iso"] == index["iso"] and meta["binary"] == index["binary"]
            and meta["mode"] == "tap" and meta["act_every"] == 1 and meta["plastic"] is True
            and meta["isolated_test"] is bool(fork.task) and meta["snapshot"] == "desktop"
            and meta["delay"] == 1.8 and meta["created"] <= meta["completed"]
            and meta.get("attenuate", False) is (index["protocol"] == "H102"), "condition")
    require(proc["header"] == dict(n=fork.cells, seed=c.SEED, tick=fork.tick)
            and last <= proc["start"] <= proc["ready"] <= meta["clock"] <= proc["saving"] <= proc["finished"]
            and budget["previous_peak"] == peak and budget["raw_bytes"] == fork.cells*46
            and 0 < proc["peak"] < budget["reserve"] <= 7*c.hundred.GIB
            and budget["available"] >= budget["reserve"] + 6*c.hundred.GIB
            and budget["disk"] >= 88*fork.cells + 4*c.hundred.GIB, "process or memory guard")
    devices = DEVICES + ([] if fork.task else ["dialog"])
    require(sorted(meta["guest_devices"]) == sorted(devices), "guest channels")
    files = {"guest.mp4", "clock.jsonl", "actions.jsonl", "journal.jsonl"}
    if fork.task:
        require("social" not in meta and not (folder/"dialogue.jsonl").exists()
                and not (folder/"model.nvm").exists(), "unexpected partner or saved test state")
        files.update(s+".png" for s in SCREENS)
    else:
        require("document" not in meta and (folder/"model.nvm").stat().st_size == proc["bytes"]
                and meta["social"]["controller"] == index["sources"]["classroom.py"]
                and meta["social"]["bridge"] == index["sources"]["partner.py"], "class state")
        files.update(("model.nvm", "dialogue.jsonl"))
    require(files == set(meta["hashes"]), "manifest file set")
    # replay independently verifies the full native checkpoint below.
    for name in files-{"model.nvm"}:
        require(journal.fingerprint(folder/name) == meta["hashes"][name], f"{folder.name}/{name}")


def parent_state(root, index, fork, meta):
    folder = root/fork.parent if fork.task else Path(index["parent"])
    source = c.read(folder/"meta.json")
    require(meta["parent"] == str(folder) and meta["parent_hash"] == journal.fingerprint(folder/"meta.json")
            and source["binary"] == index["binary"] and source["iso"] == index["iso"]
            and source["protocol"] == (index["protocol"] if fork.task else "H100"), "source branch")
    old, previous = c.guard_history(folder, source, fork)
    require(meta["checkpoint"] == str(old), "checkpoint path")
    last = [r for r in h.lines(folder/"journal.jsonl") if r["trial"] == fork.trial][-1]
    return old, previous, last["net"]["bins"][-1]


def verify(root, binary, index, fork, last, peak):
    folder = root/fork.name
    require(journal.fingerprint(folder/"meta.json") == index["run_hashes"][fork.name], "run hash")
    meta = c.read(folder/"meta.json")
    files_and_clock(folder, index, fork, meta, last, peak)
    rows = h.lines(folder/"journal.jsonl")
    old, previous, prior = parent_state(root, index, fork, meta)
    controls(fork, meta, rows, h.lines(folder/"actions.jsonl"), previous, prior)
    text = "".join(k for r in rows for k in r["sent"])
    bins = [b for r in rows for b in r["net"]["bins"]]
    report = dict(camera=camera(folder, meta, rows), text=text, rest=fork.steps-len(text),
                  sequence="".join((r["sent"] or ["-"])[0] for r in rows),
                  cells=fork.cells, trial=fork.trial, teaching=fork.teaching, task=fork.task,
                  peak=meta["process"]["peak"], first_image=rows[0]["image"],
                  first_sensor=rows[0].get("sensor", rows[0]["image"]),
                  core_spikes=sum(sum(b["core"]) for b in bins),
                  visual_spikes=sum(b["visual"] for b in bins),
                  motor_spikes=sum(sum(r["motor"]) for r in rows),
                  traffic=sum(sum(b["traffic"]) for b in bins),
                  movement=sum(b["movement"] for b in bins),
                  active_before=prior["ever"], active_after=bins[-1]["ever"])
    if fork.task:
        report.update(score(fork.task, text),
                      starts_at_setup=file_setup(root, folder, index, fork, meta, rows))
    else:
        report.update(teaching(folder, fork, meta, rows, index["teach"]["port"]))
    with TemporaryDirectory(dir=root.parent) as tmp:
        images = sensor_images(folder, rows, Path(tmp), index["protocol"] == "H102")
        finish = None if fork.task else folder/"model.nvm"
        sha = h.replay(binary, folder, rows, images, Path(tmp), finish, start=old, tick=fork.tick)
        if finish:
            require(sha == meta["hashes"]["model.nvm"], "teaching checkpoint hash")
            report["checkpoint_sha256"] = sha
    report["replayed"] = True
    return report, rows, meta["process"]["finished"]


def compare(left, right, summaries):
    def first(key):
        return next((i for i, (x, y) in enumerate(zip(left, right, strict=True), 1)
                     if x[key] != y[key]), None)

    a, b = summaries
    sensor = first("sensor" if "sensor" in left[0] else "image")
    choice = first("sent")
    require(choice is None or sensor is not None and sensor <= choice, "divergence before sensory change")
    different = sum(x["sent"] != y["sent"] for x, y in zip(left, right, strict=True))
    hits = int(a["primary"]) + int(b["primary"])
    require(hits < 2 or different >= 2, "impossible joint solution")
    return dict(primary=hits, both=hits == 2, first_four=int(a["first_four"])+int(b["first_four"]),
                different_slots=different, first_image=first("image"), first_sensor=sensor, first_choice=choice)


def manifest(root, binary, index):
    protocol = index["protocol"]
    names = [f.name for f in c.PLAN]
    require(protocol in ("H101", "H102") and index.get("attenuate", False) is (protocol == "H102")
            and index["seed"] == c.SEED and index["plan"] == index["runs"] == names
            and set(index["run_hashes"]) == set(names)
            and index["created"] <= index["teaching_completed"] <= index["completed"]
            and index["teach"]["state"] != index["blind"]["state"]
            and index["blind"]["port"] is None and index["teach"]["panel"] is None
            and index["binary"] == journal.fingerprint(binary) and index["dims"] == h.sizes(binary),
            "incomplete or inconsistent manifest")
    sources = index["sources"]
    required = {"hundred.py", "class_scale.py", "classroom.py", "instruction.py", "partner.py",
                "journal.py", "rig.py", "monitor.py", "guest.sh"}
    require(required <= sources.keys(), "missing source identity")
    current = journal.fingerprint(Path(c.__file__))
    if protocol == "H101":
        require(sources["class_scale.py"] in (H101_CONTROLLER, current)
                and "exposure.py" not in sources, "unexpected H101 controller")
    else:
        require(sources["class_scale.py"] == current and
                sources.get("exposure.py") == journal.fingerprint(Path(exposure.__file__)), "filter identity")
    parent = Path(index["parent"])
    original = c.read(parent/"meta.json")
    require(index["parent_hash"] == journal.fingerprint(parent/"meta.json")
            and original["protocol"] == "H100" and original["seed"] == c.SEED
            and original["plan"] == list(map(list, h.plan())) and original["steps"] == h.STEPS,
            "H100 provenance")
    states = c.read(parent/"audit.json")["states"]
    for trial in c.TRIALS:
        file = parent/"states"/f"{trial}-1.nvm"
        require(journal.fingerprint(file) == states[file.name], "H100 state differs from verified replay")
    rejects = index["prechecks"]
    require(set(p.name for p in root.glob("precheck-*")) == set(rejects), "unlisted prechecks")
    for ordinal, name in enumerate(rejects, 1):
        folder = root/name
        meta = c.read(folder/"meta.json")
        require(name == f"precheck-{ordinal}-{meta['name']}" and meta["name"] in names[len(c.CLASSES):]
                and not (folder/"journal.jsonl").stat().st_size and not (folder/"model.nvm").exists()
                and all(e["origin"] == "extern" and e["type"] != "handover"
                        for e in h.lines(folder/"actions.jsonl")), "post-handover exclusion")


def audit(root, binary):
    os.umask(0o077)
    index = c.read(root/"meta.json")
    manifest(root, binary, index)
    results, pairs, rows = {}, {}, {}
    last = peak = 0
    for fork in c.PLAN:
        print("verifying", fork.name, flush=True)
        report, batch, last = verify(root, binary, index, fork, last, peak)
        peak = max(peak, report["peak"])
        results[fork.name] = report
        rows[fork.name] = batch
        print("replayed", fork.name, report["sequence"], flush=True)
    for branch in c.CLASSES:
        left, right = [branch._replace(task=k).name for k in ("equal", "same")]
        pairs[branch.name] = compare(rows[left], rows[right], [results[left], results[right]])
    out = dict(protocol=index["protocol"], manifest_sha256=journal.fingerprint(root/"meta.json"),
               runs=results, pairs=pairs, peak=peak, prechecks=index["prechecks"],
               primary=sum(v["primary"] for v in pairs.values()),
               first_four=sum(v["first_four"] for v in pairs.values()),
               both=sum(v["both"] for v in pairs.values()))
    journal.store(root/"audit.json", out)
    print(json.dumps(pairs), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    audit(args.folder.resolve(), args.binary.resolve())
