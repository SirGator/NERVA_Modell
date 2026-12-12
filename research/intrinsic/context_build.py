"""H149. Extend the frozen H145 system with brightness contacts on the existing local cells."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import tail_build as old, dendrite
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_audit import checked_lines
from .long_build import PROGRAMS, compile_models, hashes
from .terminal_audit import N, read

START = old.START
MAGIC = "NV149D01"
SHAPE = (old.SHAPE[0], old.SHAPE[1]+dendrite.G*dendrite.K)


def generate(root):
    prev = root.parent/"H145"
    files = old.generate(prev, "slow")
    require(hashes(files) == read(prev/"study.json")["records"]["slow"]["sources"], "H145 sources")
    state = change(files["hundred/checkpoint.rs"], 'b"NV145S01"', f'b"{MAGIC}"')
    state = change(state, "!head.tail.is_empty()", "!head.tail.is_empty() || head.dendrite.is_some()")
    files["hundred/checkpoint.rs"] = change(state, "head.tick <= 24624 || head.tail.len() != super::P",
        """head.tick <= 24624 || head.tail.len() != super::P
        || !(head.tick-24624).is_multiple_of(super::STEPS)
        || !head.dendrite.as_ref().is_some_and(|d| d.valid((head.tick-24624)/super::STEPS))""")
    files["hundred/dendrite.rs"] = (Path(__file__).parents[1]/"examples/hundred/dendrite.rs").read_text()
    files["hundred/reentry.rs"] += """
impl Field {
    pub fn excitation(&self, x: &[bool; D]) -> [i64; P] {
        std::array::from_fn(|p| self.weights[p].iter().zip(x)
            .map(|(&w,&on)| i64::from(w > 0 && on)).sum())
    }
}
"""
    # Both use the old hold binary as their sole source. Only dendrites adapt.
    for stem in PROGRAMS:
        code = change(files["hold.rs"], "mod reentry;", f"""mod reentry;
#[path = "hundred/dendrite.rs"]
mod dendrite;
const OBSERVE: bool = {str(stem == "balanced").lower()};""")
        code = change(code, "    tail: Vec<u32>,", """    tail: Vec<u32>,
    #[serde(default)]
    dendrite: Option<dendrite::Memory>,""")
        code = change(code, "        if h.tail.is_empty() {", """        if h.dendrite.is_none() {
            h.dendrite = Some(dendrite::Memory::new());
        }
        if h.tail.is_empty() {""")
        code = change(code, "        let patterns = local.sample(&frame)?;", """        let patterns = local.sample(&frame)?;
        let (decay, dendritic) = self.h.dendrite.as_mut().unwrap()
            .sample(&self.h.prev_gray, local.excitation(&patterns), OBSERVE)?;""")
        code = change(code, "active * 63 / 64", "active * decay[p] / 64")
        files[stem+".rs"] = change(code,'reentry::CONTACTS,"visual_trace":',
                                   'reentry::CONTACTS+dendrite::CONTACTS,"dendritic":dendritic,"visual_trace":')
    return files


def origin(root):
    prev = root.parent/"H145"
    prior = old.verify(prev)
    record = read(prev/"tests/audit.json")
    require(record["replayed"] and record["manifest_sha256"] == journal.fingerprint(prev/"tests/meta.json"),
            "source study")
    return prev, prior, record["manifest_sha256"]


def check(tmp, src, rows, name):
    def execute(start, save, first, last):
        limit = budget(tmp, N, sizes(tmp/name), 0)
        trace = []
        path = tmp/"screen.ppm"
        with process(tmp/name, N, start, save, expected_tick=START+32*first) as (info, query):
            for r in rows[first:last]:
                journal.restore_frame(src/"tests", r["sensor"], path)
                trace.append(query(path, r["executed"]))
        require(info["peak"] < limit["reserve"], "resources")
        return trace

    mid, end, restart = (tmp/(name+"-"+k) for k in ("mid", "end", "restart"))
    direct = execute(src/"start.nvm", end, 0, 4)
    split = execute(src/"start.nvm", mid, 0, 2)+execute(mid, restart, 2, 4)
    require(all(exact(x,y) for x,y in zip(direct, split, strict=True))
            and journal.fingerprint(end) == journal.fingerprint(restart), "restart")
    d = dendrite.Dendrites()
    model, _, _ = dendrite.local_check.history(src/"start.nvm", START)
    for result, r in zip(direct, rows, strict=True):
        x,_ = dendrite.receptors(dendrite.sensor(src/"tests", r))
        z = (model.w[:,r["net"]["local"]["active"]] > 0).sum(axis=1)
        require(result.pop("dendritic") == d.advance(x,z,name == "balanced"), "local current")
        require(result["synapses"] == SHAPE[1], "contact count")
        result["synapses"] = old.SHAPE[1]
        if name == "hold":
            require(exact(result,r["net"]), "neutral path")
        else:
            old.compare(result,r["net"])
    print("verified", name, journal.fingerprint(end), flush=True)
    return journal.fingerprint(end)


def build(root):
    memory_limit(100_000_000)
    require(not (root/"study.json").exists(), "preserve study")
    src, prior, digest = origin(root)
    rows = checked_lines(src/"tests/journal.jsonl", read(src/"tests/meta.json")["hashes"]["journal.jsonl"],
                         keep=lambda i: i//6 == 22 and i%6 < 4)
    require(len(rows) == 4 and rows[0]["cue"] == ["w"], "reference trial")
    files = generate(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        compile_models(tmp,files)
        restarts = {k:check(tmp,src,rows,k) for k in PROGRAMS}
        for name in PROGRAMS:
            require(not (root/name).exists(), "preserve executable")
            shutil.copy2(tmp/name,root/name)
    shutil.copyfile(src/"start.nvm",root/"start.nvm")
    journal.store(root/"study.json",dict(study="H149", parent=prior["parent"], reference=digest,
                  artifacts={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm")},
                  restarts=restarts, sources=hashes(files), dims=sizes(root/"hold"),
                  builder=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H149.md"))))
    verify(root)


def verify(root):
    _, prior, digest = origin(root)
    data = read(root/"study.json")
    require(data["study"] == "H149" and data["parent"] == prior["parent"] and data["reference"] == digest
            and data["artifacts"]["start.nvm"] == prior["parent"]["sha256"]
            and data["plan"] == journal.fingerprint(Path(__file__).with_name("H149.md"))
            and data["builder"] == journal.fingerprint(Path(__file__))
            and set(data["artifacts"]) == {"start.nvm",*PROGRAMS}
            and all(journal.fingerprint(root/k) == v for k,v in data["artifacts"].items())
            and data["sources"] == hashes(generate(root)), "H149 source or archive")
    return data


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    build(cli.parse_args().archive.resolve())
