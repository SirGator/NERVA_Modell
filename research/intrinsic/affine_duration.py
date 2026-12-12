"""Offline local plasticity and repeated exposure under a fixed visual history.

No live actions. Both task probes use a still, with no pending physical taps.
"""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import affine, class_audit, hundred as h, hundred_audit as audit, hundred_controls as ctrl
from .audit import require
from .class_scale import Fork, TASKS, read


def material(archive, tmp):
    """Use exactly one recorded history across all conditions."""
    board, school = archive/"H100", archive/"H102"
    index, report = read(school/"meta.json"), read(school/"audit.json")
    require(index["completed"] and index["parent_hash"] == journal.fingerprint(board/"meta.json")
            and report["manifest_sha256"] == journal.fingerprint(school/"meta.json")
            and index["protocol"] == "H102" and index["attenuate"], "missing original audit")
    f = Fork(0, "correct")
    def load(folder, count):
        meta = read(folder/"meta.json")
        require(journal.fingerprint(folder/"journal.jsonl") == meta["hashes"]["journal.jsonl"],
                "changed journal")
        if folder != board:
            require(index["run_hashes"][folder.name] == journal.fingerprint(folder/"meta.json"),
                    "changed source")
        rows = [r for r in audit.lines(folder/"journal.jsonl") if r["trial"] == 0]
        require(len(rows) == count and [r["slot"] for r in rows] == list(range(count))
                and all(r["cells"] == 100_000 and r["seed"] == 71 for r in rows), "history")
        return rows

    room = load(board, 12)
    teaching = load(school/f.name, 16)
    chain = room + teaching
    for i, row in enumerate(chain):
        require(row["executed"] == (chain[i-1]["sent"] if i else []), "incomplete key chain")
    paths = audit.restore(board, room, tmp)
    samples = [(paths[r["image"]], r["executed"]) for r in room]
    paths = class_audit.sensor_images(school/f.name, teaching, tmp, True)
    lesson = [(paths[r["image"]], r["executed"]) for r in teaching]
    probes = {}
    for task in TASKS:
        folder = school/f._replace(task=task).name
        first = load(folder, 6)[0]
        require(report["runs"][folder.name]["starts_at_setup"], "start cursor mismatch")
        paths = class_audit.sensor_images(folder, [first], tmp, True)
        probes[task] = [(paths[first["image"]], [])] * 6
    require(len({v[0][0] for v in probes.values()}) == 2, "same image")
    return samples, lesson, probes, [r["net"] for r in chain]


def variants(tmp, out):
    original = affine.ROOT/"examples"
    for path, digest in affine.BASE.items():
        require(journal.fingerprint(original/path) == digest, f"source {path}")
    base = (original/"hundred.rs").read_text()
    frozen = ctrl.variants(base)["frozen"]
    models = dict(base=base, frozen=frozen)
    # Private variants all use the base serialization and never leave this
    # temporary directory. Each saved state is loaded only by its producer.
    for name, source in (("affine", base), ("affine_frozen", frozen)):
        header = source[source.index("fn sources("):source.index("struct Batch")]
        models[name] = ctrl.change(source, header, 'include!("hundred/affine.rs");\n\n')
    return ctrl.build(tmp, out, models)


def train(model, name, n, repetitions, history, tmp, out):
    samples, lesson, probes, original = history
    folder = tmp/f"{name}-{n}"
    folder.mkdir()
    dims, peak, tick, old = h.sizes(model), 0, 0, None
    previous, ever = [0]*8, 0
    frozen = "frozen" in name
    stages = {}
    def replay(inputs, save, label):
        nonlocal peak
        guard = h.budget(folder, n, dims, peak)
        prior, count = previous, ever
        result = []
        with h.process(model, n, old, save, expected_tick=tick) as (info, query):
            for i, (frame, echo) in enumerate(inputs):
                net = query(frame, echo)
                row = dict(net=net, sent=net["keys"], cells=n, motor=net["motor"], executed=echo)
                prior, count = audit.check_net(row, tick+4*i, prior, count)
                result.append(net)
        peak = max(peak, info["peak"])
        require(peak < guard["reserve"], "unexpected peak")
        require(all(b["increase"] == b["decrease"] == b["movement"] == 0
                    for b in ctrl.bins(result)) == frozen, "weight control")
        journal.store(out/f"{name}-{n}-{label}.json.gz", dict(guard=guard, process=info, nets=result))
        return result, prior, count

    last = 0
    for number in repetitions:
        chunk = samples if number == 0 else lesson * (number-last)
        save = folder/f"{number}.nvm"
        nets, previous, ever = replay(chunk, save, f"{number}-train")
        if name == "base" and n == 100_000 and number <= 1:
            ctrl.require_exact(nets, original[:12] if not number else original[12:])
        if old is not None:
            old.unlink()
        old, last = save, number
        tick += 4*len(chunk)
        tests = {k: replay(v, None, f"{number}-{k}")[0] for k, v in probes.items()}
        stages[number] = dict(tick=tick, train=nets, **tests)
    old.unlink()
    return stages


def contrast(learned, fixed):
    rows = []
    for k in learned:
        a, b = learned[k], fixed[k]
        require(a["tick"] == b["tick"] == 48+64*k, "dose")
        actual, frozen = a["train"], b["train"]
        delta = ctrl.compare(actual, frozen)
        require(not delta["differences"]["visual_arrivals"]["count"], "input disagreement")
        tests = {}
        for label, obj in (("plastic", a), ("frozen", b)):
            delta_tasks = ctrl.compare(obj["equal"], obj["same"])
            tests[label] = dict(choices=[ctrl.sequence(obj[t]) for t in TASKS],
                                task_changes=delta_tasks["changed_choices"],
                                arrival_changes=delta_tasks["differences"]["motor_arrivals"]["count"])
        rows.append(dict(repetitions=k, tick=a["tick"], changed=delta["changed_choices"],
                         slots=len(actual), motor_ticks=delta["differences"]["motor_arrivals"]["count"],
                         first=delta["differences"], tests=tests, plastic=ctrl.metrics(actual),
                         frozen=ctrl.metrics(frozen), probe_changes={
                         task: ctrl.compare(a[task], b[task])["changed_choices"] for task in TASKS}))
    return rows


def run(root, out, large=False):
    os.umask(0o077)
    sizes = (100_000_000,) if large else (100_000, 1_000_000)
    exposures = (0, 1) if large else (0, 1, 6, 24)
    ctrl.memory_limit(max(sizes))
    out.mkdir()
    with TemporaryDirectory(dir=out) as folder:
        tmp = Path(folder)
        history = material(root, tmp)
        binaries = variants(tmp, out)
        results = dict(source=journal.fingerprint(root/"H102/meta.json"),
                       binary={k: journal.fingerprint(v) for k, v in binaries.items()}, cells={})
        for n in sizes:
            table = results["cells"][n] = {}
            for graph, fixed in (("base", "frozen"), ("affine", "affine_frozen")):
                studies = []
                for key in (graph, fixed):
                    studies.append(train(binaries[key], key, n, exposures, history, tmp, out))
                table[graph] = contrast(*studies)
                print(n, graph, [len(t["changed"]) for t in table[graph]], flush=True)
                journal.store(out/"summary.json", results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--large", action="store_true", help="100M only, probes before and after one lesson")
    args = cli.parse_args()
    run(args.archive.resolve(), args.out.resolve(), args.large)
