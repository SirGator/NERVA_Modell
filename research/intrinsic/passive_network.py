"""H165. Full-network confirmation of the previous-image learning variant on passive recordings."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from .audit import require
from . import dendrite, duration_study, hundred, lag_study, long_build, order_build, order_probe
from . import local_check, ordered_fields, order_replay, passive_motor, tail_motor
from .hundred_controls import change, memory_limit
from .long_audit import checked_lines
from .terminal_audit import N, read


def generate(source):
    files = lag_study.generate(source)
    require(long_build.hashes(files)==read(source/"study.json")["sources"],"frozen model source")
    files["balanced.rs"] = change(files["hold.rs"],"const OBSERVE: bool = false;",
                                 "const OBSERVE: bool = true;")
    return files


def upstream(net):
    # All fields except the local readout, its downstream motor dynamics and wall clock.
    return dict(net,keys=None,motor=None,dendritic=net["dendritic"]["excitation"],
                bins=[{k:v for k,v in b.items() if k not in ("us","motor","current","relay")}
                      for b in net["bins"]])


def unchanged(path):
    # H156 also stores the full previous screen. Its header may exceed 16 MiB.
    with path.open("rb") as stream:
        magic,n = struct.unpack("<8sI",stream.read(12))
        require(magic==order_build.MAGIC.encode() and 0<n<32*2**20
                and path.stat().st_size==20+n+44*N,"H156 state layout")
        header = json.loads(stream.read(n))
        require(header["n"]==N and header["seed"]==71,"wrong network")
        for field in ("motor","tail","dendrite"):
            del header[field]
        return header,stream.read(44*N)


def replay(binary,folder,seq,start,save,tick,expected,learn,exe,tmp):
    budget = hundred.budget(tmp,N,hundred.sizes(binary),0)
    d = order_replay.memory(start)
    _,last,_ = local_check.history(start,tick)
    x = ordered_fields.encode(ordered_fields.counts(last))
    state = tail_motor.header(start,journal.fingerprint(start))
    path = tmp/"sensor.ppm"
    with hundred.process(binary,N,start,save,expected_tick=tick) as (info,query):
        for r,key in zip(seq,expected,strict=True):
            journal.restore_frame(folder,r["sensor"],path)
            net = query(path,r["executed"])
            require(upstream(net)==upstream(r["net"]),"changed upstream dynamics")
            z = np.asarray(r["net"]["dendritic"]["excitation"],dtype=np.int64)
            obs = d.advance(x,z,learn)
            require(obs==net["dendritic"] and net["keys"]==([key] if key else []),
                    "contacts or recorded H165 choice")
            # Use measured arrivals and compare the independently integrated motor bins.
            state,_,_ = passive_motor.step(state,exe,dict(r,net=net),obs["current"],True)
            x = order_probe.view(folder,r)["ordered"]
    require(0<info["peak"]<budget["reserve"],"peak memory")
    if save:
        actual = order_replay.memory(save)
        require(tail_motor.m.same_state(state,tail_motor.header(save,journal.fingerprint(save)))
                and d.n==actual.n==96 and all(np.array_equal(getattr(d,k),getattr(actual,k))
                                              for k in ("sx","sz","sxz")),"learned endpoint")
    return info["peak"]


def measure(directory,ref,out):
    memory_limit(100_000_000)
    lesson = directory/"H156"
    original = directory/"H159"
    archive = read(ref)
    study = lag_study.verify(original)
    require(archive["protocol"]=="H165" and archive["training"]==study["training"]
            and archive["source"]==journal.fingerprint(Path(passive_motor.__file__))
            and archive["plan"]==journal.fingerprint(Path(__file__).with_name("H165.md")),"passive evidence")
    files = generate(original)
    meta,rows = order_probe.archive(lesson,"train")
    exe = tail_motor.verified(directory/"setup-H144")
    out.mkdir()
    with TemporaryDirectory(dir=out) as work:
        tmp = Path(work)
        long_build.compile_models(tmp,files)
        require(hundred.sizes(tmp/"balanced")==study["dims"],"network size")
        shutil.copy2(tmp/"balanced",out/"balanced")
        endpoints,counts,peak = {},{},0
        for arm,run in zip(dendrite.ARMS,meta["runs"],strict=True):
            seq = rows[run["first"]:run["first"]+run["count"]]
            keys = [v["key"] for v in archive["lessons"][arm]["lag"]["trace"]]
            require(run["arm"]==arm and len(seq)==96 and run["before"]==study["parent"]["sha256"]
                    and journal.fingerprint(lesson/run["old"])==run["before"]
                    and all(not r["sent"] and r["executed"]==(run["previous"] if i==0 else [])
                            for i,r in enumerate(seq)),"passive training")
            save = out/(arm+".nvm")
            peak = max(peak,replay(out/"balanced",lesson/"train",seq,lesson/run["old"],save,
                                    run["tick"],keys,True,exe,tmp))
            # Compare the complete cell array after all 96 presentations.
            require(unchanged(save)==unchanged(lesson/run["save"]),
                    "different core endpoint")
            endpoints[arm] = journal.fingerprint(save)
            print(arm,endpoints[arm],peak,flush=True)
        for name in ("H159","H161"):
            root = directory/name
            if name=="H161":
                duration_study.verify(root)
            directory_ref = directory/"setup-H162"/(name+".json")
            data = archive["tests"][name]
            folder = root/"tests"
            meta = read(folder/"meta.json")
            require(data["reference"]==journal.fingerprint(directory_ref) and
                    read(directory_ref)["tests"]==journal.fingerprint(folder/"meta.json")
                    and meta["lessons"]==study["training"],"test provenance")
            rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
            count = 0
            for i,(run,t) in enumerate(zip(meta["runs"],data["trials"],strict=True)):
                seq = rows[run["first"]:run["first"]+run["count"]-3]
                arm = run["arm"]
                start = out/(arm+".nvm")
                require(journal.fingerprint(start)==endpoints[arm] and t["trial"]==i and t["arm"]==arm
                        and all(r["trial"]==i and not r["executed"] for r in seq)
                        and all(r["role"]=="observe" and not r["sent"] for r in seq[:-1])
                        and seq[-1]["role"]=="own","input history")
                keys = t["choices"]["lag"]["keys"]
                peak = max(peak,replay(original/"hold",folder,seq,start,None,run["tick"],keys,False,exe,tmp))
                count += len(seq)
                if i%12==11:
                    print(name,i+1,count,peak,flush=True)
            counts[name] = count
        require(counts=={"H159":180,"H161":396},"prefix coverage")
    return dict(protocol="H165",reference=journal.fingerprint(ref),training=study["training"],
                source=journal.fingerprint(Path(__file__)),sources=long_build.hashes(files),
                held=study["artifacts"]["hold"],learned=journal.fingerprint(out/"balanced"),
                endpoints=endpoints,counts=counts,peak=peak)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    cli.add_argument("reference",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not any(args.output.resolve().is_relative_to(
            (args.directory/name).resolve()) for name in ("H156","H159","H161","setup-H162")),"new receipt")
    journal.store(args.output/"summary.json",measure(args.directory.resolve(),args.reference,args.output))
