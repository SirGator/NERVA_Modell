"""H275. Preserve the existing relay and condition only a prediction cell's own output."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from observatory import journal
from .audit import require
from . import bridge_gate as parent, sensory_tolerance as local
from .hundred import budget, sizes
from .hundred_controls import change, memory_limit
from .long_build import hashes
from .terminal_audit import N,read

SHA=journal.fingerprint
MODES=("joined","familiar","bypass")
PROGRAMS=dict(zip(MODES,("successor","teach","disconnected"),strict=True))
FILES=(*MODES,"course.nvm","retina.json","limits.json")

FILTER=r"""
                let raw:Vec<usize>=serde_json::from_value(prediction["fired"].clone())?;
                let mut blocked=Vec::new();
                let mut allowed=Vec::new();
                for &p in &raw {
                    let count=prediction[if PROFILE==1 {"familiar"} else {"active"}].as_u64().unwrap();
                    let gap=count-prediction["excite"][p].as_u64().unwrap();
                    if LIMITS[p].is_some_and(|k| gap>k) {
                        blocked.push(p);
                        fired[p]=before_prediction[p];
                    } else {
                        allowed.push(p);
                    }
                }
                prediction["fired"]=json!(allowed);
                tolerance=json!({"raw":raw,"limits":LIMITS,"blocked":blocked,"mode":PROFILE});
"""


def sources():
    return {f:SHA(Path(__file__).with_name(f)) for f in ("tolerance_build.py","sensory_tolerance.py","H275.md")}


def source(root,program,limits):
    prior=root.parent/"H273"
    files,meta=parent.source(prior,program)
    require(read(prior/"gate.json")==dict(meta,artifacts={p:SHA(prior/p) for p in parent.FILES}),
            "different regional source")
    src=files["successor.rs"]
    src=change(src,"let mut prediction = Value::Null;",
               "let mut prediction = Value::Null;\n        let mut tolerance = Value::Null;")
    src=change(src,"                (fired,prediction,quiet,inhibition,optical) =",
               "                let before_prediction=fired;\n                (fired,prediction,quiet,inhibition,optical) =")
    point="                let (next, pause, report) = self.h.successor.step("
    src=change(src,point,FILTER+point)
    src=change(src,'"prediction":prediction,"trace":trace','"prediction":prediction,"tolerance":tolerance,"trace":trace')
    for i,target in enumerate(PROGRAMS.values()):
        values=limits[i] if i<2 else [None]*local.N
        literal=",".join("None" if v is None else f"Some({v})" for v in values)
        files[target+".rs"]=src+f"\nconst PROFILE: usize={i};\nconst LIMITS: [Option<u64>;P]=[{literal}];\n"
    return files,dict(study="H275",native=hashes(files),sources=sources(),reference=SHA(prior/"gate.json"),
                     **{k:meta[k] for k in ("parent","iso","dims","nerva","course","gap","radius",
                                               "context","limits","calibration")})


def build(root,program):
    require(root.name=="H275" and not any((root/p).exists() for p in (*MODES,"course.nvm","retina.json","study.json")),
            "preserve tolerance experiment")
    budget(root,N,read(root.parent/"H273/gate.json")["dims"],0)
    learned=read(root/"limits.json")
    require(learned==local.calibration(root),"calibration changed")
    files,meta=source(root,program,learned["limits"])
    with TemporaryDirectory(dir=root.parent) as temp:
        tmp=Path(temp)
        parent.old.BOOT.compile_all(tmp,files)
        for target in PROGRAMS.values():
            require(sizes(tmp/target)==meta["dims"],"different kernel")
        for arm,target in PROGRAMS.items():
            shutil.copy2(tmp/target,root/arm)
    for f in ("course.nvm","retina.json"):
        shutil.copy2(root.parent/"H273"/f,root/f)
    journal.store(root/"study.json",dict(meta,artifacts={f:SHA(root/f) for f in FILES}))


def verify(root,program=None):
    v=read(root/"study.json")
    prior=root.parent/"H273"
    require(root.name==v["study"]=="H275" and sources()==v["sources"]
            and v["reference"]==SHA(prior/"gate.json") and v["artifacts"]=={f:SHA(root/f) for f in FILES}
            and SHA(root/"course.nvm")==SHA(prior/"course.nvm")==v["parent"]["sha256"]
            and SHA(root/"retina.json")==SHA(prior/"retina.json"),"tolerance provenance")
    if program is not None:
        learned=local.calibration(root)
        require(learned==read(root/"limits.json"),"different learned limits")
        _,meta=source(root,program,learned["limits"])
        require(v==dict(meta,artifacts=v["artifacts"]),"changed observer")
    return v


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("program",type=Path)
    memory_limit(100_000_000)
    args=cli.parse_args()
    build(args.archive.resolve(),args.program.resolve())
