"""H254. Extend the H248 visual readout, preserving the checkpoint and motor pathway."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import role_build as old, indent_study as prior
from .hundred import budget, sizes
from .hundred_controls import change, memory_limit
from .long_build import hashes

GAP,RADIUS=128,64
FIELD=old.old.old.lib.lib.FIELD
BOOT=old.old.old.build
SHA=journal.fingerprint

# A group is determined by receptor positions alone, before looking at the current image.
HELPERS=r"""
const MIN_EMPTY: usize = 128;
const SEARCH: isize = 64;

fn separate_sites(mut sites: Vec<usize>, groups: &mut Vec<Vec<usize>>) {
    if sites.is_empty() { return; }
    for axis in [|i: &usize| *i / WIDTH, |i: &usize| *i % WIDTH] {
        sites.sort_unstable_by_key(axis);
        let mut start = 0;
        for i in 1..sites.len() {
            if axis(&sites[i]) - axis(&sites[i-1]) > MIN_EMPTY {
                separate_sites(sites[start..i].to_vec(), groups);
                start = i;
            }
        }
        if start != 0 {
            separate_sites(sites[start..].to_vec(), groups);
            return;
        }
    }
    groups.push(sites);
}

fn positions(plane: &[u64]) -> Vec<Vec<usize>> {
    let mut groups = Vec::new();
    let mut sites = Vec::new();
    for (i,&word) in plane.iter().enumerate() {
        let mut bits = word;
        while bits != 0 {
            sites.push(i*64 + bits.trailing_zeros() as usize);
            bits &= bits-1;
        }
    }
    separate_sites(sites,&mut groups);
    groups
}

fn bit(words: &[u64], i: usize) -> bool {
    words[i/64] & (1u64 << (i%64)) != 0
}

fn offsets(sites: &[usize], expected: &[u64], observed: &[u64], len: usize) -> Vec<isize> {
    (-SEARCH..=SEARCH).filter(|&d| sites.iter().all(|&i| {
        let x = (i%WIDTH) as isize + d;
        if x < 0 || x >= WIDTH as isize { return false; }
        let j = (i as isize + d) as usize;
        j < len && bit(expected,i) == bit(observed,j)
    })).collect()
}

#[cfg(test)]
mod displacement_tests {
    use super::*;
    #[test]
    fn exact_gap_and_no_overlap() {
        let mut groups = Vec::new();
        separate_sites(vec![260,2,130,WIDTH*129+2],&mut groups);
        assert_eq!(groups,vec![vec![2,130],vec![260],vec![WIDTH*129+2]]);
        assert!(positions(&[0,0]).is_empty());
    }
    #[test]
    fn reject_row_wrap_and_keep_both_limits() {
        let mut before = vec![0;WIDTH/32];
        let mut after = before.clone();
        let indices = [64, WIDTH+128, WIDTH+256];
        for i in indices { before[i/64] |= 1; }
        for i in [0,128, WIDTH+63, WIDTH+321, WIDTH-1] {
            after[i/64] |= 1 << (i%64);
        }
        assert_eq!(offsets(&[64],&before,&after,WIDTH*2), vec![-64,64]);
        for i in [WIDTH+128, WIDTH+256] {
            before[i/64] |= 1;
            assert!(offsets(&[i],&before,&after,WIDTH*2).is_empty());
        }
        before[WIDTH/64 + 1] |= 1;
        assert_eq!(offsets(&[WIDTH+64],&before,&after,WIDTH*2),vec![-1]);
        before[WIDTH/64] |= 1;
        assert!(!offsets(&[WIDTH],&before,&after,WIDTH*2).contains(&-1));
        assert!(!offsets(&[64],&before,&after,128).contains(&64));
    }
    #[test]
    fn one_displacement_for_the_whole_group() {
        let expected = [0b101u64];
        let actual = [0b10001u64];
        assert!(!offsets(&[0],&expected,&actual,5).is_empty());
        assert!(!offsets(&[2],&expected,&actual,5).is_empty());
        assert!(offsets(&[0,2],&expected,&actual,5).is_empty());
        assert!(offsets(&[0,1],&expected,&[3],2).is_empty());
    }
}
"""

RECALL=r"""
        let groups = positions(&self.varying);
        let mut matches = Vec::new();
        let mut expected = self.base.clone();
        let mut output = [false; P+1];
        if !groups.is_empty() {
            for (index,unit) in self.units.iter().enumerate() {
                expected.copy_from_slice(&self.base);
                for &j in &unit.different {
                    expected[j as usize/64] ^= 1u64 << (j%64);
                }
                let mut aligned = Vec::new();
                for sites in &groups {
                    let allowed = offsets(sites,&expected,&image,gray.len());
                    if allowed.is_empty() { break; }
                    aligned.push(allowed);
                }
                if aligned.len() == groups.len() {
                    matches.push(json!({"unit":index,"offsets":aligned}));
                    for (o,&w) in output.iter_mut().zip(&unit.weights) { *o |= w == 2; }
                }
            }
        }
        let hits = matches.len();
        let displacement = json!({"gap":MIN_EMPTY,"radius":SEARCH,
            "groups":groups.iter().map(Vec::len).collect::<Vec<_>>(),"matches":matches});
"""


def sources():
    return dict(prior.sources(),**{f:SHA(Path(__file__).with_name(f)) for f in ("shift_build.py","H254.md")})


def source(root):
    files,base=old.source(root.parent/"H248")
    trained=prior.verify(root.parent/"H252")
    require(base["native"]==old.k.read(root.parent/"H248/native.json")["native"] and
            base["nerva"]==trained["nerva"] and base["dims"]==trained["dims"] and
            trained["parent"]["tick"]==prior.START and
            trained["parent"]["sha256"]==SHA(root.parent/"H248/course.nvm"),"H248 provenance")
    start=old.BINDING.index("        let active = self.contrast(&image,true);")
    end=old.BINDING.index("        let mut changes = 0;",start)
    field=change(files[FIELD],old.BINDING[start:end],RECALL)
    files[FIELD]=change(field,'"hits":hits,','"hits":hits,"displacement":displacement,')+HELPERS
    # Keep the existing binding record directly comparable with H252.
    src=files["successor.rs"]
    src=change(src,"        let mut binding = Value::Null;","""        let mut binding = Value::Null;
        let mut displacement = Value::Null;""")
    src=change(src,"                binding = event;","""                binding = event;
                displacement = binding.as_object_mut().unwrap().remove("displacement").unwrap();""")
    files["successor.rs"]=change(src,'"binding":binding,','"binding":binding,"displacement":displacement,')
    meta=dict(study="H254",native=hashes(files),sources=sources(),gap=GAP,radius=RADIUS,
              reference=SHA(root.parent/"H252/study.json"),library=base["library"],
              **{f:trained[f] for f in ("iso","dims","nerva","parent","course")})
    return files,meta


def verify(root):
    v=old.k.read(root/"study.json")
    _,base=source(root)
    require(v==dict(base,artifacts={p:SHA(root/p) for p in ("joined","course.nvm")})
            and v["artifacts"]["course.nvm"]==v["parent"]["sha256"],"shift build")
    return v


def build(root):
    require(not any((root/p).exists() for p in ("joined","course.nvm","study.json")),"existing build")
    files,base=source(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp=Path(work)
        budget(root,old.k.N,base["dims"],0)
        BOOT.compile_all(tmp,files)
        shutil.copy2(tmp/"successor",root/"joined")
        require(sizes(root/"joined")==base["dims"],"changed kernel")
    shutil.copyfile(root.parent/"H248/course.nvm",root/"course.nvm")
    base["artifacts"]={p:SHA(root/p) for p in ("joined","course.nvm")}
    require(base["artifacts"]["course.nvm"]==base["parent"]["sha256"],"wrong lesson")
    journal.store(root/"study.json",base)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    build(cli.parse_args().archive.resolve())
