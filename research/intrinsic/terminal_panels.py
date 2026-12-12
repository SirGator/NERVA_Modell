"""H107. Observe four passive motor samples over the original free trajectory."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact, lines
from .hundred_controls import ROOT, change
from .terminal_audit import PORTS
from .terminal_build import generate, N
from .terminal_scale import read


def instrument(text):
    for before, after in (
        ("struct Network {", 'include!("hundred/panels.rs");\nstruct Network {\n    panels: Panels,'),
        ("            h,\n            kernel:", "            panels: Panels::new(&h)?,\n            h,\n            kernel:"),
        ("            bins.push(json!", """            let observed = self.panels.observe(&self.previous, at)?;
            bins.push(json!"""),
        ('"copy":copied,', '"panels":observed,"copy":copied,'),
    ):
        text = change(text, before, after)
    return text


def build(root, out, tmp):
    prior = read(root/"study.json")
    files = generate(read(root.parent/"H103/study.json"))
    dest = tmp/"examples"
    (dest/"hundred").mkdir(parents=True)
    for k, text in files.items():
        (dest/k).write_text(text)
    require({k: journal.fingerprint(dest/k) for k in files} == prior["sources"], "H105 mismatch")
    (dest/"keys.rs").write_text(instrument(files["keys.rs"]))
    shutil.copyfile(ROOT/"examples/hundred/panels.rs", dest/"hundred/panels.rs")
    shutil.copyfile(out/"contacts.bin", dest/"hundred/contacts.bin")
    shutil.copyfile(ROOT/"Cargo.lock", tmp/"Cargo.lock")
    manifest = (ROOT/"Cargo.toml").read_text()
    for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
        manifest = change(manifest, json.dumps(path), json.dumps(str((ROOT/path).resolve()), ensure_ascii=False))
    (tmp/"Cargo.toml").write_text(manifest)
    target = Path(os.environ.get("CARGO_TARGET_DIR", tmp/"target")).resolve()
    for task in ("test", "build"):
        cmd = ["cargo", task, "--offline", "--release", "--locked", "-j1", "--example", "keys"]
        subprocess.run(cmd, check=True, cwd=tmp, env={**os.environ, "CARGO_TARGET_DIR": str(target)})
    shutil.copy2(target/"release/examples/keys", out/"passive")


def panel(bins, group):
    counts, spikes, times = [0]*29, [0]*29, [32]*29
    for j, b in enumerate(bins):
        for k, (count, hit) in enumerate(b[group*29:group*29+29]):
            counts[k] += count
            spikes[k] += hit
            if hit:
                times[k] = min(times[k], j)
    ranks = list(zip(spikes, [-v for v in times], counts, strict=True))
    best = max(ranks)
    chosen = [PORTS[ranks.index(best)]] if best[0] and ranks.count(best) == 1 else []
    return dict(counts=counts, spikes=spikes, sent=chosen)


def summary(rows):
    wins = Counter(k for r in rows for k in r["sent"])
    total = sum(wins.values())
    def cv(field):
        totals = [sum(t) for t in zip(*(r[field] for r in rows), strict=True)]
        return statistics.pstdev(totals)/statistics.mean(totals)
    return dict(wins=wins, types=len(wins), top5=sum(v for _, v in wins.most_common(5)),
                arrivals_cv=cv("counts"), spikes_cv=cv("spikes"), pauses=len(rows)-total,
                entropy=-sum((v/total)*math.log2(v/total) for v in wins.values()))


def run(root, out):
    os.umask(0o077)
    contacts = read(out/"summary.json")
    require(contacts["sha256"] == journal.fingerprint(out/"contacts.bin") and
            contacts["ports"] == list(PORTS), "contact table")
    train = root/"train"
    audit = read(train/"audit.json")
    meta = read(train/"meta.json")
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(train/"meta.json")
            and journal.fingerprint(train/"journal.jsonl") == meta["hashes"]["journal.jsonl"]
            and journal.fingerprint(root/"start.nvm") == meta["runs"][0]["before"], "original run")
    rows = lines(train/"journal.jsonl")[:192]
    results = [[], [], [], []]
    with TemporaryDirectory() as work:
        tmp = Path(work)
        build(root, out, tmp)
        binary = out/"passive"
        guard = budget(out, N, sizes(binary), 0)
        end = tmp/"end.nvm"
        with process(binary, N, root/"start.nvm", end, expected_tick=48) as (info, query), \
                (out/"observed.jsonl").open("x") as log:
            for i, row in enumerate(rows):
                require(row["arm"] == "free" and row["i"] == i, "sequence")
                journal.restore_frame(train, row["sensor"], tmp/"screen.ppm")
                net = query(tmp/"screen.ppm", row["executed"])
                bins = [b.pop("panels") for b in net["bins"]]
                require(exact(net, row["net"]), f"original network at {i}")
                for b, alt in zip(net["bins"], bins, strict=True):
                    require(len(alt) == 116 and alt[:29] == list(map(list, zip(b["motor_arrivals"], b["motor"]))),
                            f"passive control at {i}")
                for group in range(4):
                    results[group].append(panel(bins, group))
                require(results[0][-1]["sent"] == row["sent"], "external decoder")
                print(journal.compact(dict(i=i, panels=bins)), file=log)
        digest = journal.fingerprint(end)
        require(len(rows) == 192 and digest == meta["runs"][1]["after"], "uninterrupted endpoint")
        journal.store(out/"results.json", dict(contacts=contacts["sha256"], state=digest, peak=info["peak"],
                      guard=guard, binary=journal.fingerprint(binary), plan=journal.fingerprint(
                      Path(__file__).with_name("H107.md")), panels=[summary(r) for r in results]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("h105", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    run(args.h105.resolve(), args.out.resolve())
