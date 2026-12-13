"""H272. Run a frozen EFR1b sheet on each incoming raster before the existing motor relay."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from observatory import journal
from .audit import require
from . import margin_build as base, retinal_bridge as bridge
from .hundred import budget, sizes
from .hundred_controls import change, memory_limit
from .long_build import hashes

SHA=journal.fingerprint
PROGRAMS=dict(zip(bridge.MODES,("successor","teach","disconnected"),strict=True))
BOOT=base.old.base.BOOT
SHEET=Path(__file__).parents[1]/"examples/retinal_regions.rs"

EXTENSION=r"""
#[derive(Deserialize)]
struct Learned {
    sites: Vec<usize>,
    sources: Vec<Row>,
    levels: Vec<[u8;K]>,
    patterns: Vec<Vec<usize>>,
    links: Vec<Vec<Vec<usize>>>,
    cuts: Vec<Vec<u8>>,
}

pub(super) fn observe(gray: &[u8], sites: &[Vec<usize>], offsets: &[Vec<Vec<isize>>])
    -> (Vec<usize>,serde_json::Value)
{
    static DATA: std::sync::OnceLock<(Learned,Tissue)>=std::sync::OnceLock::new();
    let (data,t)=DATA.get_or_init(||{
        let d:Learned=serde_json::from_str(include_str!("retina.json")).unwrap();
        let mut t=Tissue::new(1024,71,b'B');
        assert_eq!(d.sites.len(),PIXELS);
        assert_eq!(d.sources.len(),t.cells.len());
        assert_eq!(d.levels.len(),t.cells.len());
        t.source.clone_from(&d.sources);
        for (row,counts) in t.contacts.iter_mut().zip(&d.levels) {
            for (edge,&level) in row.iter_mut().zip(counts) {
                for _ in 0..level {assert!(edge.update(true,true));}
            }
        }
        t.seen=192;
        (d,t)
    });
    let pixels: Vec<_>=data.sites.iter().map(|&j|u8::from(gray[j]<=71)).collect();
    let [_,_,out]=t.response(&mut t.cells.clone(),&pixels,&data.cuts[crate::CUT]);
    let mut groups=Vec::new();
    let mut winners=Vec::new();
    assert_eq!(data.links.len(),sites.len());
    for (g,links) in data.links.iter().enumerate() {
        let available=offsets.iter().any(|row| !row[g].is_empty());
        let active:Vec<usize>=links.iter().map(|bank|bank.iter().map(|&i|out[i] as usize).sum()).collect();
        let mut strong=active.iter().zip(links).enumerate()
            .filter(|(_,(v,bank))|!bank.is_empty() && 4*(**v)>=3*bank.len())
            .map(|(index,_)|index);
        let winner=strong.next().filter(|_|!available && strong.next().is_none());
        winners.push(winner);
        groups.push(json!({"active":active,"available":available,"winner":winner}));
    }
    let mut accepted=Vec::new();
    for (index,row) in offsets.iter().enumerate() {
        let mut missing=row.iter().enumerate().filter(|(_,v)|v.is_empty()).map(|(g,_)|g);
        let ok=match missing.next() {
            None=>true,
            Some(g)=>missing.next().is_none() && winners[g]==Some(data.patterns[g][index]),
        };
        if ok {accepted.push(index);}
    }
    let fired:Vec<_>=out.iter().enumerate().filter(|(_,v)|**v!=0).map(|(i,_)|i).collect();
    (accepted,json!({"groups":groups,"fired":fired,"cut":crate::CUT}))
}
"""

LOOKUP=r"""
        let mut all = Vec::new();
        for unit in &self.units {
            expected.copy_from_slice(&self.base);
            for &j in &unit.different {
                expected[j as usize/64] ^= 1u64 << (j%64);
            }
            all.push(expanded.iter().map(|sites|offsets(sites,&expected,&image,gray.len()))
                .collect::<Vec<_>>());
        }
        let (accepted, supplemental) = if gray.len()==WIDTH*HEIGHT && !groups.is_empty() {
            regional::observe(gray,&expanded,&all)
        } else {
            // The original unit tests use tiny images without a retinal projection.
            (all.iter().enumerate().filter(|(_,r)| !r.is_empty() && r.iter().all(|v|!v.is_empty()))
                .map(|(i,_)|i).collect(), Value::Null)
        };
        for index in accepted {
            matches.push(json!({"unit":index,"offsets":all[index]}));
            for (o,&w) in output.iter_mut().zip(&self.units[index].weights) { *o |= w==2; }
        }
"""


def source(root):
    parent=root.parent/"H267"
    files,meta=base.source(parent)
    old=base.k.read(parent/"study.json")
    require(old["native"]==meta["native"] and old["artifacts"]["course.nvm"]==SHA(parent/"course.nvm")
            and old["parent"]["sha256"]==old["artifacts"]["course.nvm"],"H267 parent")
    sheet=SHEET.read_text()
    sheet=sheet[sheet.index("use nerva::"):sheet.index("    fn grow(")]+"}\n"
    sheet=sheet.replace("use std::io::{self, BufRead, Write};","").replace("use std::io::{self, BufRead};","")
    raw=files[base.old.base.FIELD]
    begin=raw.index("        if !groups.is_empty() {",raw.index("let expanded: Vec<_>"))
    end=raw.index("        let hits = matches.len();",begin)
    code=raw[:begin]+LOOKUP+raw[end:]
    files[base.old.base.FIELD]=change(code,'"matches":matches','"matches":matches,"regional":supplemental')+(
        "\nmod regional {\n"+sheet+EXTENSION+"\n}\n")
    files["hundred/retina.json"]=(root/"retina.json").read_text()
    src=files["successor.rs"]
    for i,name in enumerate(PROGRAMS.values()):
        files[name+".rs"]=src+f"\nconst CUT: usize = {i};\n"
    pins={f:SHA(Path(__file__).with_name(f)) for f in ("bridge_build.py","retinal_bridge.py","H272.md")}
    info=dict(study="H272",reference=SHA(parent/"study.json"),native=hashes(files),
              parent=old["parent"],sheet=SHA(SHEET),sources=pins,
              **{k:old[k] for k in ("iso","dims","nerva","course","gap","radius","context","limits","calibration")})
    return files,info


def build(root,program):
    require(root.name=="H272" and not any((root/p).exists() for p in (*PROGRAMS,"study.json","course.nvm")),
            "preserve bridge")
    budget(root,base.k.N,base.k.read(root.parent/"H267/study.json")["dims"],0)
    learned,training=bridge.learn(root,program)
    if (root/"retina.json").exists():
        require(learned==base.k.read(root/"retina.json"),"changed association")
    else:
        journal.store(root/"retina.json",learned)
    print("history",training,flush=True)
    files,info=source(root)
    with TemporaryDirectory(dir=root.parent) as temp:
        tmp=Path(temp)
        BOOT.compile_all(tmp,files)
        for arm,target in PROGRAMS.items():
            require(sizes(tmp/target)==info["dims"],"changed kernel")
        for arm,target in PROGRAMS.items():
            shutil.copy2(tmp/target,root/arm)
    shutil.copy2(root.parent/"H267/course.nvm",root/"course.nvm")
    journal.store(root/"study.json",dict(info,training=training,
                  artifacts={p:SHA(root/p) for p in (*PROGRAMS,"course.nvm","retina.json")}))


def verify(root,program):
    _,info=source(root)
    v=base.k.read(root/"study.json")
    learned,training=bridge.learn(root,program)
    require(learned==base.k.read(root/"retina.json") and
            v==dict(info,training=training,artifacts={p:SHA(root/p) for p in (*PROGRAMS,"course.nvm","retina.json")})
            and v["artifacts"]["course.nvm"]==v["parent"]["sha256"],"bridge provenance")
    return v


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("program",type=Path)
    memory_limit(100_000_000)
    args=cli.parse_args()
    build(args.archive.resolve(),args.program.resolve())
