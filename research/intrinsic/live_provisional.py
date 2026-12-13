"""H203. Couple the H201 contact rule to the H199 motor circuit during free action."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import time

import numpy as np
from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from .audit import require
from . import damped_feedback as control, feedback_study as lab, feedback_prepare as prep
from . import cue_build as cue, provisional_contact as learned, terminal_audit as k
from .damped_feedback import episode_run
from .feedback_desk import BLANK
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_audit import checked_lines
from .terminal_audit import N, read

MAGIC = "NV203P01"


def integrate(src):
    """Build from the sealed, damped program. Never rewrite a historical source."""
    src = change(src, "    weights: Vec<Vec<u8>>,", """    weights: Vec<Vec<u8>>,
    on: Vec<Vec<bool>>,""")
    src = change(src, "            weights: vec![vec![0; D]; P],", """            weights: vec![vec![0; D]; P],
            on: vec![vec![false; D]; P],""")
    src = change(src, "            && self.cells.len() == P", """            && self.cells.len() == P
            && self.on.len() == P
            && self.on.iter().zip(&self.weights).all(|(line, w)| {
                line.len() == D && line.iter().zip(w).all(|(&live, &weight)| {
                    weight == 1 || live == (weight >= 2)
                })
            })""")
    src = change(src, "        for i in 0..P {", """        let mut confirmed: Option<bool> = None;
        for i in 0..P {
            let on = &mut self.on[i];""")
    src = change(src, "w.iter().filter(|&&v| v > 0)", "on.iter().filter(|&&v| v)")
    src = change(src, "filter(|&&j| w[j] > 0)", "filter(|&&j| on[j])")
    start = src.index("                for (strength, &pre)")
    stop = src.index("            contacts += size;", start)
    src = change(src, src[start:stop], """                let prior = w.iter().any(|&v| v >= 2);
                if confirmed.replace(prior).is_some() {
                    return Err("multiple physical key copies".into());
                }
                for ((strength, live), &pre) in w.iter_mut().zip(on.iter_mut()).zip(x) {
                    if pre && *strength < 4 {
                        up += 1;
                        *strength += 1;
                    } else if !pre && *strength > 0 {
                        down += 1;
                        *strength -= 1;
                    }
                    let next = *strength >= 2 || (*strength == 1 && (!prior || *live));
                    if next && !*live {
                        formed += 1;
                        size += 1;
                    } else if *live && !next {
                        removed += 1;
                        size -= 1;
                    }
                    *live = next;
                }
            }
""")
    src = change(src, '"contacts":contacts', '"contacts":contacts, "confirmed":confirmed')
    return src + """
#[cfg(test)]
mod provisional_tests {
    use super::*;
    #[test]
    fn read_before_update_and_checkpoint_switch() -> Result<()> {
        let mut f = Field::new()?;
        f.last = vec![0; WIDTH * HEIGHT];
        let mut own = [false; P];
        own[11] = true;
        let mut a = [false; D];
        let mut b = a;
        a[1..9].fill(true);
        b[32..40].fill(true);
        let mut t = 10_000;
        for (stimulus, prior, expected) in [(a,false,a),(a,false,a),(b,true,a),(b,false,b)] {
            let (_, result) = f.integrate(&stimulus, &own, SimTime(t), true, true)?;
            assert_eq!(result["confirmed"], prior);
            assert_eq!(f.on[11], expected);
            assert_eq!(f.on[0], [false; D]);
            assert!(f.valid());
            f = serde_json::from_slice(&serde_json::to_vec(&f).unwrap()).unwrap();
            assert!(f.valid());
            t += 320_000;
        }
        let mask = f.on.clone();
        let weights = f.weights.clone();
        let (_, frozen) = f.integrate(&a, &own, SimTime(t), false, true)?;
        assert!(frozen["confirmed"].is_null());
        assert_eq!(mask, f.on);
        assert_eq!(weights, f.weights);
        f.on[0][0] = true;
        assert!(!f.valid());
        Ok(())
    }
}
"""


def source(root):
    prior = root.parent/"H199"
    original = control.verify(prior)
    files = cue.generate(root.parent/"H136", "damped")
    require(cue.hashes(files) == original["native"], "H199 source")
    files["hundred/reentry.rs"] = integrate(files["hundred/reentry.rs"])
    key = "hundred/checkpoint.rs"
    files[key] = change(files[key], 'b"NV135C01"', f'b"{MAGIC}"')
    sources = {p:journal.fingerprint(Path(__file__).with_name(p)) for p in
               ("H203.md","live_provisional.py","damped_feedback.py","provisional_contact.py",
                "contact_hysteresis.py","feedback_study.py","local_study.py")}
    record = dict(study="H203",iso=original["iso"],parent=original["parent"],dims=original["dims"],
                  setup=original["setup"],reference=journal.fingerprint(prior/"study.json"),
                  native=cue.hashes(files),sources=sources)
    return files,record


def verify(root):
    _,expected = source(root)
    study = read(root/"study.json")
    require(all(study[k]==v for k,v in expected.items()) and
            set(study["artifacts"])==set(prep.FILES) and
            all(journal.fingerprint(root/k)==v for k,v in study["artifacts"].items()) and
            study["artifacts"]["start.nvm"]==study["parent"]["sha256"] and
            all(sizes(root/k)==study["dims"] for k in prep.FILES[1:]),"H203 provenance")
    return study


def check(tmp,prior,program,rows):
    """Compare a real trajectory through the first historical mask disagreement."""
    first = prior/"start.nvm"
    tick = prep.build.START
    path = tmp/"screen.ppm"
    peak = 0

    def execute(binary,start,dest,a,b):
        nonlocal peak
        guard = budget(tmp,N,sizes(binary),peak)
        trace = []
        with process(binary,N,start,dest,expected_tick=tick+32*a) as (info,query):
            for r in rows[a:b]:
                journal.restore_frame(prior/"train",r["sensor"],path)
                trace.append(query(path,r["executed"]))
        require(info["peak"]<guard["reserve"],"peak")
        peak = max(peak,info["peak"])
        return trace

    model = learned.Provisional()
    gates = []
    first_mask = None
    for i,r in enumerate(rows):
        key = k.PORTS.index(r["executed"][0]) if r["executed"] else None
        gates.append(model.step(r["net"]["local"]["active"], key if program=="balanced" else None))
        if first_mask is None and np.any(model.on != (model.w > 0)):
            first_mask = i
    require((first_mask is not None)==(program=="balanced"), "positive and negative controls")
    cut = first_mask+1 if first_mask is not None else 9
    require(cut<len(rows), "must restart before final input")
    end,mid,resumed = [tmp/n for n in ("end","mid","resumed")]
    direct = execute(tmp/program,first,end,0,len(rows))
    split = execute(tmp/program,first,mid,0,cut)+execute(tmp/program,mid,resumed,cut,len(rows))
    digest = journal.fingerprint(end)
    require(digest==journal.fingerprint(resumed) and all(exact(a,b) for a,b in zip(direct,split,strict=True)),
            "restart or measurement")
    ref = tmp/"reference"
    reference = execute(prior/"coupled"/program,first,ref,0,len(rows))
    first_drive = None
    for i,(net,old,r) in enumerate(zip(direct,reference,rows,strict=True)):
        if program=="balanced":
            require(exact(old,r["net"]),"H199 source")
        local = net["local"]
        require(local["confirmed"] is gates[i] and all(local[s]==old["local"][s] for s in ("up","down","active"))
                and net["visual_trace"]==old["visual_trace"],"local update")
        if first_drive is None and local["drive"]!=old["local"]["drive"]:
            first_drive = i
        if first_drive is None:
            require(exact(dict(net,local=old["local"]),old),"unrelated change")
    require(prep.build.comparable(end)[1]==prep.build.comparable(ref)[1],"changed core")
    for p in (end,mid,resumed,ref):
        p.unlink()
    return dict(end=digest,first=first_mask,first_drive=first_drive,cut=cut,peak=peak)


def build(root):
    memory_limit(100_000_000)
    require(not (root/"study.json").exists() and not any((root/p).exists() for p in prep.FILES),"preserve study")
    files,study = source(root)
    prior = root.parent/"H199"
    meta = read(prior/"train/meta.json")
    require(meta["completed"] and read(prior/"train/audit-quick.json")["manifest_sha256"]==
            journal.fingerprint(prior/"train/meta.json"),"H199 training")
    rows = checked_lines(prior/"train/journal.jsonl",meta["hashes"]["journal.jsonl"],lambda i:136<=i<204)
    require(len(rows)==68 and rows[0]["executed"]==study["parent"]["last_action"],"reference")
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        cue.compile_models(tmp,files)
        study["checks"] = {p:check(tmp,prior,p,rows) for p in ("balanced","hold")}
        (root/"coupled").mkdir()
        for p in ("balanced","hold"):
            shutil.copy2(tmp/p,root/"coupled"/p)
    shutil.copyfile(prior/"start.nvm",root/"start.nvm")
    study["artifacts"] = {p:journal.fingerprint(root/p) for p in prep.FILES}
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",study["checks"],flush=True)


def run(guest,root,phase):
    test = phase=="tests"
    study = verify(root)
    folder = root/phase
    iso = (guest/"iso.sha256").read_text().split()[0]
    require(study["iso"]==iso and not folder.exists(),"guest or output")
    meta = dict(protocol="H203",role=phase,created=time.time(),runs=[],iso=iso,
                study=journal.fingerprint(root/"study.json"),setup=study["setup"],sources=study["sources"])
    peak = i = 0
    with bench.record(guest,folder,BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,group in lab.schedule(test):
            binary,old,before,previous,tick = lab.origin(root,arm,part,test,study,meta)
            save = f"{phase}/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/old)==before,"invalid origin")
            guard = budget(folder,N,sizes(root/binary),peak)
            entry = dict(arm=arm,part=part,first=i,previous=previous,tick=tick,old=old,
                         save=save,before=before,binary=binary,budget=guard)
            with process(root/binary,N,root/old,root/save,expected_tick=tick) as (info,query):
                sample = Resources(info["pid"])
                for trial,episode,task in group:
                    i,tick,previous = episode_run(device,take,tmp,folder,query,sample,log,
                                                       arm,test,i,tick,previous,trial,episode,task)
                    require(test or not previous,"last own action still pending")
                    print(arm,episode,task,tick,i,flush=True)
            require(info["peak"]<guard["reserve"],"unexpected memory usage")
            peak = max(peak,info["peak"])
            entry.update(after=journal.fingerprint(root/save),info=info,count=i-entry["first"],pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
    meta.update(completed=time.time(),hashes={f:journal.fingerprint(folder/f)
                for f in ("actions.jsonl","journal.jsonl","clock.jsonl","guest.mp4")})
    journal.store(folder/"meta.json",meta)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("build","train","tests"))
    cli.add_argument("--guest",type=Path)
    args = cli.parse_args()
    if args.phase=="build":
        build(args.archive.resolve())
    else:
        require(args.guest is not None,"guest")
        run(args.guest.resolve(),args.archive.resolve(),args.phase)
