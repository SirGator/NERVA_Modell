"""H126. H106 sensor, action and state layout with H123 local motor regulation."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from .exposure import filter_frame
from .hundred import SIZES, process, sizes
from .hundred_audit import exact, lines
from .hundred_controls import change, memory_limit
from .long_build import compile_models, hashes
from . import scale_audit as ref, terminal_scale as original
from .terminal_audit import read
from .terminal_desk import BLANK, name
from .terminal_study import ALLOWED

MAGIC = "NV126K01"


def generate(root):
    prior = root.parent/"H106"
    previous = ref.build(prior)
    files = original.generate(read(root.parent/"H103/study.json"))
    checkpoint = "hundred/checkpoint.rs"
    files[checkpoint] = files[checkpoint].replace("NV105K01", "NV106K01")
    del files["fixed.rs"]
    files["ports.rs"] = original.scale(files.pop("keys.rs"))
    require(hashes(files) == previous["sources"], "H106 source identity")
    files[checkpoint] = files[checkpoint].replace("NV106K01", MAGIC)
    text = files.pop("ports.rs").replace("NV106K01", MAGIC)
    text = change(text, "struct Network {", """const SWITCH: u32 = 48;
const RATE: f32 = 1.;
struct Network {
    rule: nerva::learning::LocalHomeostasis,""")
    text = change(text, "let (h, cells) = if &magic", "let (mut h, cells) = if &magic")
    text = change(text, "        let previous = cells", """        let config = nerva::config::HomeostasisConfig {
            enabled: RATE > 0.,
            intrinsic_adjustment_rate: RATE,
            min_intrinsic_current: -25.,
            max_intrinsic_current: 25.,
            ..Default::default()
        };
        config.validate()?;
        assert_eq!(config.update_interval_us, 10 * DT);
        let rule = nerva::learning::LocalHomeostasis::new(&config);
        if h.tick < SWITCH {
            return Err("missing H103 history".into());
        }
        if h.tick == SWITCH && config.enabled {
            for cell in &mut h.motor {
                cell.reset_homeostasis_time_anchor(SimTime(u64::from(h.tick)*DT))?;
            }
        }
        let previous = cells""")
    text = change(text, "            kernel: Kernel::new()?,", "            rule,\n            kernel: Kernel::new()?,")
    files["balanced.rs"] = change(text, '            bins.push(json!({"core":', """
            if self.rule.is_enabled() && (tick - SWITCH).is_multiple_of(10) {
                for cell in &mut self.h.motor {
                    self.rule.maintain(cell, at).map_err(|nerva::learning::HomeostasisError::Neuron(e)| e)?;
                    assert!(cell.predicted_intrinsic_spike_at(at).is_none());
                }
            }
            let current: [f32; P] = std::array::from_fn(|i| self.h.motor[i].intrinsic_current());
            bins.push(json!({"current":current,"core":""")
    files["hold.rs"] = change(files["balanced.rs"], "const RATE: f32 = 1.;", "const RATE: f32 = 0.;")
    return files


def verify(tmp, root):
    prior = root.parent/"H106"
    meta = read(prior/"live/meta.json")
    verified = read(prior/"live/audit.json")
    require(verified["replayed"] and verified["manifest_sha256"] == journal.fingerprint(prior/"live/meta.json")
            and meta["hashes"]["journal.jsonl"] == journal.fingerprint(prior/"live/journal.jsonl"), "original data")
    rows = lines(prior/"live/journal.jsonl")
    dims = sizes(tmp/"balanced")
    require(dims == sizes(tmp/"hold") == read(prior/"study.json")["dims"], "changed layout")
    peak, results = 0, []

    def play(label, source, save, images, tick):
        nonlocal peak
        cap = ref.reserve(root, n, dims, peak)
        with process(tmp/label, n, source, save, expected_tick=tick) as (info, query):
            answers = []
            for r in images:
                journal.restore_frame(prior/"live", r["sensor"], tmp/"screen.ppm")
                answers.append(query(tmp/"screen.ppm", r["executed"]))
        peak = max(peak, info["peak"])
        require(peak < cap, "unexpected size")
        return answers

    for run in meta["runs"][:4]:
        n, i = run["cells"], run["first"]
        source = root.parent/run["old"]
        expected = prior/run["save"]
        require(journal.fingerprint(source) == run["before"] and journal.fingerprint(expected) == run["after"],
                "reference digests")
        images = rows[i:i+4]
        full, cut, end = (tmp/k for k in ("full", "cut", "end"))
        control = play("hold", source, full, images, 48)
        for value, row in zip(control, images, strict=True):
            for b in value["bins"]:
                require(b.pop("current") == [0]*29, "inactive current")
            require(exact(value, row["net"]), "H106 mismatch")
        require(full.read_bytes()[8:-8] == expected.read_bytes()[8:-8], "H106 state")
        full.unlink()
        live = play("balanced", source, full, images, 48)
        split = play("balanced", source, cut, images[:1], 48)+play("balanced", cut, end, images[1:], 80)
        require(all(exact(x, y) for x, y in zip(live, split, strict=True)) and
                journal.fingerprint(end) == journal.fingerprint(full), "lost maintenance phase")
        for t, (a, b) in enumerate(zip(live[0]["bins"][:10], control[0]["bins"][:10], strict=True), 1):
            amps = a.pop("current")
            require(any(amps) == (t == 10) and dict(a, us=0) == dict(b, us=0), "first update")
        results.append(dict(trial=run["trial"], cells=n, original=run["after"], active=journal.fingerprint(end)))
        print("checked", results[-1], flush=True)
        for p in (cut, end, full):
            p.unlink()
    return dict(checks=results, peak=peak), dims


def build(root):
    root.mkdir()
    files = generate(root)
    with TemporaryDirectory(dir=root) as work:
        tmp = Path(work)
        compile_models(tmp, files)
        checks, dims = verify(tmp, root)
        shutil.copy2(tmp/"balanced", root/"ports")
    base = read(root.parent/"H106/study.json")
    journal.store(root/"study.json", dict(study="H126", magic=MAGIC, rate=1, dims=dims, reference=base["reference"],
                  checks=checks, sources=hashes(files), binary=journal.fingerprint(root/"ports"),
                  h103=base["h103"], setup=base["setup"], prior=journal.fingerprint(root.parent/"H106/study.json"),
                  plan=journal.fingerprint(Path(__file__).with_name("H126.md")), controller=journal.fingerprint(Path(__file__))))


def run(state, archive, prior, root):
    study = read(root/"study.json")
    binary = root/"ports"
    setup = read(prior/"setup/meta.json")
    require(study["binary"] == journal.fingerprint(binary) and study["study"] == "H126" and study["rate"] == 1
            and study["plan"] == journal.fingerprint(Path(__file__).with_name("H126.md"))
            and study["controller"] == journal.fingerprint(Path(__file__))
            and study["sources"] == hashes(generate(root))
            and study["setup"] == journal.fingerprint(prior/"setup/meta.json")
            and study["h103"] == journal.fingerprint(archive/"H100/audit.json")
            and setup["iso"] == (state/"iso.sha256").read_text().split()[0], "archive changed")
    prior_end = read(archive/"H100/audit.json")["states"]
    h103 = lines(archive/"H100/journal.jsonl")
    dims = sizes(binary)
    folder = root/"live"
    require(shutil.disk_usage(root).free > sum(SIZES)*88 + 14*2**30, "checkpoint space")
    meta = dict(protocol="H126", role="live", iso=setup["iso"], created=time.time(), runs=[],
                study=journal.fingerprint(root/"study.json"), setup=study["setup"],
                controller=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H126.md")))
    with bench.record(state, folder, BLANK) as (device, camera, take, tmp), \
            (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start, devices=classroom.check_device(device.stream, state, training=False))
        journal.store(folder/"meta.json", meta)
        raw, filtered = tmp/"screen.ppm", tmp/"sensor.ppm"
        peak = 0
        for trial in range(2*len(SIZES)):
            group, part = divmod(trial, 2)
            n, task = SIZES[group], part+2
            old = archive/"H100/states"/f"{2*group}-1.nvm"
            before = prior_end[old.name]
            parent = h103[(2*group+1)*12-1]
            require(journal.fingerprint(old) == before and parent["cells"] == n and parent["slot"] == 11 and
                    parent["trial"] == 2*group and parent["net"]["end"] == 480000, "wrong H103 endpoint")
            previous = parent["sent"]
            save = f"live/states/{trial}.nvm"
            guard = ref.model.budget(root, n, dims, peak)
            require(guard["reserve"] == ref.reserve(root, n, dims, peak), "cgroup allowance")
            print("start", trial, n, guard, flush=True)
            entry = dict(arm=str(n), cells=n, part=part, first=trial*4, previous=previous, tick=48, trial=trial,
                         old=str(old.relative_to(root.parent)), save=save, before=before, binary="ports", budget=guard)
            with process(binary, n, old, root/save, expected_tick=48) as (info, query):
                sample = Resources(info["pid"])
                device.log(dict(t=now(), origin="extern", type="restore", values=[trial, 0, task]))
                snapshot(device.stream, name=name(task))
                time.sleep(.55)
                device.log(dict(t=now(), origin="extern", type="handover", values=[trial, 0, "own"]))
                for slot in range(4):
                    t = take(raw)
                    filter_frame(raw, filtered)
                    net = query(filtered, previous)
                    decided = now()
                    sent = net["keys"]
                    require(len(sent) <= 1 and set(sent) <= ALLOWED and net["neurons"] == n+314 and
                            net["synapses"] == n*5+29*384 and len(net["bins"]) == 32 and
                            net["start"] == (48+slot*32)*10000+1 and net["end"] == (80+slot*32)*10000, "output")
                    if sent:
                        device.tap(sent, "neuronal", .045)
                    released = now()
                    image, sensor = journal.save_frame(folder, raw), journal.save_frame(folder, filtered)
                    time.sleep(.48 if sent == ["ret"] else .20)
                    captured = take(raw)
                    row = dict(i=trial*4+slot, cells=n, arm=str(n), trial=trial, episode=part, task=task,
                               slot=slot, role="own", t=t, decided=decided, released=released,
                               executed=previous, sent=sent, external=[], net=net, image=image, sensor=sensor,
                               after=journal.save_frame(folder, raw), captured=captured, system=sample.read())
                    print(journal.compact(row), file=log, flush=True)
                    previous = sent
            require(info["peak"] < guard["reserve"], "unexpected memory use")
            peak = max(peak, info["peak"])
            entry.update(after=journal.fingerprint(root/save), info=info, count=4, pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json", meta)
            print("end", trial, n, info["peak"], info["bytes"], flush=True)
    meta.update(completed=time.time(), hashes={f: journal.fingerprint(folder/f)
                for f in ("actions.jsonl", "journal.jsonl", "clock.jsonl", "guest.mp4")})
    journal.store(folder/"meta.json", meta)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--guest", type=Path)
    args = cli.parse_args()
    root = args.root.resolve()
    memory_limit(max(SIZES))
    if args.guest:
        run(args.guest.resolve(), root.parent/"H103", root.parent/"H105", root)
    else:
        build(root)
