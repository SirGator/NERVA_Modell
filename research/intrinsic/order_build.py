"""H156. Preserve the H149 model and replace only the 4096 context inputs."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import context_build as prior, dendrite, ordered_fields
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_audit import checked_lines
from .long_build import PROGRAMS, compile_models, hashes
from .terminal_audit import N, read

START,SHAPE = prior.START,prior.SHAPE
MAGIC = "NV156P01"


def generate(root):
    base = root.parent/"H149"
    study = prior.verify(base)
    files = prior.generate(base)
    require(hashes(files)==study["sources"],"reference code")
    file = "hundred/checkpoint.rs"
    files[file] = change(files[file],f'b"{prior.MAGIC}"',f'b"{MAGIC}"')
    src = "hundred/ordered.rs"
    files[src] = (Path(__file__).parents[1]/"examples"/src).read_text()
    files["hundred/reentry.rs"] += """
impl Field {
    pub fn pairs(&self) -> Result<Vec<f32>> {
        super::ordered::sample(&self.last)
    }
}
"""
    for program in PROGRAMS:
        file = program+".rs"
        code = change(files[file],"mod dendrite;",'''mod dendrite;
#[path = "hundred/ordered.rs"]
mod ordered;''')
        files[file] = change(code,".sample(&self.h.prev_gray, local.excitation(&patterns), OBSERVE)?;",
                             ".sample(&local.pairs()?, local.excitation(&patterns), OBSERVE)?;")
    return files


def check(tmp,src,rows,name):
    def execute(start,save,first,last):
        guard = budget(tmp,N,sizes(tmp/name),0)
        trace = []
        path = tmp/"screen.ppm"
        with process(tmp/name,N,start,save,expected_tick=START+32*first) as (info,query):
            for r in rows[first:last]:
                journal.restore_frame(src/"tests",r["sensor"],path)
                trace.append(query(path,r["executed"]))
        require(info["peak"]<guard["reserve"],"resources")
        return trace

    mid,end,restart = (tmp/(name+"-"+k) for k in ("mid","end","restart"))
    direct = execute(src/"start.nvm",end,0,4)
    split = execute(src/"start.nvm",mid,0,2)+execute(mid,restart,2,4)
    require(all(exact(x,y) for x,y in zip(direct,split,strict=True))
            and journal.fingerprint(end)==journal.fingerprint(restart),"restart")
    d = dendrite.Dendrites()
    model,_,_ = dendrite.local_check.history(src/"start.nvm",START)
    for result,r in zip(direct,rows,strict=True):
        grid = dendrite.sensor(src/"tests",r).sum(2)
        x = ordered_fields.encode(ordered_fields.counts(grid))
        z = (model.w[:,r["net"]["local"]["active"]]>0).sum(axis=1)
        require(result.pop("dendritic")==d.advance(x,z,name=="balanced"),"local memory")
        require(result["synapses"]==SHAPE[1],"contact count")
        result["synapses"] = prior.old.SHAPE[1]
        if name=="hold":
            require(exact(result,r["net"]),"neutral path")
        else:
            prior.old.compare(result,r["net"])
    print("verified",name,journal.fingerprint(end),flush=True)
    return journal.fingerprint(end)


def build(root):
    memory_limit(100_000_000)
    require(not (root/"study.json").exists(), "preserve study")
    src,parent,digest = prior.origin(root)
    rows = checked_lines(src/"tests/journal.jsonl",read(src/"tests/meta.json")["hashes"]["journal.jsonl"],
                         keep=lambda i:i//6==22 and i%6<4)
    require(len(rows)==4 and rows[0]["cue"]==["w"],"reference trial")
    files = generate(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        compile_models(tmp,files)
        restarts = {k:check(tmp,src,rows,k) for k in PROGRAMS}
        for name in PROGRAMS:
            require(not (root/name).exists(),"preserve executable")
            shutil.copy2(tmp/name,root/name)
    shutil.copyfile(src/"start.nvm",root/"start.nvm")
    journal.store(root/"study.json",dict(study="H156",parent=parent["parent"],reference=digest,
                  artifacts={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm")},
                  restarts=restarts,sources=hashes(files),dims=sizes(root/"hold"),
                  builder=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H156.md"))))
    verify(root)


def verify(root):
    _,parent,digest = prior.origin(root)
    data = read(root/"study.json")
    require(data["study"]=="H156" and data["parent"]==parent["parent"] and data["reference"]==digest
            and data["artifacts"]["start.nvm"]==parent["parent"]["sha256"]
            and data["plan"]==journal.fingerprint(Path(__file__).with_name("H156.md"))
            and data["builder"]==journal.fingerprint(Path(__file__))
            and set(data["artifacts"])=={"start.nvm",*PROGRAMS}
            and all(journal.fingerprint(root/k)==v for k,v in data["artifacts"].items())
            and data["sources"]==hashes(generate(root)),"H156 source or archive")
    return data


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
