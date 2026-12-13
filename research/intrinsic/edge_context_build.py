"""H260. Change grouping and horizontal support of the existing frozen optical readout."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import shift_build as base

GAP,CONTEXT=32,2
SHA,change=base.SHA,base.change
ARMS={"joined":"successor","bare":"disconnected"}

SUPPORT=r"""
fn support(sites: &[usize], len: usize, margin: usize) -> Vec<usize> {
    let mut expanded = Vec::new();
    for &i in sites {
        let start = i - i%WIDTH;
        let left = i.saturating_sub(margin).max(start);
        let end = (i+margin+1).min(start+WIDTH).min(len);
        expanded.extend(left..end);
    }
    expanded.sort_unstable();
    expanded.dedup();
    expanded
}

#[cfg(test)]
mod support_tests {
    use super::*;
    #[test]
    fn edges_duplicates_and_short_rows() {
        assert_eq!(support(&[0,1,1],WIDTH,2),vec![0,1,2,3]);
        assert_eq!(support(&[WIDTH-1],WIDTH+8,2),vec![WIDTH-3,WIDTH-2,WIDTH-1]);
        assert_eq!(support(&[WIDTH],WIDTH+2,2),vec![WIDTH,WIDTH+1]);
        assert_eq!(support(&[0,7],8,0),vec![0,7]);
        assert!(support(&[],8,2).is_empty());
    }
    #[test]
    fn same_shift_for_neighbors_and_center() {
        let expected = [0b00100u64];
        let image = [0b1010000u64];
        assert_eq!(offsets(&[2],&expected,&image,7),vec![2,4]);
        assert!(offsets(&support(&[2],7,2),&expected,&image,7).is_empty());
        assert_eq!(offsets(&support(&[2],7,2),&expected,&[16],7),vec![2]);
    }
}
"""


def source(root):
    parent=root.parent/"H254"
    files,old=base.source(parent)
    archive=base.old.k.read(parent/"study.json")
    require(archive==dict(old,artifacts={p:SHA(parent/p) for p in ("joined","course.nvm")})
            and archive["artifacts"]["course.nvm"]==old["parent"]["sha256"],"invalid H254 build")
    field=change(files[base.FIELD],"const MIN_EMPTY: usize = 128;",f"const MIN_EMPTY: usize = {GAP};")
    # Keep the spacing test at the actual split boundary in both binaries.
    field=change(field,"vec![260,2,130,WIDTH*129+2]","vec![68,2,34,WIDTH*33+2]")
    field=change(field,"vec![vec![2,130],vec![260],vec![WIDTH*129+2]]",
                        "vec![vec![2,34],vec![68],vec![WIDTH*33+2]]")
    here="        let groups = positions(&self.varying);"
    field=change(field,here,here+"""
        let expanded: Vec<_> = groups.iter().map(|g|
            support(g,gray.len(),crate::HORIZONTAL_CONTEXT)).collect();""")
    field=change(field,"for sites in &groups {","for sites in &expanded {")
    field=change(field,'"groups":groups.iter()', '''"context":crate::HORIZONTAL_CONTEXT,
            "expanded":expanded.iter().map(Vec::len).collect::<Vec<_>>(),
            "groups":groups.iter()''')
    # A constant but altered neighbor must now block the old two-pixel probe.
    field=change(field,"let (f, q, _) = probe.step(&[71,71],&[],false,false,true);","""
            let (changed, _, _) = probe.step(&[71,71],&[],false,false,true);
            assert_eq!(changed[7], n==2 && crate::HORIZONTAL_CONTEXT==0);
            let (f, q, _) = probe.step(&[71,72],&[],false,false,true);""")
    # At width zero, column one can also supply the quiet template.
    field=change(field,"            assert!(!q);\n            assert_eq!(probe.step(",
                       """            assert_eq!(q, n==2 && crate::HORIZONTAL_CONTEXT==0);
            assert_eq!(probe.step(""")
    field=change(field,"probe.step(&[72,71]","probe.step(&[72,72]")
    files[base.FIELD]=field+SUPPORT
    # Both arms use the connected observer. Only the support differs.
    connected=files["successor.rs"]
    for target in base.BOOT.PROGRAMS:
        margin=CONTEXT if target==ARMS["joined"] else 0
        src=connected if target in ARMS.values() else files[target+".rs"]
        files[target+".rs"]=src+f"\nconst HORIZONTAL_CONTEXT: usize = {margin};\n"
    pins={p:SHA(Path(__file__).with_name(p)) for p in ("H260.md","edge_context_build.py")}
    meta=dict(old,study="H260",sources=dict(old["sources"],**pins),native=base.hashes(files),
              gap=GAP,context=CONTEXT,reference=SHA(parent/"study.json"))
    return files,meta


def verify(root):
    _,meta=source(root)
    record=base.old.k.read(root/"study.json")
    require(record==dict(meta,artifacts={p:SHA(root/p) for p in (*ARMS,"course.nvm")})
            and record["artifacts"]["course.nvm"]==meta["parent"]["sha256"],"context build")
    return record


def build(root):
    require(not any((root/p).exists() for p in (*ARMS,"study.json","course.nvm")),"existing build")
    files,meta=source(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp=Path(work)
        base.budget(root,base.old.k.N,meta["dims"],0)
        base.BOOT.compile_all(tmp,files)
        subprocess.run(["cargo","test","--offline","--release","--locked","-j2",
                        "--example",ARMS["bare"]],cwd=tmp,check=True)
        for arm,target in ARMS.items():
            shutil.copy2(tmp/target,root/arm)
            require(base.sizes(root/arm)==meta["dims"],"changed kernel")
    shutil.copyfile(root.parent/"H248/course.nvm",root/"course.nvm")
    meta["artifacts"]={p:SHA(root/p) for p in (*ARMS,"course.nvm")}
    require(meta["artifacts"]["course.nvm"]==meta["parent"]["sha256"],"changed checkpoint")
    journal.store(root/"study.json",meta)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    base.memory_limit(100_000_000)
    build(cli.parse_args().archive.resolve())
