"""E7b. Run, verify and score a joint motor and sensory forecast replay offline."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from functools import lru_cache
import gzip
import json
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time

from observatory import journal
from .audit import require
from .command_audit import (CALIBRATION, COPY, PHASES, PORTS, PRACTICE, WINDOW, WIRING, check_rows,
                            f32, fixed_inputs, keyboard, schedule, select, update, verify_actions)
from .effect_score import WORDS, score
from .transfer_audit import archive, restore

PRIMARY = "n4096"
CONTROLS = ("n0", "cut", "short", "untrained")
# The cut uses the same joint checkpoint as the primary. Untrained
# starts directly in frozen mode. Each directory is a separate fork.
TRAINED = {"n4096":4096, "n16384":16384, "n1024":1024, "n256":256, "n0":0, "short":4096}
ARMS = (*TRAINED, "cut", "untrained")
START = (CALIBRATION+PRACTICE//2)*WINDOW+1
HIDDEN = COPY+PORTS
STEPS = 48
TRAIN = 2*STEPS
SPLIT = 19
SAMPLE = 7510
OBSERVE = 8000
DIRECT_DECAY = f32(math.exp(f32(-10/300)))


@lru_cache(maxsize=1)
def wiring():
    """The E6d triple sampler returns posts relative to motor base."""
    cells = defaultdict(list)
    for source, target, _ in fixed_inputs(WIRING, max(TRAINED.values())):
        cells[COPY+target].append(source-COPY)
    groups = defaultdict(list)
    for cell, (strong, a, b) in cells.items():
        groups[a,strong].append(cell)
        groups[b,strong].append(cell)
    return dict(groups)


class Reference:
    """Check all forecast neurons without using any recording from the next step.

    At 50 ms intervals earlier output voltages decay to zero in binary32.
    Both kinds of presynaptic arrival precede the observation by less than
    800 us. A new candidate starts at zero. The first subsequent emission
    arms its local update, the next one applies it after transmission.
    """

    def __init__(self, width, aligned=True):
        self.width = width
        self.aligned = aligned
        self.start = START
        self.prior = None
        self.previous = []
        self.edges = defaultdict(dict)
        self.direct = self.context = 0
        self.learning = True
        self.cut = False

    def frozen(self, cut=False):
        result = copy(self)
        result.learning = False
        result.cut = cut
        return result

    def sources(self, action):
        if action is None:
            return []
        group = wiring().get((self.prior,action), ()) if self.aligned else ()
        return [COPY+action, *(c for c in group if c < HIDDEN+self.width)]

    def confirm(self, active):
        old = self.direct+self.context
        for source in self.previous:
            edges = self.edges[source]
            for i in active:
                if i not in edges:
                    self.direct += source < HIDDEN
                    self.context += source >= HIDDEN
                    edges[i] = (0., None)
                else:
                    edges[i] = (edges[i][0], True)
        return self.direct+self.context-old

    def transmit(self, sources):
        direct = [0.]*COPY
        context = [0.]*COPY
        changes = []
        for source in sources:
            if source >= HIDDEN and self.cut:
                continue
            values = direct if source < HIDDEN else context
            edges = self.edges.get(source, {})
            for i,(value, confirmed) in edges.items():
                values[i] += value
                if self.learning:
                    next_value = update(value, confirmed) if confirmed is not None else value
                    if next_value != value:
                        changes.append(f32(next_value-value))
                    edges[i] = (next_value, False)
        drive = [f32(f32(a*DIRECT_DECAY)+f32(b)) if a or b else 0.
                 for a,b in zip(direct,context,strict=True)]
        return drive, changes

    def check(self, row, measured):
        motor, forecast = measured["motor"], measured["forecast"]
        expected = row["net"]
        # Known views are also evaluated at the transfer boundary. Only
        # absolute times differ from their earlier place in the live history.
        offset = self.start-expected["start"]
        shifted = dict(expected, start=self.start, end=expected["end"]+offset,
                       spikes=[[t+offset,c] for t,c in expected["spikes"]])
        require(motor == shifted and row["copy"] == self.prior and
                select(motor["drive"]) == motor["choice"] == row["port"], "motor replay divergence")
        active, action = motor["active"], motor["choice"]
        observed, following = self.start+OBSERVE, self.start+WINDOW
        require(forecast["observed"] == observed and forecast["at"] == following+SAMPLE
                and forecast["at"] < following+OBSERVE and forecast["copy"] == action, "effect timing or action")
        sources = self.sources(action)
        expected_spikes = [(observed,i) for i in active]
        expected_spikes.extend((following+10*int(c >= HIDDEN),c) for c in sources)
        require(sorted(map(tuple,forecast["spikes"])) == expected_spikes, "wrong forecast spike times or IDs")
        formed = self.confirm(active) if self.learning else 0
        require(forecast["formed"] == formed and forecast["direct"] == self.direct
                and forecast["context"] == (0 if self.cut else self.context)
                and forecast["neurons"] == HIDDEN+self.width+COPY and
                forecast["synapses"] == COPY+3*self.width+self.direct+self.context, "wrong forecast topology")
        drive, changes = self.transmit(sources)
        require(sorted(changes) == sorted(forecast["changes"]), "wrong local forecast updates")
        require(drive == forecast["drive"], f"forecast potential mismatch at row {row['i']}")
        self.start, self.prior, self.previous = following, action, sources


def run(binary, state, rows, images, reference, *, resume=False, save=None):
    """Send only opaque paths. Verify each reply before writing the next input."""
    command = [binary, "--effect", "resume" if resume else "new", state]
    if not resume:
        command.extend((str(reference.width),str(WIRING),"aligned" if reference.aligned else "short"))
    require(reference.learning == (save is not None), "replay mode mismatch")
    if save is not None:
        require(not save.exists(), "checkpoint already present")
        command.extend(("learn",save))
    else:
        command.append("cut" if reference.cut else "freeze")
    records = []
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
        try:
            last = 0
            for row in rows:
                packet = {key:str(images[row[key]]) for key in ("before","after")}
                sent = time.monotonic_ns()
                print(journal.compact(packet), file=proc.stdin, flush=True)
                reply = proc.stdout.readline()
                received = time.monotonic_ns()
                require(last < sent <= received and reply, "forecast missing before next input")
                result = json.loads(reply)
                reference.check(row,result)
                records.append(dict(row=row["i"], sent_ns=sent, received_ns=received, **result))
                last = received
            proc.stdin.close()
            require(proc.stdout.readline() == "", "extra reply")
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
            raise
        if proc.wait():
            raise RuntimeError("joint replay failed")
    return records


def inputs(folder, motor_binary):
    meta, rows = archive(folder, journal.fingerprint(motor_binary))
    require(meta.get("command") and meta.get("context") and meta.get("asymmetric")
            and meta["seed"] in (7711,7713) and meta["ports"] == PORTS and meta["wiring"] == WIRING
            and journal.fingerprint(folder/"learned.nvm") == meta["checkpoint"], "wrong E7 source")
    plan = list(schedule(meta["seed"]))
    check_rows(rows, meta, keyboard(meta["layout"]), plan)
    events = list(map(json.loads, (folder/"actions.jsonl").read_text().splitlines()))
    verify_actions(events, rows, meta["clock"], plan)
    return meta, rows[PRACTICE:]


def matching(first, second):
    require(len(first) == len(second) and all(all(a[k] == b[k] for k in ("row","motor","forecast"))
            for a,b in zip(first,second,strict=True)), "restart changed an observation")


def gate(conditions):
    """Apply the registered transfer criterion to each four-way block."""
    require(set(conditions) == set(ARMS), "incomplete comparisons")
    blocks = []
    for i in range(2):
        data = {arm:conditions[arm]["scores"]["var"]["blocks"][i] for arm in (PRIMARY,*CONTROLS)}
        ready = all(d["complete"] and d["scored"] == 4 for d in data.values())
        observed = data[PRIMARY]["hits"]
        controls = {k:data[k]["hits"] for k in CONTROLS}
        blocks.append(dict(block=i, complete=ready, hits=observed, controls=controls,
                           passed=ready and observed >= 3 and observed > max(controls.values())))
    return dict(primary=PRIMARY, phase="var", blocks=blocks, passed=all(b["passed"] for b in blocks))


def summary(trace):
    predictions = [r["forecast"] for r in trace]
    last = predictions[-1]
    return dict(windows=len(trace), neurons=last["neurons"], synapses=last["synapses"],
                direct=last["direct"], context=last["context"], formed=sum(f["formed"] for f in predictions),
                changes=sum(len(f["changes"]) for f in predictions),
                spikes=sum(len(f["spikes"]) for f in predictions), first_observed=predictions[0]["observed"],
                last_forecast=last["at"], first_motor=trace[0]["motor"]["start"],
                last_motor=trace[-1]["motor"]["end"])


def scores(rows, tests):
    results = {}
    for i,phase in enumerate(PHASES):
        group = rows[STEPS*i:STEPS*(i+1)]
        results[phase] = score(group, [r["forecast"]["drive"] for r in tests[phase]])
    return results


def branch(name, binary, initial, dest, rows, images):
    """All held-out and familiar probes start independently, after the same learning."""
    width = TRAINED.get(name, TRAINED[PRIMARY])
    aligned = name != "short"
    ref = Reference(width, aligned)
    source = dest/(name+".nvm")
    restart = None
    raw = {}
    if name == "untrained":
        source = initial
    else:
        practice = rows[:TRAIN]
        raw["training"] = run(binary, initial, practice, images, ref, save=source)
        # Reconstruct a second time, with an interruption inside a trial.
        middle = dest/(name+"-split.nvm")
        check = Reference(width, aligned)
        repeated = run(binary, initial, practice[:SPLIT], images, check, save=middle)
        with TemporaryDirectory() as work:
            end = Path(work)/"repeated.nvm"
            repeated += run(binary, middle, practice[SPLIT:], images, check, resume=True, save=end)
            matching(raw["training"], repeated)
            digest = journal.fingerprint(end)
            require(digest == journal.fingerprint(source), "restarted checkpoint diverged")
        raw["restarted"] = repeated
        restart = dict(after=SPLIT, split_sha256=journal.fingerprint(middle), final_sha256=digest,
                       identical_windows=len(repeated))

    def test(arm, cut=False):
        tests = {}
        for phase in ("var", "home", "usr"):
            group = [r for r in rows if r["phase"] == phase]
            tests[phase] = run(binary, source, group, images, ref.frozen(cut), resume=name != "untrained")
        result = dict(arm=arm, width=width, aligned=aligned, cut=cut, source=journal.fingerprint(source),
                      restart=None if cut else restart, training=summary(raw["training"]) if not cut and raw else None,
                      tests={phase:summary(trace) for phase,trace in tests.items()}, scores=scores(rows,tests))
        file = dest/(arm+".json.gz")
        journal.store(file, dict({} if cut else raw, tests=tests, measurements=result))
        return dict(result, sha256=journal.fingerprint(file))

    result = {name:test(name)}
    if name == PRIMARY:
        result["cut"] = test("cut", True)
    return result


def readback(folder, results, rows, dest):
    """Recheck the archived traces and all labels, including each resumed clock."""
    conditions = results["conditions"]
    require(results["checkpoint"] == journal.fingerprint(folder/"learned.nvm"), "motor source changed")
    require(results["wiring"] == WIRING and results["lead_us"] == OBSERVE-SAMPLE
            and results["rows"] == [dict(i=r["i"],before=r["before"],after=r["after"]) for r in rows],
            "wrong inputs or time base")
    profiles = {}
    controls = {}
    for arm in ARMS:
        info = conditions[arm]
        file = dest/(arm+".json.gz")
        require(journal.fingerprint(file) == info["sha256"], "raw trace changed")
        with gzip.open(file) as stream:
            raw = json.load(stream)
        require(raw["measurements"] == {k:v for k,v in info.items() if k != "sha256"}, "changed result")
        ref = Reference(TRAINED.get(arm,TRAINED[PRIMARY]), arm != "short")
        require((info["width"],info["aligned"],info["cut"]) ==
                (ref.width,ref.aligned,arm=="cut"), "wrong intervention")

        def verify(reference, trace, group):
            last = 0
            for record,row in zip(trace, group, strict=True):
                require(record["row"] == row["i"] and last < record["sent_ns"] <= record["received_ns"],
                        "noncausal image exchange")
                reference.check(row,record)
                last = record["received_ns"]

        if arm in TRAINED:
            verify(ref, raw["training"], rows[:TRAIN])
            matching(raw["training"], raw["restarted"])
            verify(Reference(ref.width, ref.aligned),raw["restarted"],rows[:TRAIN])
            require(summary(raw["training"]) == info["training"] and
                    journal.fingerprint(dest/(arm+".nvm")) == info["source"] == info["restart"]["final_sha256"]
                    and journal.fingerprint(dest/(arm+"-split.nvm")) == info["restart"]["split_sha256"],
                    "training record or checkpoint changed")
            if arm == PRIMARY:
                trained = ref
        elif arm == "cut":
            require(info["source"] == conditions[PRIMARY]["source"], "wrong blocked state")
            ref = trained
        else:
            require(info["source"] == results["checkpoint"], "wrong untrained state")
        for i,phase in enumerate(PHASES):
            trace = raw["tests"][phase]
            verify(ref.frozen(arm == "cut"), trace, rows[i*STEPS:(i+1)*STEPS])
            require(summary(trace) == info["tests"][phase], "probe summary changed")
        require(scores(rows, raw["tests"]) == info["scores"], "scores differ from archived drives")
        profiles[arm] = patterns(info["scores"],raw["tests"])
        if arm in ("n0","cut","short"):
            controls[arm] = [r["forecast"]["drive"] for p in PHASES for r in raw["tests"][p]]
    require(gate(conditions) == results["gate"], "transfer gate changed")
    return dict(patterns=profiles, equal_control_drives=controls["cut"] == controls["n0"] == controls["short"])


def patterns(results, tests):
    """Distinguish a changed prediction from changed comparison targets."""
    if not all(results[p]["complete"] for p in PHASES):
        return dict(complete=False)
    samples = defaultdict(list)
    for phase in PHASES:
        for block in results[phase]["blocks"]:
            for item in block["trials"]:
                i = item["forecast_index"]
                samples[item["word"]].append((tuple(tests[phase][i]["forecast"]["drive"]),
                                              frozenset(tests[phase][i+1]["motor"]["active"])))
    words = {}
    for word in WORDS:
        observations = samples[word]
        a,b,c = [obs[1] for obs in observations[::2]]
        words[word] = dict(predictions=len({p for p,_ in observations}),
                           repeated=observations[::2] == observations[1::2],
                           home_usr=len(a&b), home_var=len(a&c), usr_var=len(b&c))
    return dict(complete=True, words=words)


def experiment(folder, dest, binary, motor_binary, jobs=2):
    os.umask(0o077)
    require(1 <= jobs <= 4, "choose one to four workers")
    meta, rows = inputs(folder, motor_binary)
    build = journal.fingerprint(binary)
    dest.mkdir(parents=True)
    conditions = {}
    with TemporaryDirectory() as work:
        images = restore(folder, rows, Path(work)/"frames")
        for i,(key,path) in enumerate(images.items()):
            images[key] = path.rename(path.with_name(f"{i}.ppm"))
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            def one(name):
                return branch(name, binary, folder/"learned.nvm", dest, rows, images)
            for batch in pool.map(one, (*TRAINED,"untrained")):
                conditions.update(batch)
    require(build == journal.fingerprint(binary) and meta["hashes"]["journal.jsonl"] ==
            journal.fingerprint(folder/"journal.jsonl"), "build or inputs changed")
    result = dict(seed=meta["seed"], layout=meta["layout"], binary=build, motor_binary=meta["binary"],
                  checkpoint=meta["checkpoint"], journal=meta["hashes"]["journal.jsonl"], images=len(images),
                  rows=[dict(i=row["i"],before=row["before"],after=row["after"]) for row in rows],
                  wiring=WIRING, lead_us=OBSERVE-SAMPLE, conditions=conditions, gate=gate(conditions))
    readback(folder,result,rows,dest)
    result["verified"] = True
    journal.store(dest/"results.json",result)
    return result


def compare(root):
    guests = {}
    for seed,layout in ((7711,"normal"),(7713,"reverse")):
        path = root/f"{seed}-{layout}"/"results.json"
        report = json.loads(path.read_bytes())
        require(report["verified"] and report["seed"] == seed and report["layout"] == layout and
                report["gate"] == gate(report["conditions"]), "unverified report")
        table = {}
        for name, info in report["conditions"].items():
            table[name] = {phase:dict(hits=s["hits"], scored=s["scored"], ties=s["ties"],
                                      group_hits=s["group_hits"], overlap=s["overlap"],
                                      by_block=[b["hits"] for b in s["blocks"]],
                                      at_least=[p["at_least"] for p in s["permutations"]])
                           for phase,s in info["scores"].items()}
        guests[str(seed)] = dict(results=journal.fingerprint(path), gate=report["gate"], table=table)
    return dict(guests=guests, passed=all(g["gate"]["passed"] for g in guests.values()))


def verify(folder, dest, binary, motor_binary):
    meta, rows = inputs(folder, motor_binary)
    results = json.loads((dest/"results.json").read_bytes())
    require(results["verified"] and results["binary"] == journal.fingerprint(binary)
            and results["motor_binary"] == meta["binary"] and results["seed"] == meta["seed"]
            and results["layout"] == meta["layout"] and results["journal"] == meta["hashes"]["journal.jsonl"],
            "mismatched E7b sources")
    with TemporaryDirectory() as work:
        require(len(restore(folder,rows,Path(work)/"images")) == results["images"], "changed RGB inventory")
    details = readback(folder,results,rows,dest)
    return dict(gate=results["gate"], **details)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="E7 guest recording")
    parser.add_argument("dest", type=Path, help="fresh private results directory")
    parser.add_argument("--binary", type=Path, help="forecast build, defaults to echo-effect in the lab")
    parser.add_argument("--motor-binary", type=Path, help="E7 recording build, defaults to echo in the lab")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--both", action="store_true", help="use lab and results roots for both recordings")
    parser.add_argument("--check", action="store_true", help="verify archived data without running the binaries")
    args = parser.parse_args()
    lab = args.folder if args.both else args.folder.parent
    for name in (("7711-normal","7713-reverse") if args.both else ("",)):
        paths = (args.folder/name, args.dest/name, args.binary or lab/"echo-effect", args.motor_binary or lab/"echo")
        if args.check:
            print(journal.compact(verify(*paths)))
        else:
            print(journal.compact(experiment(*paths, jobs=args.jobs)["gate"]))
    if args.both:
        result = compare(args.dest)
        path = args.dest/"comparison.json"
        if args.check:
            require(result == json.loads(path.read_bytes()), "changed comparison")
        else:
            journal.store(path,result)
        print(journal.compact(dict(passed=result["passed"])))
