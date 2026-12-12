"""H108 offline control, replay and scoring. --quick never launches a model.

Only use trusted local archives. Each section can be checked independently
of completed H108 audit reports. No connection to a guest or input device.
"""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from math import log2, prod
import os
from pathlib import Path
from statistics import mean, pstdev
import struct
from tempfile import TemporaryDirectory

import numpy as np

from observatory import instruction, journal
from . import hundred, hundred_audit as h, long_build, long_desk, terminal_audit as k
from .audit import require


TRAIN = {"classic": ("watch", "fixed"), "balance": ("balanced", "hold")}
TESTS = ("base", "initial", "watch12", "fixed12", "balanced12", "hold12",
         "watch24", "fixed24", "balanced24", "hold24")
PROGRAM = dict(watch="H105/keys", fixed="H105/fixed", balanced="H108/balanced", hold="H108/hold")
FROZEN = {"H105/fixed", "H108/hold"}
REPEATS = dict(base="base", watch12="watch", fixed12="fixed")
SOURCES = "f6e973e47395fa95f61e941cc3dcb940e8d740a1ef9c7ea2cd043a35968415eb"
N = 1_000_000


def state_name(phase, arm, part):
    return f"H108/{phase}/states/{arm}-{part}.nvm"


def checkpoint(path):
    """Single sequential pass. Retain summaries only, never the million rows."""
    digest, payload, weights = sha256(), sha256(), sha256()
    core, ever = [], 0
    with path.open("rb") as stream:
        prefix = stream.read(12)
        magic, length = struct.unpack("<8sI", prefix)
        digest.update(prefix)
        require(length <= 16*2**20 and path.stat().st_size == 20+length+44*N, "checkpoint layout")
        header = stream.read(length)
        digest.update(header)
        payload.update(header)
        head = json.loads(header)
        require((head["n"], head["seed"], len(head["sensory"]), len(head["motor"]), len(head["copies"]))
                == (N, 71, 256, 29, 29), "checkpoint populations")
        for _ in range(8):
            block = stream.read(44*(N//8))
            digest.update(block)
            payload.update(block)
            cells = np.frombuffer(block, dtype="<u4").reshape(N//8, 11)
            core.append(int(np.count_nonzero(cells[:, 4] == head["tick"])))
            ever += int(np.count_nonzero(cells[:, 5]))
            weights.update(cells[:, 6:10].tobytes())
        tail = stream.read(9)
        require(len(tail) == 8, "truncated checkpoint")
        digest.update(tail)
    return dict(sha256=digest.hexdigest(), weights_sha256=weights.hexdigest(), payload=payload.hexdigest(),
                magic=magic.decode(), tick=head["tick"], core=core, ever=ever)


def load(base, states, name, tick, pending, expected):
    if name not in states:
        states[name] = dict(checkpoint(base/name), last_action=pending)
    state = states[name]
    classic = name.startswith("H105/") or Path(name).stem.startswith(("base-", "watch", "fixed"))
    require((state["tick"], state["last_action"], state["sha256"], state["magic"]) ==
            (tick, pending, expected, "NV105K01" if classic else "NV108B01"), f"checkpoint identity {name}")
    return state


def checked_lines(path, digest, keep=lambda i: True):
    result, actual = [], sha256()
    with path.open("rb") as stream:
        for i, line in enumerate(stream):
            actual.update(line)
            if keep(i):
                r = json.loads(line)
                require(r["i"] == i, "recording discontinuity")
                result.append(r)
    require(actual.hexdigest() == digest, f"changed {path.name}")
    return result


def setup(root):
    prior, bands, _ = k.setup(root.parent/"H105")
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"], meta["role"], meta["iso"], sorted(meta["devices"])) ==
            ("H108", "setup", prior["iso"], k.DEVICES) and meta["completed"] and
            meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                               ("actions.jsonl", "clock.jsonl", "guest.mp4")}, "new task archive")
    events = k.Events(folder, meta["clock"])
    last = meta["clock"]
    for i, (entry, goal) in enumerate(zip(meta["entries"], long_desk.TASKS[6:], strict=True), 6):
        start, end = entry["start"], entry["end"]
        require((entry["index"], entry["task"], entry["name"], entry["before"]) ==
                (i, goal, f"terminalH108x{i}", prior["entries"][0]["before"])
                and last <= start < end <= entry["stored"], "new assignment")
        events.event("blank", [i], last, start)
        for _ in range(2):
            events.tap(["alt", "tab"], last, start)
        for keys in (["alt", "tab"], *instruction.keypresses(goal), ["ctrl", "s"], ["alt", "tab"]):
            events.tap(keys, start, end)
        events.event("store", [entry["name"]], end, entry["stored"])
        last = entry["stored"]
        before, image = (k.pixels(folder, entry[name]) for name in ("before", "image"))
        require(before[:k.BAND.start] == image[:k.BAND.start] and before[k.BAND.stop:] == image[k.BAND.stop:],
                "new task outside document band")
        bands.append(image[k.BAND])
    events.finish()
    require(len(set(bands)) == 8, "assignment collision")
    # Pixel mask of the actual differing glyphs, not an entire text row.
    mask = np.zeros((800, 1280), dtype=bool)
    a, b = (np.frombuffer(band, np.uint8) for band in bands[6:])
    mask[80:135] = (a != b).reshape(55, 1280, 3).any(axis=2)
    y, x = np.where(mask)
    require(264 <= x.min() <= x.max() < 445 and 80 <= y.min() <= y.max() < 135, "word extent")
    camera = k.camera(folder, meta["clock"], meta["entries"][0]["start"], last)
    return meta["iso"], bands, mask, camera


def prior_archive(base, phase):
    folder = base/"H105"/phase
    meta, audit = (k.read(folder/name) for name in ("meta.json", "audit.json"))
    require(meta["protocol"] == audit["protocol"] == "H105" and meta["role"] == audit["role"] == phase
            and audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
            and audit["training_sha256"] == journal.fingerprint(base/"H105/train/meta.json") and
            meta["study"] == journal.fingerprint(base/"H105/study.json") and
            meta["setup"] == journal.fingerprint(base/"H105/setup/meta.json"), f"H105 {phase}")
    return meta, audit


def provenance(root, states):
    base = root.parent
    train, verified = prior_archive(base, "train")
    prior = k.read(base/"H105/study.json")
    study = k.read(root/"study.json")
    reference = k.read(base/"setup-H107/results.json")
    v = study["verification"]
    require(study["study"] == "H108" and study["magic"] == "NV108B01" and
            study["contacts"] == reference["contacts"] == SOURCES and study["table"] == 3 and
            study["builder"] == journal.fingerprint(Path(long_build.__file__)) and
            study["sources"] == long_build.hashes(long_build.generate(root)) and
            study["dims"] == prior["dims"] and study["parent"] == prior["artifacts"]["start.nvm"],
            "motor sources or build")
    require((v["windows"], v["ticks"], v["ports"], v["held_ticks"], v["core_bytes_per_checkpoint"]) ==
            (192, 6144, 29, 32, 44*N) and v["journal"] == train["hashes"]["journal.jsonl"] and
            v["observed"] == journal.fingerprint(base/"setup-H107/observed.jsonl") and
            v["panel"] == reference["panels"][3] and reference["state"] == train["runs"][1]["after"],
            "passive build control")
    for name in PROGRAM.values():
        release, binary = name.split("/")
        require(journal.fingerprint(base/name) == (prior if release == "H105" else study)["artifacts"][binary],
                f"binary {name}")
    old = load(base, states, "H105/start.nvm", 48, [], study["parent"])
    new = load(base, states, "H108/start.nvm", 48, [], study["artifacts"]["start.nvm"])
    require(new["payload"] == old["payload"], "migration changed header or cells")
    return study, train, verified


def start_for(arm, part):
    if arm in TRAIN["classic"] and part == 2:
        return f"H105/train/states/{arm}-1.nvm"
    if not part:
        return "H108/start.nvm"
    phase = "classic" if arm in TRAIN["classic"] else "balance"
    return state_name(phase, arm, part-1)


def schedule(phase):
    train = phase != "tests"
    first = 0
    for arm in (TRAIN[phase] if train else TESTS):
        for part in (range(2 if phase == "classic" else 0, 4) if train else range(6)):
            if train:
                old, tick, program = start_for(arm, part), 48+3072*part, PROGRAM[arm]
            else:
                if arm in ("base", "initial"):
                    old, tick = ("H105/start.nvm" if arm == "base" else "H108/start.nvm"), 48
                else:
                    completed = int(arm[-2:])//6
                    old, tick = start_for(arm[:-2], completed), 48+3072*completed
                program = "H105/fixed" if old.startswith(("H105/", "H108/classic/")) else "H108/hold"
            count = 96 if train else 8
            yield dict(arm=arm, part=part, first=first, count=count, old=old,
                       save=state_name(phase, arm, part), tick=tick, binary=program)
            first += count


def manifest(root, phase, iso):
    folder = root/phase
    meta = k.read(folder/"meta.json")
    files = ("long_study.py", "long_desk.py", "terminal_study.py", "H108.md", "exposure.py", "hundred.py")
    require((meta["protocol"], meta["role"], meta["iso"], sorted(meta["devices"])) ==
            ("H108", phase, iso, k.DEVICES) and meta["created"] <= meta["completed"] and
            meta["setup"] == journal.fingerprint(root/"setup/meta.json") and
            meta["study"] == journal.fingerprint(root/"study.json") and
            meta["prior"] == journal.fingerprint(root.parent/"H105/train/meta.json") and
            meta["sources"] == {p: journal.fingerprint(Path(__file__).parent/p) for p in files} and
            set(meta["hashes"]) == {"actions.jsonl", "journal.jsonl", "clock.jsonl", "guest.mp4"},
            f"manifest {phase}")
    for run, plan in zip(meta["runs"], schedule(phase), strict=True):
        require(all(run[p] == v for p, v in plan.items()), f"wrong fork {plan['save']}")
    return meta


def endpoint(base, states, run, row):
    start = states[run["old"]]
    require((run["before"], run["previous"], run["tick"]) ==
            (start["sha256"], start["last_action"], start["tick"]), f"start chain {run['save']}")
    require(run["pending"] == row["sent"] == row["net"]["keys"] and row["role"] == "own"
            and row["i"] == run["first"]+run["count"]-1 and row["arm"] == run["arm"], "last copy")
    tick = run["tick"]+32*run["count"]
    state = load(base, states, run["save"], tick, row["sent"], run["after"])
    last = row["net"]["bins"][-1]
    require(row["net"]["end"] == tick*10000 and state["core"] == last["core"] and
            state["ever"] == last["ever"] and state["magic"] == start["magic"] and
            (run["binary"] not in FROZEN or state["weights_sha256"] == start["weights_sha256"]),
            f"endpoint or frozen weights {run['save']}")


def parents(root, phase, states, train, verified, iso):
    if phase == "balance":
        return
    for run in train["runs"]:
        if run["arm"] in TRAIN["classic"] and run["part"] == 1:
            proof = verified["endpoints"][run["save"]]
            require(run["save"] == f"train/states/{run['arm']}-1.nvm" and
                    run["after"] == proof["sha256"] and run["pending"] == proof["last_action"], "H105 endpoint")
            state = load(root.parent, states, "H105/"+run["save"], 6192, run["pending"], run["after"])
            require(state["weights_sha256"] == proof["weights_sha256"], "H105 weights")
    if phase == "tests":
        # No dependence on pre-existing H108 audit reports. Verify training
        # hash chains and endpoint copies without re-simulating training.
        for ancestor in TRAIN:
            folder = root/ancestor
            meta = manifest(root, ancestor, iso)
            last = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"],
                                 lambda i: (i+1) % 96 == 0)
            for run, row in zip(meta["runs"], last, strict=True):
                endpoint(root.parent, states, run, row)


def verify_run(root, phase, run, rows, states, events, last, peak):
    tests = phase == "tests"
    info, guard = run["info"], run["budget"]
    require(guard["previous_peak"] == peak and guard["raw_bytes"] == 46*N and
            guard["reserve"] == max(46*N+hundred.GIB, peak+256*2**20) and
            guard["available"] >= guard["reserve"]+6*hundred.GIB and guard["disk"] >= 88*N+4*hundred.GIB
            and 0 < info["peak"] < guard["reserve"], "recorded budget")
    require(info["header"] == dict(n=N, seed=71, tick=run["tick"]) and
            last <= info["start"] <= info["ready"] <= rows[0]["t"] and
            rows[-1]["captured"] <= info["saving"] <= info["finished"] and
            info["bytes"] == (root.parent/run["save"]).stat().st_size, f"process {run['save']}")
    initial = states[run["old"]]
    echo, core, ever = initial["last_action"], initial["core"], initial["ever"]
    t = info["ready"]
    for local, row in enumerate(rows):
        i = run["first"]+local
        trial, slot = divmod(i, 8 if tests else 16)
        episode = run["part"] if tests else 6*run["part"]+local//16
        task = 2+episode if tests else (0, 1, 1, 0)[episode%4]
        observe = not tests and slot < 6
        role = "observe" if observe else "own"
        external = k.COMMANDS[task][slot:slot+1] if observe else []
        require((row["arm"], row["i"], row["trial"], row["episode"], row["task"], row["slot"], row["role"])
                == (run["arm"], i, trial, episode, task, slot, role), f"window {i}")
        require(t <= row["t"] <= row["decided"] <= row["released"] <= row["captured"], f"clock {i}")
        if slot == 0 or not tests and slot == 6:
            events.event("restore", [trial, slot, task], t, row["t"])
            events.event("handover", [trial, slot, role], events.last+550000, row["t"])
        require(row["executed"] == echo and row["external"] == external and
                row["sent"] == ([] if observe else row["net"]["keys"]), f"demo or echo {i}")
        core, ever = k.neural(row, run["tick"]+32*local, core, ever, run["binary"] in FROZEN)
        delivered = external or row["sent"]
        if delivered:
            events.tap(delivered, row["decided"], row["released"], "demo" if observe else "neuronal")
        require(row["captured"]-row["released"] >= (480000 if delivered == ["ret"] else 200000),
                f"post-action timing {i}")
        echo, t = row["sent"], row["captured"]
    endpoint(root.parent, states, run, rows[-1])
    return info["finished"], max(peak, info["peak"])


def diversity(rows):
    """Own windows only. No proposal suppressed during a demonstration counts."""
    require(len(rows) == 120 and all(r["role"] == "own" for r in rows), "training denominator")
    wins = Counter(key for r in rows for key in r["sent"])
    sent = sum(wins.values())
    arrivals, spikes = [0]*29, [0]*29
    broken = 0
    for row in rows:
        net = row["net"]
        first = [32]*29
        for j, b in enumerate(net["bins"]):
            for i, count in enumerate(b["motor_arrivals"]):
                arrivals[i] += count
                spikes[i] += b["motor"][i]
                if b["motor"][i]:
                    first[i] = min(first[i], j)
        rank = [(count, -j) for count, j in zip(net["motor"], first, strict=True)]
        broken += bool(row["sent"]) and rank.count(max(rank)) > 1

    def cv(xs):
        return pstdev(xs)/mean(xs) if sum(xs) else None

    return dict(wins=dict(wins), types=len(wins), top5=sum(c for _, c in wins.most_common(5)),
                sent=sent, pauses=len(rows)-sent, arrivals_cv=cv(arrivals), spikes_cv=cv(spikes),
                arrivals=arrivals, spikes=spikes, arrival_tiebreaks=broken,
                arrival_tiebreak_fraction=broken/sent if sent else None,
                entropy=-sum(c/sent*log2(c/sent) for c in wins.values()) if sent else None)


def first_difference(a, b, field):
    return next((i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x[field] != y[field]), None)


def compare_pair(folder, left, right, word):
    choice = first_difference(left, right, "sent")
    sensor = first_difference(left, right, "sensor")
    require(choice is None or sensor is not None and sensor <= choice, "choice before sensory difference")
    limit = 8 if choice is None else choice+1
    out = dict(tasks=[left[0]["task"], right[0]["task"]], first_choice=choice, first_sensor=sensor,
               common_input_slots=limit, different_slots=sum(x["sent"] != y["sent"] for x, y in zip(left, right)),
               same_taps=[k for r in left for k in r["sent"]] == [k for r in right for k in r["sent"]])
    for i in range(limit):
        require(left[i]["executed"] == right[i]["executed"], "early echo divergence")
    if left[0]["task"] == 6:
        # Keep the actual nuisance pixels in the replay. Only measure them.
        for field in ("image", "sensor"):
            outside = []
            inside = []
            for i in range(limit):
                a, b = (np.frombuffer(k.pixels(folder, r[field]), np.uint8) for r in (left[i], right[i]))
                diff = (a != b).reshape(800, 1280, 3).any(axis=2)
                inside.append(int(np.count_nonzero(diff & word)))
                outside.append(int(np.count_nonzero(diff & ~word)))
            out[field+"_outside_word"] = outside
            out[field+"_inside_word"] = inside
    return out


def submitted(rows, score):
    # Transcribe delivered keys in the simple blank-line model. The saved
    # images remain the evidence for any actual shell effect.
    line, it = "", iter(score["submissions"])
    for row in rows:
        for key in row["sent"]:
            if key == "ret":
                next(it)["typed_line"] = line
                line = ""
            else:
                line = line[:-1] if key == "backspace" else line+(" " if key == "spc" else key)
    score["unsubmitted"] = line
    return score


def report(folder, rows, refs, word):
    tests = folder.name == "tests"
    count = 8 if tests else 16
    groups = [rows[i:i+count] for i in range(0, len(rows), count)]
    own = [g if tests else g[6:] for g in groups]
    trials = [submitted(g, k.score(g, folder, refs)) for g in own]
    probabilities = [Fraction(t["permutation_exact"]) for t in trials]
    result = dict(trials=trials, all_windows=k.totals(rows), longest_prefix=max(t["prefix"] for t in trials),
                  permutation_expected_exact=str(sum(probabilities)),
                  permutation_any_exact_independent=str(1-prod(1-p for p in probabilities)),
                  **{field: sum(t[field] for t in trials) for field in
                     ("primary", "exact", "wrong_command", "first", "pauses", "enters", "backspaces")})
    if tests:
        result["pairs"] = [compare_pair(folder, groups[i], groups[i+1], word) for i in (0, 2, 4)]
        for idx, pair in enumerate(result["pairs"]):
            pair["both"] = trials[2*idx]["primary"] and trials[2*idx+1]["primary"]
            require(not pair["both"] or not pair["same_taps"], "impossible joint solution")
    else:
        active = [r for g in own for r in g]
        result["post_reset"] = k.totals(active)
        result["halves"] = {str(i+1): diversity([r for r in active if r["episode"]//12 == i])
                            for i in sorted({r["episode"]//12 for r in active})}
    return result


def repeats(base, runs, rows):
    old, proof = prior_archive(base, "tests")
    earlier = checked_lines(base/"H105/tests/journal.jsonl", old["hashes"]["journal.jsonl"])
    results = []
    for run in runs:
        arm, task = run["arm"], run["part"]+2
        if arm not in REPEATS or task > 5:
            continue
        parent, = (r for r in old["runs"] if r["arm"] == REPEATS[arm] and r["part"] == run["part"])
        require(run["old"] == "H105/"+parent["old"] and
                all(parent[k] == run[k] for k in ("before", "tick", "previous", "count")) and
                proof["endpoints"][parent["save"]]["sha256"] == parent["after"], "unmatched repetition")
        a, b = earlier[parent["first"]:parent["first"]+8], rows[run["first"]:run["first"]+8]
        require(all(r["task"] == task and r["role"] == "own" for r in a+b), "repeat task")
        net = next((i for i, (x, y) in enumerate(zip(a, b, strict=True))
                    if not h.exact(x["net"], y["net"])), None)
        first = {field: first_difference(a, b, field) for field in ("image", "sensor", "sent", "after")}
        equal = run["after"] == parent["after"]
        require((net is None or first["sensor"] is not None and first["sensor"] <= net)
                and (first["sensor"] is not None or equal), "repetition divergence without new input")
        results.append(dict(arm=arm, task=task, equal_endpoint=equal, first_net=net, first=first,
                            same_taps=[k for r in a for k in r["sent"]] == [k for r in b for k in r["sent"]]))
    require(len(results) == 12, "missing H105 repetitions")
    return results


def validate(root, phase):
    folder, base = root/phase, root.parent
    states = {}
    study, train, verified = provenance(root, states)
    iso, bands, word, camera = setup(root)
    meta = manifest(root, phase, iso)
    parents(root, phase, states, train, verified, iso)
    for name in ("guest.mp4", "actions.jsonl", "clock.jsonl"):
        require(journal.fingerprint(folder/name) == meta["hashes"][name], name)
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == sum(r["count"] for r in meta["runs"]) and
            {str(p.relative_to(base)) for p in (folder/"states").iterdir()} ==
            {r["save"] for r in meta["runs"]}, "unexpected length or state set")
    events = k.Events(folder, meta["clock"])
    last, peak = meta["clock"], 0
    for run in meta["runs"]:
        i = run["first"]
        last, peak = verify_run(root, phase, run, rows[i:i+run["count"]], states, events, last, peak)
    events.finish()
    film = k.camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"], (r["decided"] for r in rows))
    screens = k.images(folder, rows, bands)
    refs = verified["demo_line_hashes"]
    if phase != "tests":
        # k.images requires slot 0 to match the saved task. The training
        # handover is another fresh restore in slot 6.
        handed = {(r["image"], r["task"]) for r in rows if r["slot"] == 6}
        require(all(k.pixels(folder, key)[k.BAND] == bands[task] for key, task in handed), "handover scene")
        require([sorted(s) for s in k.demos(folder, rows)] == refs, "different demonstration result")
    arms = {arm: report(folder, [r for r in rows if r["arm"] == arm], refs, word)
            for arm in (TESTS if phase == "tests" else TRAIN[phase])}
    out = dict(protocol="H108", role=phase, manifest_sha256=journal.fingerprint(folder/"meta.json"),
               study_sha256=meta["study"], setup_sha256=meta["setup"], prior_sha256=meta["prior"],
               camera=film, setup_camera=camera, screens=screens, word_pixels=int(word.sum()),
               arms=arms, windows=len(rows), trials=sum(len(a["trials"]) for a in arms.values()),
               primary=sum(a["primary"] for a in arms.values()), exact=sum(a["exact"] for a in arms.values()),
               peak_acquisition=peak, replayed=False,
               endpoints={r["save"]: states[r["save"]] for r in meta["runs"]})
    if phase == "classic":
        original = checked_lines(base/"H105/train/journal.jsonl", train["hashes"]["journal.jsonl"],
                                 lambda i: i >= 192 and i%16 >= 6)
        for arm in TRAIN["classic"]:
            arms[arm]["halves"]["1"] = diversity([r for r in original if r["arm"] == arm])
        out["first_half_archive"] = "H105/train"
    if phase == "tests":
        out["repeats"] = repeats(base, meta["runs"], rows)
    return study, meta, rows, out


def replay(root, phase, study, meta, rows):
    # The archived snapshots, including all repeated input parents, have
    # already been hashed during validation. Hash only the fresh outputs.
    peak = 0
    folder = root/phase
    with TemporaryDirectory(dir=root) as work:
        path, dest = Path(work)/"sensor.ppm", Path(work)/"replayed.nvm"
        for name in sorted({run["binary"] for run in meta["runs"]}):
            require(hundred.sizes(root.parent/name) == study["dims"], "replay engine layout")
        for run in meta["runs"]:
            i = run["first"]
            guard = hundred.budget(folder, N, study["dims"], peak)
            print("replaying", run["save"], flush=True)
            with hundred.process(root.parent/run["binary"], N, root.parent/run["old"], dest,
                                 expected_tick=run["tick"]) as (info, query):
                for row in rows[i:i+run["count"]]:
                    journal.restore_frame(folder, row["sensor"], path)
                    require(h.exact(query(path, row["executed"]), row["net"]), f"replay at {row['i']}")
            require(info["peak"] < guard["reserve"] and info["bytes"] == run["info"]["bytes"] and
                    journal.fingerprint(dest) == run["after"], f"checkpoint mismatch {run['save']}")
            dest.unlink()
            peak = max(peak, info["peak"])
            print("replayed", run["save"], run["after"], flush=True)
    return peak


def audit(root, phase, quick=False):
    os.umask(0o077)
    study, meta, rows, out = validate(root, phase)
    print("verified", phase, out["windows"], "windows", out["primary"], "/", out["trials"], flush=True)
    if not quick:
        out["peak"] = replay(root, phase, study, meta, rows)
        out["replayed"] = True
    target = root/phase/("audit-quick.json" if quick else "audit.json")
    journal.store(target, out)
    print(target, flush=True)
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("phase", choices=(*TRAIN, "tests"))
    cli.add_argument("--quick", action="store_true", help="skip model replay and write audit-quick.json")
    args = cli.parse_args()
    audit(args.root.resolve(), args.phase, args.quick)
