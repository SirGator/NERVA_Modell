"""H183. Replay identical passive lessons from H135 with two local input rules."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from . import hundred, long_build, order_build, order_replay, panel_build, panel_memory
from . import passive_network, passive_motor, repeat_lesson, tail_motor, terminal_audit as k
from .audit import require
from .hundred_controls import change
from .learning_lag import coefficient
from .letter_optics import sensor
from .local_check import history
from .local_pattern import patterns
from .long_audit import checked_lines

LESSONS = (("H156","matched",96), ("H171","varied",96), ("H176","A",48), ("H176","AA",48))
PROGRAM = {"AA":"balanced", "MM":"majority"}
END = order_build.START + 32*sum(c for _,_,c in LESSONS)


def generate(directory):
    generated = panel_build.generate(directory)
    source = k.read(directory/"H176/build.json")
    require(source["sources"] == {p:long_build.hashes(files) for p,files in generated.items()},
            "original sources")
    files = generated["linear"]
    key = "hundred/reentry.rs"
    # This method feeds only the local statistics, not the existing pattern spikes.
    for main in ("balanced.rs", "hold.rs"):
        require(files[main].count(".excitation(") == 1 and
                ".sample(&previous_pairs, local.excitation(&patterns), OBSERVE)?" in files[main],
                "unexpected reader")
    files[key] = change(files[key], """        std::array::from_fn(|p| self.weights[p].iter().zip(x)
            .map(|(&w,&on)| i64::from(w > 0 && on)).sum())""",
                        """        let active = x.iter().filter(|&&on| on).count();
        std::array::from_fn(|p| {
            let hits = self.weights[p].iter().zip(x)
                .filter(|&(&w, &on)| w > 0 && on).count();
            i64::from(2 * hits > active)
        })""")
    return files


def inputs(directory):
    tick = order_build.START
    for name, arm, count in LESSONS:
        folder = directory/name/"train"
        meta = k.read(folder/"meta.json")
        audit = k.read(folder/"audit.json")
        require(meta["protocol"] == audit["protocol"] == name and meta["role"] == "train"
                and meta["completed"] and audit["replayed"]
                and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
                and meta["study"] == journal.fingerprint(folder.parent/"study.json"), "lesson identity")
        run, = (r for r in meta["runs"] if r["arm"] == arm)
        require(run["tick"] == tick and run["count"] == count and not run["pending"]
                and journal.fingerprint(folder.parent/run["old"]) == run["before"]
                and journal.fingerprint(folder.parent/run["save"]) == run["after"], "lesson clock")
        rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"],
                             lambda i:run["first"] <= i < run["first"]+count)
        require(len(rows) == count and all(r["arm"] == arm and r["role"] == "observe" and not r["sent"]
                and r["executed"] == (["k"] if tick == order_build.START and i == 0 else [])
                for i,r in enumerate(rows)), "passive viewing only")
        yield folder, run, rows
        tick += 32*count


def same_upstream(a, b):
    # The only changed observation outside the existing motor exclusions is z.
    def strip(v):
        return dict(passive_network.upstream(v), dendritic=None)
    return strip(a) == strip(b)


def local_z(model, active, arm):
    require(arm in PROGRAM, "unknown rule")
    w = model.w[:,active]
    hits = (w > 0).sum(axis=1, dtype=np.int64)
    if arm == "AA":
        return hits
    # Compare against active non-conducting inputs independently of the Rust expression.
    return (hits > (w <= 0).sum(axis=1)).astype(np.int64)


def course(root, arm, tmp):
    directory = root.parent
    binary, start = root/PROGRAM[arm], directory/"H156/start.nvm"
    save = root/(arm+".nvm")
    guard = hundred.budget(root,k.N,hundred.sizes(binary),0)
    d = order_replay.memory(start)
    require(d.n == 0, "nonempty context")
    model,last,_ = history(start,order_build.START)
    state = tail_motor.header(start,journal.fingerprint(start))
    exe = tail_motor.verified(directory/"setup-H144")
    x = repeat_lesson.image(last)
    parts, trace = [], []
    path = tmp/"sensor.ppm"
    with hundred.process(binary,k.N,start,save,expected_tick=order_build.START) as (info,query):
        for folder, run, rows in inputs(directory):
            require(run["tick"] == state["tick"] and (d.n or journal.fingerprint(start) == run["before"]),
                    "clock or initial checkpoint")
            used = np.zeros_like(model.w,dtype=bool)
            contributing = np.zeros_like(d.sxz,dtype=bool)
            proposals = events = 0
            for r in rows:
                journal.restore_frame(folder,r["sensor"],path)
                net = query(path,r["executed"])
                require(same_upstream(net,r["net"]), "upstream trajectory")
                now = sensor(folder,r).sum(2,dtype=np.int16)
                active = patterns(last,now)
                require(active == net["local"]["active"], "change pattern")
                used[:,active] |= model.w[:,active] > 0
                z = local_z(model,active,arm)
                contributing |= (coefficient(d) != 0) & (d.n*x != d.sx)
                events += int(z.sum())
                observed = panel_memory.advance(d,x,z,True)
                require(observed == net["dendritic"], "independent local update")
                state,key,_ = passive_motor.step(state,exe,dict(net=net,executed=r["executed"]),
                                                observed["current"],True)
                proposals += int(key is not None)
                trace.append(dict(index=r["i"],sensor=r["sensor"],executed=r["executed"],net=net))
                x,last = repeat_lesson.image(now),now
            parts.append(dict(archive=folder.parent.name,arm=run["arm"],manifest=journal.fingerprint(folder/"meta.json"),
                              n=d.n,proposals=proposals,used=int(used.sum()),contributing=int(contributing.sum()),
                              nonzero=int(np.count_nonzero(coefficient(d))),excitation=events))
            print(arm,parts[-1],flush=True)
    after = journal.fingerprint(save)
    saved,grid,_ = history(save,END)
    require(state["tick"] == END and d.n == panel_memory.LIMIT and
            repeat_lesson.same(d,order_replay.memory(save)) and
            tail_motor.m.same_state(state,tail_motor.header(save,after)) and
            np.array_equal(grid,last) and np.array_equal(saved.w,model.w) and
            0 < info["peak"] < guard["reserve"], "learned or motor endpoint")
    ref = directory/"H176/train/states/AA-0.nvm"
    require(passive_network.unchanged(save) == passive_network.unchanged(ref)
            and (arm != "AA" or after == journal.fingerprint(ref)), "core or AA mismatch")
    log = root/(arm+".json.gz")
    journal.store(log,trace)
    return dict(after=after,trace=journal.fingerprint(log),parts=parts,peak=info["peak"],
                reserve=guard["reserve"],bytes=info["bytes"])


def build(root):
    require(not any((root/key).exists() for key in ("training.json","signed",*PROGRAM.values(),
            *(a+s for a in PROGRAM for s in (".nvm",".json.gz")))), "use a fresh training directory")
    directory = root.parent
    files = generate(directory)
    reference = directory/"H176"
    original = k.read(reference/"study.json")
    with TemporaryDirectory(dir=directory) as work:
        tmp = Path(work)
        long_build.compile_models(tmp,files)
        for key in ("balanced","signed"):
            require(journal.fingerprint(reference/key) == original["artifacts"][key], "H176 binaries")
            shutil.copy2(reference/key,root/key)
        shutil.copy2(tmp/"balanced",root/"majority")
        artifacts = {p:journal.fingerprint(root/p) for p in (*PROGRAM.values(),"signed")}
        require(all(hundred.sizes(root/p) == original["dims"] for p in artifacts), "network size")
        results = {a:course(root,a,tmp) for a in PROGRAM}
    journal.store(root/"training.json", dict(protocol="H183",artifacts=artifacts,results=results,
            reference=journal.fingerprint(reference/"study.json"),files=long_build.hashes(files),
            start=journal.fingerprint(directory/"H156/start.nvm"),end=END,source=journal.fingerprint(Path(__file__)),
            plan=journal.fingerprint(Path(__file__).with_name("H183.md"))))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
