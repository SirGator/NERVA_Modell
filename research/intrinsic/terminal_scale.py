"""H106. Run the same 29 physical ports at seven scales from H103 parents."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from .exposure import filter_frame
from .hundred import SIZES, budget, process, sizes
from .hundred_audit import exact, lines
from .hundred_controls import ROOT, change
from .terminal_build import between, generate, N
from .terminal_desk import BLANK, name
from .terminal_study import ALLOWED


def scale(text):
    text = between(text, "fn extend(", "#[cfg(test)]", "")
    text = between(text, '    if args.len() == 3 && args[0] == "--extend"', '    if args == ["--sizes"]', "")
    text = change(text, "const N: usize = 1_000_000;", "#[cfg(test)]\nconst N: usize = 1_000_000;")
    text = change(text, "let base = (2 * j + 1) * (n / (2 * OUT));", """let base = if n == 100_000 {
            (j / 32) * 12500 + 640 + 375 * (j % 32)
        } else {
            (2 * j + 1) * (n / (2 * OUT))
        };""")
    text = between(text, "        if n != N || seed != 71", "        if h.sensory", """
        if ![100000,1000000,5000000,10000000,25000000,50000000,100000000].contains(&n) || seed != 71 {
            return Err("wrong H106 population".into());
        }
        let path = load.ok_or("H106 requires a checkpoint")?;
        let mut magic = [0; 8];
        std::io::Read::read_exact(&mut std::fs::File::open(&path)?, &mut magic)?;
        let (h, cells) = if &magic == b"NV106K01" {
            checkpoint::load(&path, n, seed)?
        } else {
            let (mut h, cells) = legacy::load(&path, n, seed)?;
            if h.tick != 48 || h.motor.len() != 2 || h.copies.len() != 2 {
                return Err("invalid H103 state".into());
            }
            for k in 2..P {
                h.motor.push(neuron(V + n + 2*k)?);
                h.copies.push(neuron(V + n + 2*k + 1)?);
            }
            (h, cells)
        };
""")
    text = change(text, "    fn disjoint_hardware() {", """    fn disjoint_hardware() {
        for n in [100000,N,5000000,10000000,25000000,50000000,100000000] {
            check(n);
        }
    }

    fn check(n: usize) {""")
    return text.replace("motor_sources(N, k)", "motor_sources(n, k)").replace("N / AREAS", "n / AREAS")


def read(path):
    return json.loads(path.read_text())


def build(archive, prior, root):
    files = generate(read(archive/"study.json"))
    h105 = read(prior/"study.json")
    require({k: sha256(v.encode()).hexdigest() for k, v in files.items()} == h105["sources"], "H105 mismatch")
    files["hundred/checkpoint.rs"] = files["hundred/checkpoint.rs"].replace("NV105K01", "NV106K01")
    del files["fixed.rs"]
    files["ports.rs"] = scale(files.pop("keys.rs"))
    root.mkdir(parents=True)
    with TemporaryDirectory() as work:
        tmp = Path(work)
        dest = tmp/"examples"
        (dest/"hundred").mkdir(parents=True)
        for k, text in files.items():
            (dest/k).write_text(text)
        shutil.copyfile(ROOT/"Cargo.lock", tmp/"Cargo.lock")
        manifest = (ROOT/"Cargo.toml").read_text()
        for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
            manifest = change(manifest, json.dumps(path), json.dumps(str((ROOT/path).resolve()), ensure_ascii=False))
        (tmp/"Cargo.toml").write_text(manifest)
        target = Path(os.environ.get("CARGO_TARGET_DIR", tmp/"target")).resolve()
        for job in ("test", "build"):
            command = ["cargo", job, "--offline", "--release", "--locked", "-j1", "--example", "ports"]
            subprocess.run(command, env={**os.environ, "CARGO_TARGET_DIR": str(target)}, cwd=tmp, check=True)
        shutil.copy2(target/"release/examples/ports", root/"ports")
        first = read(prior/"train/meta.json")["runs"][0]
        parent = archive/"H100/states/2-1.nvm"
        require(journal.fingerprint(parent) == h105["parent"], "parent")
        dims = sizes(root/"ports")
        guard = budget(root, N, dims, 0)
        with (prior/"train/journal.jsonl").open() as log:
            rows = [json.loads(next(log)) for _ in range(first["count"])]
        with process(root/"ports", N, parent, tmp/"save", expected_tick=48) as (info, query):
            for r in rows:
                journal.restore_frame(prior/"train", r["sensor"], tmp/"screen.ppm")
                require(exact(query(tmp/"screen.ppm", r["executed"]), r["net"]), "reference response")
        # Only the checkpoint family magic differs. The checksum covers the magic too.
        require(len(rows) == 96 and (tmp/"save").read_bytes()[8:-8] ==
                (prior/first["save"]).read_bytes()[8:-8], "reference payload")
        budget(root, N, dims, info["peak"])
        with process(root/"ports", N, tmp/"save", tmp/"again", expected_tick=3120):
            pass
        require(journal.fingerprint(tmp/"again") == journal.fingerprint(tmp/"save"), "checkpoint reload")
        journal.store(root/"study.json", dict(study="H106", magic="NV106K01", dims=dims,
                      reference=dict(guard=guard, windows=len(rows), endpoint=first["after"], peak=info["peak"]),
                      binary=journal.fingerprint(root/"ports"), setup=journal.fingerprint(prior/"setup/meta.json"),
                      h103=journal.fingerprint(archive/"H100/audit.json"),
                      sources={k: journal.fingerprint(dest/k) for k in files}))


def run(state, archive, prior, root):
    study = read(root/"study.json")
    binary = root/"ports"
    setup = read(prior/"setup/meta.json")
    require(study["binary"] == journal.fingerprint(binary) and study["reference"]["windows"] == 96
            and study["setup"] == journal.fingerprint(prior/"setup/meta.json")
            and study["h103"] == journal.fingerprint(archive/"H100/audit.json")
            and setup["iso"] == (state/"iso.sha256").read_text().split()[0], "archive changed")
    prior_end = read(archive/"H100/audit.json")["states"]
    h103 = lines(archive/"H100/journal.jsonl")
    dims = sizes(binary)
    folder = root/"live"
    require(shutil.disk_usage(root).free > sum(SIZES)*88 + 14*2**30, "checkpoint space")
    meta = dict(protocol="H106", role="live", iso=setup["iso"], created=time.time(), runs=[],
                study=journal.fingerprint(root/"study.json"), setup=study["setup"],
                controller=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H106.md")))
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
            guard = budget(root, n, dims, peak)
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
    cli.add_argument("root", type=Path, help="new H106 directory alongside H103 and H105")
    cli.add_argument("--guest", type=Path, help="run previously built study in the H105 lab")
    args = cli.parse_args()
    root = args.root.resolve()
    locations = (root.parent/"H103", root.parent/"H105", root)
    if args.guest:
        run(args.guest.resolve(), *locations)
    else:
        build(*locations)
